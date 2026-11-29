Unicode True
!include "MUI2.nsh"
!include "LogicLib.nsh"
Name "览库"
OutFile "${GENERATOR}"
RequestExecutionLevel user
ManifestDPIAware True
!define MUI_UNICON "icon.ico"
!define MUI_UNCONFIRMPAGE_TEXT_TOP "卸载 览库 ${VERSION}？资料库、素材文件和版本记录会保留。请先完成上传并退出托盘程序。"
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

; Run only at build time. NSIS uninstallers relaunch from a temporary copy.
Section
    WriteUninstaller "$EXEDIR\UninstallAssetTeam.exe"
SectionEnd

Section "Uninstall"
    System::Call 'kernel32::GetCurrentProcessId() i.r0'
    StrCpy $1 "$TEMP\AssetTeam-${VERSION}-uninstall-$0.log"
    DetailPrint "正在卸载程序，保留资料库和素材…"
    SetDetailsPrint none
    ClearErrors
    ExecWait '"$SYSDIR\msiexec.exe" /x ${PRODUCT} /qn /norestart /L*v "$1"' $2
    IfErrors 0 +2
        StrCpy $2 1603
    SetDetailsPrint both
    ${If} $2 == 0
        DetailPrint "程序已卸载。"
    ${ElseIf} $2 == 3010
        DetailPrint "程序已卸载，重新启动 Windows 后完成文件清理。"
    ${Else}
        MessageBox MB_OK|MB_ICONSTOP "卸载未完成（Windows Installer 错误 $2）。$\r$\n日志：$1" /SD IDOK
        SetErrorLevel $2
        Abort
    ${EndIf}
    SetErrorLevel $2
SectionEnd
