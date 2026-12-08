Unicode True
!include "MUI2.nsh"
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "Software\AssetTeam\Installer"
!define MUI_LANGDLL_REGISTRY_VALUENAME "Language"

!include "LogicLib.nsh"
Name "$(LCBrand)"
OutFile "${GENERATOR}"
RequestExecutionLevel user
ManifestDPIAware True
!define MUI_UNICON "icon.ico"
!define MUI_UNCONFIRMPAGE_TEXT_TOP "$(LCConfirm)"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

LangString LCBrand ${LANG_SIMPCHINESE} "览库"
LangString LCBrand ${LANG_ENGLISH} "LAN-COVE"
LangString LCConfirm ${LANG_SIMPCHINESE} "卸载 览库 ${VERSION}？资料库、素材文件和版本记录会保留。请先完成上传并退出托盘程序。"
LangString LCConfirm ${LANG_ENGLISH} "Uninstall LAN-COVE ${VERSION}? Libraries, asset files, and version history will be kept. Finish uploads and exit the tray application first."
LangString LCBusy ${LANG_SIMPCHINESE} "当前安装的览库仍在使用或文件无法访问。请完成上传，退出托盘和使用该程序的项目服务，再点重试。"
LangString LCBusy ${LANG_ENGLISH} "LAN-COVE is still running or its files are inaccessible. Finish uploads and close the tray application and project services, then retry."
LangString LCProgress ${LANG_SIMPCHINESE} "正在卸载程序，保留资料库和素材…"
LangString LCProgress ${LANG_ENGLISH} "Removing the application. Libraries and assets will be kept…"
LangString LCRemains ${LANG_SIMPCHINESE} "安装程序仍留在原目录，请查看卸载日志：$1"
LangString LCRemains ${LANG_ENGLISH} "Application files remain in the original folder. See the uninstall log: $1"
LangString LCDone ${LANG_SIMPCHINESE} "程序已卸载。"
LangString LCDone ${LANG_ENGLISH} "Application removed."
LangString LCRestart ${LANG_SIMPCHINESE} "程序已卸载，重新启动 Windows 后完成文件清理。"
LangString LCRestart ${LANG_ENGLISH} "Application removed. Restart Windows to finish cleaning up files."
LangString LCFail ${LANG_SIMPCHINESE} "卸载未完成（Windows Installer 错误 $2）。$\r$\n日志：$1"
LangString LCFail ${LANG_ENGLISH} "Uninstall failed (Windows Installer error $2).$\r$\nLog: $1"

Function un.onInit
    SetRegView 64
    !insertmacro MUI_UNGETLANGUAGE
FunctionEnd

; Run only at build time. NSIS uninstallers relaunch from a temporary copy.
Section
    WriteUninstaller "$EXEDIR\UninstallAssetTeam.exe"
SectionEnd

Section "Uninstall"
    System::Call 'kernel32::GetCurrentProcessId() i.r0'
    SetRegView 64
    ReadRegStr $3 HKCU "Software\AssetTeam\Installer" "Directory"
    ReadRegStr $4 HKCU "Software\AssetTeam\Installer" "Version"
    ${If} $3 != ""
    ${AndIf} $4 == "${VERSION}"
        retry_uninstall:
        IfFileExists "$3\AssetTeam.exe" 0 uninstall_ready
        System::Call 'kernel32::CreateFileW(w "$3\AssetTeam.exe", i 0x40000000, i 7, p 0, i 3, i 0, p 0) p.r5 ?e'
        Pop $6
        ${If} $5 P<> -1
            System::Call 'kernel32::CloseHandle(p r5)'
        ${Else}
            MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(LCBusy)" /SD IDCANCEL IDRETRY retry_uninstall
            SetErrorLevel $6
            Abort
        ${EndIf}
    ${EndIf}
    uninstall_ready:
    StrCpy $1 "$TEMP\AssetTeam-${VERSION}-uninstall-$0.log"
    DetailPrint "$(LCProgress)"
    SetDetailsPrint none
    ClearErrors
    ExecWait '"$SYSDIR\msiexec.exe" /x ${PRODUCT} /qn /norestart /L*v "$1"' $2
    IfErrors 0 +2
        StrCpy $2 1603
    SetDetailsPrint both
    ${If} $2 == 0
        ${If} $4 == "${VERSION}"
        ${AndIf} $3 != ""
            IfFileExists "$3\AssetTeam.exe" 0 removal_verified
            MessageBox MB_OK|MB_ICONSTOP "$(LCRemains)" /SD IDOK
            SetErrorLevel 1
            Abort
        ${EndIf}
        removal_verified:
        DetailPrint "$(LCDone)"
    ${ElseIf} $2 == 3010
        DetailPrint "$(LCRestart)"
    ${Else}
        MessageBox MB_OK|MB_ICONSTOP "$(LCFail)" /SD IDOK
        SetErrorLevel $2
        Abort
    ${EndIf}
    SetErrorLevel $2
SectionEnd
