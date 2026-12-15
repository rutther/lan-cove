"""Build a per-user MSI using a Windows build interpreter with stdlib msilib."""
import argparse
import ctypes
import shutil
import runpy
import subprocess
import tempfile
import uuid
from pathlib import Path

import msilib as m
from msilib import schema, sequence


def guid(name):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:asset-team:" + name)).upper() + "}"


def set_chinese_codepage(path):
    # msilib does not expose MsiDatabaseImport. Set the code page before adding Chinese strings.
    idt = path.with_name("_ForceCodepage.idt")
    idt.write_bytes(b"\r\n\r\n936\t_ForceCodepage\r\n")
    api = ctypes.windll.msi
    handle = ctypes.c_uint()
    def check(code):
        if code:
            raise ctypes.WinError(code)
    check(api.MsiOpenDatabaseW(str(path), ctypes.c_void_p(1), ctypes.byref(handle)))
    try:
        check(api.MsiDatabaseImportW(handle, str(path.parent), idt.name))
        check(api.MsiDatabaseCommit(handle))
    finally:
        api.MsiCloseHandle(handle)


def build(staging, output, version, makensis):
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        # FCI uses ANSI paths. Isolate the build from Unicode workspace names.
        shutil.copytree(staging, base / "payload")
        data = base / "payload"
        (data / "使用说明.md").rename(data / "README.md")
        # The locator has no user-specific paths. Keep it during ordinary uninstall.
        recovery_locator = "folder-recovery.json"
        (data / recovery_locator).write_text(
            '{"format":"lancove.directory-locator/1","scope":"current-user",'
            '"folder":"LocalAppData","relative":"AssetTeam/directory-history-v1.json",'
            '"backup":"LanCove/Recovery/directory-history-v1.json"}\n', encoding="ascii")
        package = base / "setup.msi"
        # Supersede earlier installers with this display version, including local 1.8.1 previews.
        stamp = runpy.run_path(str(Path(__file__).resolve().parents[1] / "assetlibrary" / "_build.py"))
        number = stamp["BUILD"]
        if type(number) is not int or not 1 <= number <= 65535:
            raise ValueError("Invalid Windows build number")
        revision = f"-build-{number}"
        product = guid("product-" + version + revision)
        generator = base / "generate.exe"
        subprocess.run([makensis, "/V2", "/INPUTCHARSET", "UTF8", f"/DGENERATOR={generator}",
                        f"/DVERSION={version}", f"/DPRODUCT={product}",
                        str(Path(__file__).with_name("uninstall.nsi").resolve())], check=True)
        subprocess.run([str(generator), "/S"], check=True)
        m.init_database(str(package), schema, "LAN-COVE", product, version, "Vorntek").Close()
        set_chinese_codepage(package)
        db = m.OpenDatabase(str(package), m.MSIDBOPEN_TRANSACT)
        title = db.OpenView("UPDATE `Property` SET `Value`='览库 LAN-COVE' WHERE `Property`='ProductName'")
        title.Execute(None)
        title.Close()
        del title
        # Program files, shortcuts and registry entries all belong to the current user.
        summary = db.GetSummaryInformation(2)
        summary.SetProperty(m.PID_WORDCOUNT, 2 | 8)  # Compressed source; no elevation required.
        summary.SetProperty(m.PID_PAGECOUNT, 400)
        summary.Persist()
        del summary
        m.add_tables(db, sequence)
        # Remove older files inside the transaction, including when the user moves the program.
        update = db.OpenView("UPDATE `InstallExecuteSequence` SET `Sequence`=1525 WHERE `Action`='RemoveExistingProducts'")
        update.Execute(None)
        update.Close()
        del update
        icon = "AssetTeam.ico"
        m.add_data(db, "Icon", [(icon, m.Binary(str(Path(__file__).with_name("icon.ico"))))])
        m.add_data(db, "Property", [("UpgradeCode", guid("windows-install")), ("INSTALLLEVEL", "1"),
                                    ("ARPPRODUCTICON", icon),
                                    ("SecureCustomProperties", "OLDPRODUCTS;NEWERPRODUCT;INSTALLDIR")])
        # Include the previous build of this same version in the transactional upgrade.
        upgrade_flags = 1 | (0x200 if revision else 0)
        m.add_data(db, "Upgrade", [(guid("windows-install"), None, version, None, upgrade_flags, None, "OLDPRODUCTS"),
                                   (guid("windows-install"), version, None, None, 2, None, "NEWERPRODUCT")])
        m.add_data(db, "LaunchCondition", [("NOT NEWERPRODUCT", "A newer version of LAN-COVE is already installed. 已安装更新版本的览库。")])
        cab = m.CAB("payload")
        feature = m.Feature(db, "Main", "览库 LAN-COVE", "Asset library / 资料库", 1)
        def directory(parent, key, name):
            return m.Directory(db, cab, parent, str(data), key, name)
        root = directory(None, "TARGETDIR", "SourceDir")
        local = directory(root, "LocalAppDataFolder", ".")
        programs = directory(local, "UserPrograms", "Programs")
        install = directory(programs, "INSTALLDIR", "AssetTeam")
        directory(root, "ProgramMenuFolder", ".")
        settings_key = r"Software\AssetTeam\Installer"
        for feature_id, dir_id, title, level in (
                ("DesktopLink", "DesktopFolder", "Desktop shortcut", 1),
                ("LogonStart", "StartupFolder", "Start at sign-in", 200)):
            directory(root, dir_id, ".")
            m.Feature(db, feature_id, title, title, 0, level)
            component = feature_id + "Component"
            marker = feature_id + "Marker"
            m.add_data(db, "Component", [(component, guid(component), dir_id, 260, None, marker)])
            m.add_data(db, "FeatureComponents", [(feature_id, component)])
            m.add_data(db, "Registry", [(marker, 1, settings_key, feature_id, "#1", component)])
            m.add_data(db, "Shortcut", [(feature_id + "Shortcut", dir_id, "AssetTeam|览库 LAN-COVE",
                        component, "[INSTALLDIR]AssetTeam.exe", "desktop --background" if feature_id=="LogonStart" else None, "览库 LAN-COVE", None, icon, 0, 1, "INSTALLDIR")])
        notices = directory(install, "NOTICES", "LICENSES|third-party-licenses")
        for i, file in enumerate(sorted(data.rglob("*"))):
            if not file.is_file():
                continue
            folder = install if file.parent == data else notices
            component = "FileComponent" + str(i)
            folder.start_component(component, feature, 16 if file.name == recovery_locator else 0, file.name, guid(file.relative_to(data).as_posix()))
            file_id = folder.add_file(file.name, str(file))
            if file.name == "AssetTeam.exe":
                m.add_data(db, "Registry", [
                    ("RememberInstallDir", 1, settings_key, "Directory", "[INSTALLDIR]", component),
                    ("RememberRevision", 1, settings_key, "Revision", "-" + stamp["REVISION"].lower(), component),
                    ("RememberBuild", 1, settings_key, "Build", str(number), component),
                    ("RememberVersion", 1, settings_key, "Version", version, component)])
                m.add_data(db, "Shortcut", [("LaunchAssetTeam", "ProgramMenuFolder", "AssetTeam|览库 LAN-COVE",
                            component, "[#" + file_id + "]", None, "览库 LAN-COVE", None, icon, 0, 1, "INSTALLDIR")])
        uninstall_name = "卸载 览库.exe"
        install.start_component("Uninstaller", feature, 0, uninstall_name, guid("uninstaller"))
        install.add_file(uninstall_name, str(base / "UninstallAssetTeam.exe"))
        cab.commit(db)
        db.Commit()
        # Validate the actual MSI tables without launching an installer.
        if version == "1.8.7":
            def field(table, column, key, value):
                view = db.OpenView(f"SELECT `{column}` FROM `{table}` WHERE `{key}`='{value}'")
                view.Execute(None)
                row = view.Fetch()
                view.Close()
                if row is None:
                    raise RuntimeError(f"Missing {table} row for {value}")
                return row.GetString(1)
            if (field("Property", "Value", "Property", "ProductCode").upper() != product
                    or field("Property", "Value", "Property", "ProductVersion") != version
                    or field("Property", "Value", "Property", "UpgradeCode").upper() != guid("windows-install")
                    or field("Upgrade", "VersionMax", "ActionProperty", "OLDPRODUCTS") != version
                    or not int(field("Upgrade", "Attributes", "ActionProperty", "OLDPRODUCTS")) & 512
                    or field("Upgrade", "VersionMin", "ActionProperty", "NEWERPRODUCT") != version
                    or field("Registry", "Value", "Registry", "RememberRevision") != "-" + stamp["REVISION"].lower()
                    or field("Registry", "Value", "Registry", "RememberBuild") != str(number)):
                raise RuntimeError("Unexpected R2 package identity or upgrade policy")
            print("Verified MSI revision and same-version upgrade records", product)
        del db, root, local, programs, install, notices, folder, feature
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / "setup.msi", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("version")
    parser.add_argument("--makensis", default="makensis", help="NSIS compiler to build the uninstall entry")
    arguments = parser.parse_args()
    build(arguments.staging, arguments.output, arguments.version, arguments.makensis)
