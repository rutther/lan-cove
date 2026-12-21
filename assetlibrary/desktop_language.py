"""Strings owned by the Windows launcher and the per-user language preference."""
import locale
import os
import threading
from pathlib import Path
from tempfile import NamedTemporaryFile

from .error_messages import error_message

LANGUAGES = ("zh-CN", "en")

ENGLISH = {
    "已启用本机存储。更新前的目录仍待核对，原文件已保留。": "Local storage is ready. The previous folder still needs verification. Original files are preserved.",
    "原目录暂不可用，已打开其他目录。原目录恢复后会重新显示。": "Another folder is open. Your previous folder will reappear when available.",
    "已启用本机存储。旧目录恢复后会自动显示，原文件不会被覆盖。": "Local storage is ready. Previous folders will reappear when available. Original files are preserved.",
    "请先处理已有作业。": "Complete or cancel the existing operation first.",
    "作业状态已变化，请重新检查。": "The operation changed. Check its status again.",
    "请等待存储作业完成，或先暂停作业。": "Wait for the storage operation to finish or pause it first.",
    "请等待当前存储作业完成。": "Wait for the current storage operation to finish.",
    "请等待当前操作完成，再应用更改。": "Wait for the current operation to finish before applying changes.",
    "请选择存储库的完整路径。": "Choose the full path to the library.",
    "当前存储库已改变。请刷新页面后再操作。": "The active library changed. Reopen this page and try again.",
    "请先打开存储库。": "Open a library first.",
    "网络设置无效。": "The network settings are invalid.",
    "无法完成操作。": "The operation could not be completed.",
    "请选择保存库文件或读取外部原件。": "Choose to store library files or read external originals.",
    "请等软件更新完成，再修改存储位置。": "Wait for the update to finish before changing storage locations.",
    "只有保存库文件的位置可以设为默认写入。": "Only a library file location can be the default for uploads.",
    "请选择已登记的文件存储位置。": "Choose a registered file storage location.",
    "请选择写入位置。": "Choose a write location.",
    "桌面请求格式无效。": "The desktop request is invalid.",
    "未知的桌面操作。": "The desktop action is unknown.",
    "访问范围":"Access mode","仅本机":"This computer","局域网共享":"Local network","访客权限":"Guest access",
    "需要密钥":"Access key required","免密只读":"Read-only without a key","网卡地址":"Network interfaces","刷新":"Refresh",
    "曾打开的存储库尚未就绪，请连接原磁盘或选择已有库。":"Your saved libraries are unavailable. Connect the drive or open another folder.",
    "默认目录缺少存储库数据库，请确认原目录。":"The default folder has no library database. Check its location.",
    "请选择要打开的已有存储库。":"Select an existing library to open.",
    "磁盘未连接":"Drive disconnected","请连接保存此存储库的磁盘，再点击打开。":"Connect the library drive, then choose Open.",
    "存储库列表":"Libraries", "存储库工作台":"Library workspace", "打开其他目录…":"Open another folder…", "其他存储库":"Other libraries",
    "{count} 个存储库":"{count} libraries", "定位…":"Locate…", "待定位":"Folder needed", "打开":"Open",
    "在指定位置创建空库":"Create an empty library in a folder", "将 ZIP 恢复为独立副本":"Restore a ZIP as a separate copy",
    "本机存储库": "Libraries on this computer", "端口": "Port", "请输入 1 至 65535 之间的端口。": "Enter a port from 1 to 65535.",
    "桌面设置":"Desktop settings", "切换存储库":"Switch library", "新建存储库":"New library",
    "管理存储库":"Manage libraries", "从备份恢复":"Restore a backup", "曾打开的存储库":"Previously opened",
    "暂无其他存储库":"No other libraries yet", "存放目录":"Folder", "访问密钥":"Access keys",
    "管理主账号":"Owner account", "文件存储":"File storage", "存储库名称":"Library name",
    "选择其他目录…":"Choose another folder…", "副本名称":"Copy name", "恢复副本":"Restored copy",
    "选择备份…":"Choose backup…", "整库 ZIP 备份":"Full-library ZIP backup", "浏览…":"Browse…",
    "请选择已存在的存放目录。":"Choose an existing destination folder.", "创建存储库":"Create library",
    "已创建空存储库":"Empty library created", "已恢复独立副本":"Separate copy restored", "存储库已创建":"Library created",
    "留在当前库":"Stay in current library", "打开新存储库":"Open new library", "创建失败":"Creation failed",
    "当前仍在使用 {name}":"Still using {name}", "正在创建存储库…":"Creating library…", "取消":"Cancel",
    "完成":"Done", "恢复为独立副本":"Restore as a copy",
    "未能保存存储库书签，可从上方路径打开。":"Could not save the bookmark. You can open the folder shown above.",
    "软件更新": "Software updates",
    "切换存储库将丢弃当前库的网络草稿。": "Switching libraries discards network changes drafted for this library.",
    "打开览库": "Open LAN-COVE",
    "存储库位置": "Library location",
    "从备份恢复副本…": "Restore a copy…",
    "当前生效": "Active settings",
    "网络设置草稿": "Network changes",
    "撤销草稿": "Discard draft",
    "应用后重新连接当前存储库，访问地址可能改变。": "Applying reconnects this library. Its address may change.",
    "访客权限将立即生效，连接地址保持不变。": "Guest access changes immediately at the current address.",
    "修改后可在这里查看对访问的影响。": "Changes will show how access is affected.",
    "打开存储库后可应用网络设置。": "Open a library to apply network settings.",
    "尚无可用的局域网地址，请连接网络后重新选择。": "No LAN address is available. Connect to the network and choose an address.",
    "应用并重新连接": "Apply and reconnect",
    "应用访客权限": "Apply guest access",
    "创建并打开": "Create and open",
    "正在验证原素材并建立独立恢复副本…": "Verifying original files and preparing a separate library copy…",
    "当前没有可恢复的更新，或恢复正在进行。": "No update is available to recover, or recovery is already running.",
    "打开更新前的存储库副本…": "Open pre-update library copy…",
    "打开恢复副本": "Open restored copy",
    "切换…": "Switch…",
    "切换后，新存储库将沿用当前的局域网共享设置。": "Switching applies the current LAN sharing settings to the selected library.",
    "切换到此库": "Switch to this library",
    "端口 {port}": "Port {port}",
    "同一局域网内可免密浏览。": "Guests on your LAN can browse without a key.",
    "局域网访客需要访问密钥。": "LAN guests need an access key.",
    "此地址仅供这台电脑访问。": "This address works on this computer only.",
    "更新完成后可应用设置。": "You can apply changes after the update finishes.",
    "请等待当前传输完成，再应用更改。": "Wait for the current transfer to finish, then apply your changes.",
    "当前有存储作业，请在作业完成后应用。": "A storage job is running. Apply your changes when it finishes.",
    "恢复副本已准备好，可以打开。": "The restored copy is ready to open.",
    "览库": "LAN-COVE",
    "览库 · 设置": "LAN-COVE · Settings",
    "设置": "Settings",
    "版本 {version}": "Version {version}",
    "开发版": "Development build",
    "正在启动": "Starting",
    "尚未打开存储库": "No library open",
    "访问地址": "Address",
    "检查更新": "Check for updates",
    "网页访问": "Web access",
    "打开网页或分享地址。": "Open the library in your browser or share its address.",
    "打开网页": "Open in browser",
    "复制访问地址": "Copy address",
    "密钥与主账号": "Access keys & account",
    "当前存储库": "Current library",
    "选择要使用的存储库，或打开整库 ZIP。": "Choose a library or open a full library backup.",
    "切换到曾打开的存储库…": "Switch to a recent library…",
    "选择已有库…": "Open existing…",
    "新建空库…": "New library…",
    "从 ZIP 打开存储库…": "Open backup…",
    "资产存储位置": "Asset storage",
    "网络访问": "Network access",
    "设置局域网访问权限。": "Manage access from your local network.",
    "允许可信局域网设备访问": "Allow trusted devices on the LAN",
    "监听地址": "Listen address",
    "允许局域网免密浏览（只读）": "Allow read-only LAN browsing without a key",
    "撤销更改": "Discard changes",
    "应用": "Apply",
    "已复制访问地址": "Address copied",
    "系统未能启动默认浏览器。": "Windows could not open the default browser.",
    "无法打开系统默认浏览器。": "Could not open the default browser.",
    "待新建空库": "New library to create",
    "待切换": "Library to open",
    "待切换到恢复副本": "Restored copy to open",
    "应用后，此库将允许局域网免密浏览。": "Applying will allow LAN browsing without a key.",
    "有未应用的更改": "Unapplied changes",
    "设置已生效": "Settings are active",
    "运行中 · 局域网共享": "Running · LAN access",
    "运行中 · 仅本机": "Running · This computer only",
    "局域网访问地址": "LAN address",
    "本机访问地址": "Local address",
    "磁盘可用 {space} GiB": "{space} GiB free",
    "存储库磁盘不可用": "Library drive unavailable",
    "服务未运行": "Service stopped",
    "无法选择存储库": "Could not select library",
    "选择已有存储库（含 library.sqlite3）": "Choose a library folder containing library.sqlite3",
    "新库将建在哪个目录下？": "Choose a parent folder for the new library",
    "新建空库": "New library",
    "存储库名称（同时作为新文件夹名称）": "Library name (also used for the new folder)",
    "请使用有效的文件夹名称。": "Enter a valid folder name.",
    "同名文件或目录已存在，请换一个名称。": "A file or folder with this name already exists. Choose another name.",
    "选择要打开的整库 ZIP": "Choose a full library ZIP backup",
    "ZIP 备份": "ZIP backup",
    "选择放置新存储库的文件夹": "Choose a folder for the restored library",
    "资产库-恢复-": "Restored-library-",
    "正在更新": "Updating",
    "更新完成后即可恢复存储库。": "The library can be restored once the update finishes.",
    "正在还原独立副本，当前服务继续运行…": "Restoring a separate copy. The current library remains available…",
    "当前网卡没有这个 IPv4 地址。请重新选择监听地址。": "This IPv4 address is unavailable on the current adapter. Choose another listen address.",
    "更改已应用": "Changes applied",
    "应用失败，当前设置见上方运行状态。": "Could not apply changes. The status above shows the active settings.",
    "设置未应用": "Settings could not be applied",
    "更新完成后服务会自动重启。": "The service will restart when the update finishes.",
    "正在恢复备份": "Restoring backup",
    "恢复完成后即可退出。": "You can exit when the restore finishes.",
    "恢复失败": "Restore failed",
    "无法恢复备份": "Could not restore backup",
    "新存储库已创建。点击「应用」打开它。": "Library created. Choose Apply to open it.",
    "服务意外停止。请重新选择存储库并应用。": "The service stopped unexpectedly. Select the library and choose Apply.",
    "已有实例正在启动，请稍后从通知区域打开。": "LAN-COVE is already starting. Open it from the notification area in a moment.",
    "原共享地址已离线；本次仅供本机访问。": "The saved LAN address is offline. Access is currently limited to this computer.",
    "更新未完成": "Update incomplete",
    "使用更新前的程序打开存储库副本？": "Open a copy of the library using the previous version?",
    "无法恢复": "Could not restore",
    "退出并停止服务": "Exit and stop service",
    "点击查看更新内容并选择安装时间。": "Click to review the release notes and choose when to install.",
    "览库 {version} 可更新": "LAN-COVE {version} is available",
    "此目录没有存储库数据库。请选择包含 library.sqlite3 的目录。": "This folder has no library database. Choose a folder containing library.sqlite3.",
    "该数据库不属于制作资产库。": "This database is not a LAN-COVE library.",
    "存储库身份记录缺失。": "The database has no library identity record.",
    "这个位置的存储库已更换。请重新选择要打开的库。": "The library at this location was replaced. Select the library you want to open.",
    "启动设置缺少存储库位置，请选择已有库。": "Startup settings do not include a library path. Choose an existing library.",
    "请选择曾打开的存储库。命令行可用 --data-dir 指定其目录。": "Select a recently opened library. At the command line, specify its folder with --data-dir.",
    "当前库已打开，未能写入已知存储库列表。": "Library opened. The recent library list could not be saved.",
    "备份格式与当前版本不匹配。": "This backup is incompatible with the current version.",
    "备份资料表校验失败。": "The backup database failed verification.",
    "资料表结构与本软件不匹配。": "This database schema is incompatible with LAN-COVE.",
    "恢复到的新目录已经存在，请换一个目录名。": "The restore destination already exists. Choose another folder.",
    "请选择由资产组工作台导出的完整 ZIP 备份。": "Select a full ZIP backup exported by LAN-COVE.",
}


def system_language():
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\AssetTeam\Installer") as key:
                installed = str(winreg.QueryValueEx(key, "Language")[0])
            if installed in {"1033", "2052"}:
                return "en" if installed == "1033" else "zh-CN"
        except OSError:
            pass
    return "zh-CN" if (locale.getlocale()[0] or "").lower().startswith(("zh", "chinese")) else "en"


class LanguagePreference:
    def __init__(self, home):
        self.path = Path(home) / "language.txt"
        self.lock = threading.Lock()
        try:
            saved = self.path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            saved = None
        self.language = saved if saved in LANGUAGES else system_language()

    def set(self, language):
        if language not in LANGUAGES:
            raise ValueError("Unsupported interface language")
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent, delete=False) as file:
                    temp = Path(file.name)
                    file.write(language)
                os.replace(temp, self.path)
                self.language = language
            finally:
                if temp:
                    temp.unlink(missing_ok=True)

    def text(self, source, **fields):
        message = ENGLISH.get(source) if self.language == "en" else source
        if message is None:
            for prefix, translation in (
                ("曾打开的存储库尚未就绪，请连接原磁盘或选择已有库。 ", "Your saved libraries are unavailable. Connect the drive or open another folder. "),
                ("已打开更新前的程序。恢复的存储库在 ", "Previous version opened. Restored library: "),
                ("原存储库未通过更新检查：", "Original library verification failed: "),
                ("恢复未完成：", "Recovery incomplete: "),
            ):
                if source.startswith(prefix):
                    return translation + self.text(source[len(prefix):])
            message = error_message(source, self.language)
        return message.format(**fields) if fields else message
