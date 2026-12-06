Unicode True
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
!include "FileFunc.nsh"
InstallDir "$LOCALAPPDATA\Programs\AssetTeam"
Var DesktopChoice
Var StartupChoice
Var DesktopBox
Var StartupBox
Var InstalledVersion
Var UpdateMode
Var WaitCount
!define SETTINGS "Software\AssetTeam\Installer"
Name "览库"
OutFile "${SETUP}"
RequestExecutionLevel user
ManifestDPIAware True
SetCompress off
Icon "icon.ico"
!define MUI_ICON "icon.ico"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "setup-header.bmp"
!define MUI_WELCOMEFINISHPAGE_BITMAP "setup-brand.bmp"
BrandingText "览库"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=2052 "ProductName" "览库"
VIAddVersionKey /LANG=2052 "FileDescription" "览库 Windows 安装向导"
VIAddVersionKey /LANG=2052 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "LegalCopyright" "LAN-COVE contributors"

!define MUI_WELCOMEPAGE_TITLE "安装览库"
!define MUI_WELCOMEPAGE_TEXT "在这台电脑上创建和管理资料库，也可以通过局域网共享给团队。$\r$\n$\r$\n将为当前 Windows 用户安装 览库 ${VERSION}。"
!insertmacro MUI_PAGE_WELCOME
!define MUI_DIRECTORYPAGE_TEXT_TOP "请选择程序的安装位置。素材保存在独立的资料库目录，可在启动器中新建或切换。"
!define MUI_PAGE_CUSTOMFUNCTION_PRE DirectoryPre
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckDirectory
!insertmacro MUI_PAGE_DIRECTORY
Page custom OptionsPage SaveOptions
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "览库已安装"
!define MUI_FINISHPAGE_TEXT "首次打开会进入本机素材库。你可以新建资产组、添加素材，或在启动器中切换已有资料库。以后可从开始菜单打开 览库。"
!define MUI_FINISHPAGE_RUN "$INSTDIR\AssetTeam.exe"
!define MUI_FINISHPAGE_RUN_TEXT "现在打开览库"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
    SetRegView 64
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "/UPDATE" $1
    ${IfNot} ${Errors}
        StrCpy $UpdateMode 1
    ${EndIf}
    StrCpy $DesktopChoice ${BST_CHECKED}
    StrCpy $StartupChoice ${BST_UNCHECKED}
    ReadRegStr $InstalledVersion HKCU "${SETTINGS}" "Version"
    ${If} $InstalledVersion != ""
        ReadRegStr $INSTDIR HKCU "${SETTINGS}" "Directory"
        ReadRegDWORD $0 HKCU "${SETTINGS}" "DesktopLink"
        ${If} $0 != 1
            StrCpy $DesktopChoice ${BST_UNCHECKED}
        ${EndIf}
        ReadRegDWORD $0 HKCU "${SETTINGS}" "LogonStart"
        ${If} $0 == 1
            StrCpy $StartupChoice ${BST_CHECKED}
        ${EndIf}
    ${EndIf}
FunctionEnd

Function DirectoryPre
    ; Windows Installer maintains the existing directory on same-version changes.
    ${If} $InstalledVersion == "${VERSION}"
        Abort
    ${EndIf}
FunctionEnd

Function CheckDirectory
    StrCpy $0 "$INSTDIR"
    ${DoUntil} ${FileExists} "$0\*.*"
        ${GetParent} "$0" $1
        ${If} $1 == ""
        ${OrIf} $1 == $0
            Goto path_error
        ${EndIf}
        StrCpy $0 $1
    ${Loop}
    ClearErrors
    GetTempFileName $1 "$0"
    IfErrors path_error
    Delete "$1"
    Return
    path_error:
        MessageBox MB_ICONEXCLAMATION|MB_OK "无法写入所选位置。请选择当前用户有写入权限的文件夹。"
        Abort
FunctionEnd

Function OptionsPage
    !insertmacro MUI_HEADER_TEXT "安装选项" "选择以后如何打开览库。"
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
        Abort
    ${EndIf}
    ${If} $InstalledVersion == "${VERSION}"
        ${NSD_CreateLabel} 0 0 100% 30u "已安装 ${VERSION}。安装向导将核对程序文件并应用所选选项。$\r$\n程序位置：$INSTDIR"
    ${Else}
        ${NSD_CreateLabel} 0 0 100% 26u "程序将安装到 $INSTDIR"
    ${EndIf}
    Pop $0
    ${NSD_CreateCheckbox} 0 40u 100% 14u "创建桌面快捷方式"
    Pop $DesktopBox
    ${NSD_SetState} $DesktopBox $DesktopChoice
    ${NSD_CreateCheckbox} 0 64u 100% 14u "开机自启"
    Pop $StartupBox
    ${NSD_SetState} $StartupBox $StartupChoice
    ${NSD_CreateLabel} 0 94u 100% 18u "开始菜单中会保留 览库 入口。"
    Pop $0
    GetDlgItem $0 $HWNDPARENT 1
    SendMessage $0 ${WM_SETTEXT} 0 "STR:安装"
    nsDialogs::OnBack SaveOptions
    nsDialogs::Show
FunctionEnd

Function SaveOptions
    ${NSD_GetState} $DesktopBox $DesktopChoice
    ${NSD_GetState} $StartupBox $StartupChoice
FunctionEnd

; Windows can rename a loaded executable into Config.Msi during an upgrade.
; Check the installed binary before handing the transaction to Windows Installer.
Function CheckRunningCopy
    ReadRegStr $8 HKCU "${SETTINGS}" "Directory"
    ${If} $8 == ""
        Return
    ${EndIf}
    retry_open:
    IfFileExists "$8\AssetTeam.exe" 0 ready
    System::Call 'kernel32::CreateFileW(w "$8\AssetTeam.exe", i 0x40000000, i 7, p 0, i 3, i 0, p 0) p.r9 ?e'
    Pop $7
    ${If} $9 P<> -1
        System::Call 'kernel32::CloseHandle(p r9)'
        Return
    ${EndIf}
    ${If} $7 == 32
    ${OrIf} $7 == 33
        ${If} $UpdateMode == 1
        ${AndIf} $WaitCount < 180
            IntOp $WaitCount $WaitCount + 1
            Sleep 500
            Goto retry_open
        ${EndIf}
        MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "程序文件正在使用中。请等当前上传完成，从通知区域退出览库后点「重试」。取消可保留当前版本。" /SD IDCANCEL IDRETRY retry_open
        SetErrorLevel 32
        Abort
    ${EndIf}
    ready:
FunctionEnd

Section
    Call CheckRunningCopy
    InitPluginsDir
    ReadRegStr $8 HKCU "${SETTINGS}" "Directory"
    SetOutPath "$PLUGINSDIR"
    ReadEnvStr $6 "LAN_COVE_RESUME"
    ${If} $6 == ""
    ${AndIf} $InstalledVersion != ""
    ${AndIf} $InstalledVersion != "${VERSION}"
        IfFileExists "$8\AssetTeam.exe" 0 legacy_copy_done
        ClearErrors
        CopyFiles /SILENT "$8\AssetTeam.exe" "$PLUGINSDIR\previous.exe"
        IfErrors 0 legacy_copy_done
        MessageBox MB_OK|MB_ICONSTOP "无法保留更新前的程序。请检查可用空间后重试。" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    legacy_copy_done:
    File /oname=AssetTeam.msi "${MSI}"
    ClearErrors
    StrCpy $1 "Main"
    StrCpy $2 ""
    ${If} $DesktopChoice == ${BST_CHECKED}
        StrCpy $1 "$1,DesktopLink"
    ${Else}
        StrCpy $2 "DesktopLink"
    ${EndIf}
    ${If} $StartupChoice == ${BST_CHECKED}
        StrCpy $1 "$1,LogonStart"
    ${ElseIf} $2 == ""
        StrCpy $2 "LogonStart"
    ${Else}
        StrCpy $2 "$2,LogonStart"
    ${EndIf}
    ${If} $2 != ""
        StrCpy $2 "REMOVE=$2"
    ${EndIf}
    StrCpy $3 "$INSTDIR"
    ${If} $3 == ""
        MessageBox MB_OK|MB_ICONSTOP "安装位置为空。请重新选择程序目录。" /SD IDOK
        SetErrorLevel 87
        Abort
    ${EndIf}
    StrCpy $4 $3 1 -1
    ${If} $4 == "\"
        StrLen $4 $3
        ${If} $4 > 3
            StrCpy $3 $3 -1
        ${Else}
            StrCpy $3 "$3\"
        ${EndIf}
    ${EndIf}
    ClearErrors
    StrCpy $5 "/passive"
    IfSilent 0 +2
        StrCpy $5 "/qn"
    DetailPrint "正在由 Windows Installer 安装程序文件，请查看系统安装进度。"
    SetDetailsPrint none
    ExecWait '"$SYSDIR\msiexec.exe" /i "$PLUGINSDIR\AssetTeam.msi" $5 /norestart INSTALLDIR="$3" ADDLOCAL=$1 $2' $0
    SetDetailsPrint both
    ${If} ${Errors}
        StrCpy $0 1603
    ${EndIf}
    ${If} $0 == 3010
        DetailPrint "需要重新启动 Windows 才能完成安装。"
    ${ElseIf} $0 != 0
        MessageBox MB_OK|MB_ICONSTOP "Windows Installer 未能完成安装（错误码 $0）。" /SD IDOK
        SetErrorLevel $0
        Abort
    ${EndIf}
    IfFileExists "$PLUGINSDIR\previous.exe" 0 legacy_ready
    ExecWait '"$INSTDIR\AssetTeam.exe" prepare-upgrade "$PLUGINSDIR\previous.exe" "$InstalledVersion"' $6
    ${If} $6 != 0
        CreateDirectory "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion"
        CopyFiles /SILENT "$PLUGINSDIR\previous.exe" "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion\AssetTeam.exe"
        MessageBox MB_OK|MB_ICONSTOP "新版程序已安装，但原资料库尚未通过核对。请连接原磁盘。旧程序保存在用户目录 AssetTeam\updates 中。" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    legacy_ready:
    SetErrorLevel $0
    ${If} $UpdateMode == 1
        WriteRegStr HKCU "${SETTINGS}" "UpdateResult" "$0"
        ReadEnvStr $6 "LAN_COVE_RESUME"
        ${If} $6 != ""
            Exec '"$INSTDIR\AssetTeam.exe" resume-update'
        ${Else}
            Exec '"$INSTDIR\AssetTeam.exe" desktop --background'
        ${EndIf}
    ${EndIf}
SectionEnd

Function .onInstFailed
    IfFileExists "$PLUGINSDIR\previous.exe" resume_done 0
    ${If} $UpdateMode == 1
        GetErrorLevel $0
        WriteRegStr HKCU "${SETTINGS}" "UpdateResult" "$0"
        IfFileExists "$INSTDIR\AssetTeam.exe" 0 resume_done
        ReadEnvStr $6 "LAN_COVE_RESUME"
        ${If} $6 != ""
            Exec '"$INSTDIR\AssetTeam.exe" resume-update'
        ${Else}
            Exec '"$INSTDIR\AssetTeam.exe" desktop --background'
        ${EndIf}
    ${EndIf}
    resume_done:
FunctionEnd
