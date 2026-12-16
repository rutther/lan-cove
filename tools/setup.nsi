Unicode True
!include "MUI2.nsh"
!define MUI_LANGDLL_ALWAYSSHOW
!define MUI_LANGDLL_WINDOWTITLE "览库 LAN-COVE"
!define MUI_LANGDLL_INFO "请选择语言 / Choose a language"
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "Software\AssetTeam\Installer"
!define MUI_LANGDLL_REGISTRY_VALUENAME "Language"

!include "LogicLib.nsh"
!include "nsDialogs.nsh"
!include "FileFunc.nsh"
!include "update_locks.nsh"
InstallDir "$LOCALAPPDATA\Programs\AssetTeam"
Var DesktopChoice
Var StartupChoice
Var DesktopBox
Var StartupBox
Var InstalledVersion
Var UpdateMode
Var WaitCount
Var FinishText
!ifdef MODEL_ZIP
Var ModelBox
Var ModelChoice
!endif
!define SETTINGS "Software\AssetTeam\Installer"
Name "$(LCBrand)"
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
BrandingText "$(LCBrand)"
VIProductVersion "${VERSION}.${BUILD}"
VIAddVersionKey /LANG=2052 "ProductName" "览库"
VIAddVersionKey /LANG=2052 "FileDescription" "览库 Windows 安装向导"
VIAddVersionKey /LANG=2052 "FileVersion" "${VERSION}.${BUILD}"
VIAddVersionKey /LANG=2052 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "LegalCopyright" "LAN-COVE contributors"

VIAddVersionKey /LANG=1033 "ProductName" "LAN-COVE"
VIAddVersionKey /LANG=1033 "FileDescription" "LAN-COVE Windows Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "${VERSION}.${BUILD}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "LAN-COVE contributors"

!define MUI_WELCOMEPAGE_TITLE "$(LCWelcome)"
!define MUI_WELCOMEPAGE_TEXT "$(LCWelcomeBody)"
!insertmacro MUI_PAGE_WELCOME
!define MUI_DIRECTORYPAGE_TEXT_TOP "$(LCDirectory)"
!define MUI_PAGE_CUSTOMFUNCTION_PRE DirectoryPre
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckDirectory
!insertmacro MUI_PAGE_DIRECTORY
Page custom OptionsPage SaveOptions
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "$(LCFinish)"
!define MUI_FINISHPAGE_TEXT "$FinishText"
!define MUI_FINISHPAGE_RUN "$INSTDIR\AssetTeam.exe"
!define MUI_FINISHPAGE_RUN_TEXT "$(LCRun)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

LangString LCBrand ${LANG_SIMPCHINESE} "览库"
LangString LCBrand ${LANG_ENGLISH} "LAN-COVE"
LangString LCWelcome ${LANG_SIMPCHINESE} "安装览库"
LangString LCWelcome ${LANG_ENGLISH} "Install LAN-COVE"
LangString LCWelcomeBody ${LANG_SIMPCHINESE} "在这台电脑上创建和管理资料库，也可以通过局域网共享给团队。$\r$\n$\r$\n将为当前 Windows 用户安装 览库 ${VERSION} ${REVISION} · #${BUILD}。"
LangString LCWelcomeBody ${LANG_ENGLISH} "Create and manage libraries on this computer and share them with your team over the LAN.$\r$\n$\r$\nLAN-COVE ${VERSION} ${REVISION} · #${BUILD} will be installed for the current Windows user."
LangString LCDirectory ${LANG_SIMPCHINESE} "请选择程序的安装位置。素材保存在独立的资料库目录，可在启动器中新建或切换。"
LangString LCDirectory ${LANG_ENGLISH} "Choose where to install the application. Assets are stored in separate library folders, which you can create or switch in the launcher."
LangString LCFinish ${LANG_SIMPCHINESE} "览库已安装"
LangString LCFinish ${LANG_ENGLISH} "LAN-COVE is installed"
LangString LCFinishBody ${LANG_SIMPCHINESE} "首次打开会进入本机素材库。你可以新建资产组、添加素材，或在启动器中切换已有资料库。以后可从开始菜单打开 览库。"
LangString LCFinishBody ${LANG_ENGLISH} "Open LAN-COVE to create asset groups, add assets, or select an existing library. You can also open LAN-COVE from the Start menu."
LangString LCRun ${LANG_SIMPCHINESE} "现在打开览库"
LangString LCRun ${LANG_ENGLISH} "Open LAN-COVE now"
LangString LCWriteFailure ${LANG_SIMPCHINESE} "无法写入所选位置。请选择当前用户有写入权限的文件夹。"
LangString LCWriteFailure ${LANG_ENGLISH} "Cannot write to this location. Choose a folder you can write to."
LangString LCOptions ${LANG_SIMPCHINESE} "安装选项"
LangString LCOptions ${LANG_ENGLISH} "Installation options"
LangString LCOptionsBody ${LANG_SIMPCHINESE} "选择要安装的组件和启动方式。"
LangString LCOptionsBody ${LANG_ENGLISH} "Choose components and startup options."
LangString LCVerify ${LANG_SIMPCHINESE} "将安装 ${VERSION} ${REVISION} (#${BUILD})，保留程序位置和原有目录。$\r$\n程序位置：$INSTDIR"
LangString LCVerify ${LANG_ENGLISH} "Install ${VERSION} ${REVISION} (#${BUILD}) in the existing location and retain your directories.$\r$\nLocation: $INSTDIR"
LangString LCLocation ${LANG_SIMPCHINESE} "程序将安装到 $INSTDIR"
LangString LCLocation ${LANG_ENGLISH} "Install location: $INSTDIR"
LangString LCDesktopShortcut ${LANG_SIMPCHINESE} "创建桌面快捷方式"
LangString LCDesktopShortcut ${LANG_ENGLISH} "Create a desktop shortcut"
LangString LCStartup ${LANG_SIMPCHINESE} "开机自启"
LangString LCStartup ${LANG_ENGLISH} "Start at Windows sign-in"
LangString LCMenu ${LANG_SIMPCHINESE} "此位置用于安装程序。已登记的数据目录会保留在各自的磁盘上。"
LangString LCMenu ${LANG_ENGLISH} "This location is for the application. Registered data folders stay on their original drives."
LangString LCInstall ${LANG_SIMPCHINESE} "安装"
LangString LCInstall ${LANG_ENGLISH} "Install"
LangString LCInUse ${LANG_SIMPCHINESE} "以下程序文件仍被使用：$\r$\n$InstallExe$LockOwners$\r$\n$\r$\n请在占用它的程序中保存工作并退出，再点「重试」。点「取消」可稍后更新。"
LangString LCInUse ${LANG_ENGLISH} "This program file is still in use:$\r$\n$InstallExe$LockOwners$\r$\n$\r$\nSave your work and exit the program using it, then choose Retry. Choose Cancel to update later."
LangString LCResumeOld ${LANG_SIMPCHINESE} "取消后，安装助手将使用原版本重新打开更新前的资料库。"
LangString LCResumeOld ${LANG_ENGLISH} "If you cancel, Setup will reopen your library with the previous version."
LangString LCProbeFailed ${LANG_SIMPCHINESE} "无法检查程序文件能否替换（Windows 错误 $ProbeError）。程序文件保留在 $InstallExe。"
LangString LCProbeFailed ${LANG_ENGLISH} "Setup could not verify write access (Windows error $ProbeError). Your program remains at $InstallExe."
LangString LCRetain ${LANG_SIMPCHINESE} "无法保留更新前的程序。请检查可用空间后重试。"
LangString LCRetain ${LANG_ENGLISH} "Cannot keep the previous application. Check free disk space and retry."
LangString LCMissingPath ${LANG_SIMPCHINESE} "安装位置为空。请重新选择程序目录。"
LangString LCMissingPath ${LANG_ENGLISH} "The installation path is empty. Choose an installation folder."
LangString LCInstalling ${LANG_SIMPCHINESE} "正在由 Windows Installer 安装程序文件，请查看系统安装进度。"
LangString LCInstalling ${LANG_ENGLISH} "Windows Installer is installing the application. See its progress window."
LangString LCRestart ${LANG_SIMPCHINESE} "需要重新启动 Windows 才能完成安装。"
LangString LCRestart ${LANG_ENGLISH} "Restart Windows to complete installation."
LangString LCFailed ${LANG_SIMPCHINESE} "Windows Installer 未能完成安装（错误码 $0）。"
LangString LCFailed ${LANG_ENGLISH} "Windows Installer could not finish (error $0)."
LangString LCUnverified ${LANG_SIMPCHINESE} "新版程序已安装，但原资料库尚未通过核对。请连接原磁盘。旧程序保存在用户目录 AssetTeam\updates 中。"
LangString LCUnverified ${LANG_ENGLISH} "The application was updated, but the original library has not been verified. Reconnect the original drive. The previous application is stored in AssetTeam\updates in your user profile."

!ifdef MODEL_ZIP
LangString LCModel ${LANG_SIMPCHINESE} "安装独立建模组件（Blender ${MODEL_VERSION}）"
LangString LCModel ${LANG_ENGLISH} "Install the modeling component (Blender ${MODEL_VERSION})"
LangString LCModelRepair ${LANG_SIMPCHINESE} "重新安装独立建模组件（Blender ${MODEL_VERSION}）"
LangString LCModelRepair ${LANG_ENGLISH} "Reinstall the modeling component (Blender ${MODEL_VERSION})"
LangString LCModelHint ${LANG_SIMPCHINESE} "用于本机 AI 建模，浏览场景可跳过。离线安装请在系统盘预留 2 GB。个人 Blender 和已有工程不受影响。"
LangString LCModelHint ${LANG_ENGLISH} "For local AI modeling. Optional for viewing scenes. Allow 2 GB on the system drive. Your personal Blender and projects stay separate."
LangString LCModelRetain ${LANG_SIMPCHINESE} "已检测到组件。不勾选会保留现有组件。重新安装会校验并替换览库专用版本，个人 Blender 不受影响。"
LangString LCModelRetain ${LANG_ENGLISH} "Leave unchecked to keep the current component. Reinstalling only replaces the private copy used by LAN-COVE."
LangString LCModelStage ${LANG_SIMPCHINESE} "正在读取离线建模组件…"
LangString LCModelStage ${LANG_ENGLISH} "Preparing the offline modeling component…"
LangString LCModelInstalling ${LANG_SIMPCHINESE} "正在校验并试运行 Blender，请稍候…"
LangString LCModelInstalling ${LANG_ENGLISH} "Verifying and starting Blender. Please wait…"
LangString LCModelFailed ${LANG_SIMPCHINESE} "览库主程序已安装，建模组件未完成安装。请确认系统盘有 2 GB 空间并关闭正在运行的建模任务。点「重试」再次安装，点「取消」跳过组件。"
LangString LCModelFailed ${LANG_ENGLISH} "LAN-COVE is installed but the modeling component could not be installed. Allow 2 GB of free space and close any modeling jobs. Retry or cancel to skip the component."
LangString LCModelDone ${LANG_SIMPCHINESE} "已安装并验证独立 Blender ${MODEL_VERSION}。$\r$\n$\r$\n在托盘「设置 → 三维建模」中可检查或移除组件。个人 Blender 及其设置保持原样。"
LangString LCModelDone ${LANG_ENGLISH} "Private Blender ${MODEL_VERSION} is installed and verified.$\r$\n$\r$\nOpen Settings → 3D modeling from the tray to verify or remove it. Your own Blender settings are unchanged."
LangString LCModelSkipped ${LANG_SIMPCHINESE} "览库已安装，本次未完成建模组件安装。仍可浏览、编排和分享场景。可稍后重新运行完整安装包，勾选独立建模组件。"
LangString LCModelSkipped ${LANG_ENGLISH} "The modeling component was not installed. Viewing, arranging and sharing scenes are available. Run full Setup again to install the optional component."
!endif

Function .onInit
    SetRegView 64
    !insertmacro MUI_LANGDLL_DISPLAY
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "/UPDATE" $1
    ${IfNot} ${Errors}
        StrCpy $UpdateMode 1
    ${EndIf}
    StrCpy $FinishText "$(LCFinishBody)"
!ifdef MODEL_ZIP
    StrCpy $ModelChoice ${BST_UNCHECKED}
!endif
    StrCpy $DesktopChoice ${BST_CHECKED}
    StrCpy $StartupChoice ${BST_UNCHECKED}
    ReadRegStr $InstalledVersion HKCU "${SETTINGS}" "Version"
    ${If} $InstalledVersion == "${VERSION}"
        ReadRegStr $1 HKCU "${SETTINGS}" "Build"
        ${If} $1 > ${BUILD}
            MessageBox MB_ICONSTOP|MB_OK "已安装更新的构建。A newer build is already installed." /SD IDOK
            SetErrorLevel 1638
            Abort
        ${EndIf}
    ${EndIf}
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
        MessageBox MB_ICONEXCLAMATION|MB_OK "$(LCWriteFailure)"
        Abort
FunctionEnd

Function OptionsPage
    !insertmacro MUI_HEADER_TEXT "$(LCOptions)" "$(LCOptionsBody)"
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
        Abort
    ${EndIf}
    ${If} $InstalledVersion == "${VERSION}"
        ${NSD_CreateLabel} 0 0 100% 30u "$(LCVerify)"
    ${Else}
        ${NSD_CreateLabel} 0 0 100% 26u "$(LCLocation)"
    ${EndIf}
    Pop $0
    ${NSD_CreateCheckbox} 0 33u 100% 14u "$(LCDesktopShortcut)"
    Pop $DesktopBox
    ${NSD_SetState} $DesktopBox $DesktopChoice
    ${NSD_CreateCheckbox} 0 52u 100% 14u "$(LCStartup)"
    Pop $StartupBox
    ${NSD_SetState} $StartupBox $StartupChoice
!ifdef MODEL_ZIP
    ${NSD_CreateHLine} 0 74u 100% 1u ""
    Pop $0
    ${If} ${FileExists} "$LOCALAPPDATA\AssetTeam\components\${MODEL_COMPONENT}\blender.exe"
        StrCpy $1 "$(LCModelRepair)"
        StrCpy $2 "$(LCModelRetain)"
    ${Else}
        StrCpy $1 "$(LCModel)"
        StrCpy $2 "$(LCModelHint)"
    ${EndIf}
    ${NSD_CreateCheckbox} 0 83u 100% 15u "$1"
    Pop $ModelBox
    ${NSD_SetState} $ModelBox $ModelChoice
    ${NSD_CreateLabel} 12u 103u 96% 36u "$2"
    Pop $0
!else
    ${NSD_CreateLabel} 0 94u 100% 30u "$(LCMenu)"
    Pop $0
!endif
    GetDlgItem $0 $HWNDPARENT 1
    SendMessage $0 ${WM_SETTEXT} 0 "STR:$(LCInstall)"
    nsDialogs::OnBack SaveOptions
    nsDialogs::Show
FunctionEnd

Function SaveOptions
    ${NSD_GetState} $DesktopBox $DesktopChoice
    ${NSD_GetState} $StartupBox $StartupChoice
!ifdef MODEL_ZIP
    ${NSD_GetState} $ModelBox $ModelChoice
!endif
FunctionEnd

; Windows can rename a loaded executable into Config.Msi during an upgrade.
; Check the installed binary before handing the transaction to Windows Installer.
Function CheckRunningCopy
    ReadRegStr $8 HKCU "${SETTINGS}" "Directory"
    ${If} $8 == ""
        Return
    ${EndIf}
    StrCpy $InstallExe "$8\AssetTeam.exe"
    retry_open:
    StrCpy $8 "$InstallExe"
    System::Call 'kernel32::CreateFileW(w r8, i 0x40000000, i 7, p 0, i 3, i 0, p 0) p.r9 ?e'
    Pop $7
    ${If} $9 P<> -1
        System::Call 'kernel32::CloseHandle(p r9)'
        Return
    ${EndIf}
    StrCpy $ProbeError $7
    ${If} $7 == 2
    ${OrIf} $7 == 3
        Return
    ${ElseIf} $7 == 32
    ${OrIf} $7 == 33
        ${If} $UpdateMode == 1
        ${AndIf} $WaitCount < 12
            IntOp $WaitCount $WaitCount + 1
            Sleep 500
            Goto retry_open
        ${EndIf}
        Call DescribeFileOwners
        ${If} $UpdateMode == 1
            Call LegacyInteractive
            ${If} $0 == 1
                ; /S from the old app normally suppresses all installer UI.
                ; This native choice is limited to its interactive handoff.
                MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION|MB_SETFOREGROUND "$(LCInUse)$\r$\n$(LCResumeOld)" IDRETRY retry_open
                Goto preflight_aborted
            ${EndIf}
        ${EndIf}
        MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(LCInUse)" /SD IDCANCEL IDRETRY retry_open
    ${Else}
        MessageBox MB_OK|MB_ICONSTOP "$(LCProbeFailed)" /SD IDOK
    ${EndIf}
    preflight_aborted:
    SetErrorLevel $ProbeError
    Call ResumeAfterFailedUpdate
    Abort
FunctionEnd

Section
    Call CheckRunningCopy
    InitPluginsDir
    ReadRegStr $8 HKCU "${SETTINGS}" "Directory"
    SetOutPath "$PLUGINSDIR"
    ReadEnvStr $6 "LAN_COVE_RESUME"
    ${If} $6 == ""
    ${AndIf} $InstalledVersion != ""
        IfFileExists "$8\AssetTeam.exe" 0 legacy_copy_done
        ClearErrors
        CopyFiles /SILENT "$8\AssetTeam.exe" "$PLUGINSDIR\previous.exe"
        IfErrors 0 legacy_copy_done
        MessageBox MB_OK|MB_ICONSTOP "$(LCRetain)" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    legacy_copy_done:
!ifdef MODEL_ZIP
    ; Stage before changing the installed app. Silent upgrades never opt in.
    ${If} $ModelChoice == ${BST_CHECKED}
        DetailPrint "$(LCModelStage)"
        SetDetailsPrint none
        File /oname=Blender-LC.zip "${MODEL_ZIP}"
        SetDetailsPrint both
    ${EndIf}
!endif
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
        MessageBox MB_OK|MB_ICONSTOP "$(LCMissingPath)" /SD IDOK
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
    DetailPrint "$(LCInstalling)"
    SetDetailsPrint none
    ExecWait '"$SYSDIR\msiexec.exe" /i "$PLUGINSDIR\AssetTeam.msi" $5 /norestart INSTALLDIR="$3" ADDLOCAL=$1 $2' $0
    SetDetailsPrint both
    ${If} ${Errors}
        StrCpy $0 1603
    ${EndIf}
    ${If} $0 == 3010
        DetailPrint "$(LCRestart)"
    ${ElseIf} $0 != 0
        MessageBox MB_OK|MB_ICONSTOP "$(LCFailed)" /SD IDOK
        SetErrorLevel $0
        Abort
    ${EndIf}
    IfFileExists "$PLUGINSDIR\previous.exe" 0 legacy_ready
    ${If} $InstalledVersion == "${VERSION}"
        CreateDirectory "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion"
        IfFileExists "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion\AssetTeam.exe" +2 0
        CopyFiles /SILENT "$PLUGINSDIR\previous.exe" "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion\AssetTeam.exe"
    ${EndIf}
    ExecWait '"$INSTDIR\AssetTeam.exe" prepare-upgrade "$PLUGINSDIR\previous.exe" "$InstalledVersion"' $6
    ${If} $6 != 0
        CreateDirectory "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion"
        CopyFiles /SILENT "$PLUGINSDIR\previous.exe" "$LOCALAPPDATA\AssetTeam\updates\previous-$InstalledVersion\AssetTeam.exe"
        MessageBox MB_OK|MB_ICONSTOP "$(LCUnverified)" /SD IDOK
        SetErrorLevel 1
        Abort
    ${EndIf}
    legacy_ready:
!ifdef MODEL_ZIP
    ${If} $ModelChoice == ${BST_CHECKED}
        StrCpy $FinishText "$(LCModelSkipped)"
        ${If} $0 == 0
            ; Keep the MSI result separate from the optional component.
            Push $0
            model_retry:
            DetailPrint "$(LCModelInstalling)"
            SetDetailsPrint none
            ClearErrors
            ExecWait '"$INSTDIR\AssetTeam.exe" model install "$PLUGINSDIR\Blender-LC.zip"' $1
            SetDetailsPrint both
            ${If} ${Errors}
            ${OrIf} $1 != 0
                MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(LCModelFailed)" /SD IDCANCEL IDRETRY model_retry
            ${Else}
                StrCpy $FinishText "$(LCModelDone)"
            ${EndIf}
            Pop $0
        ${Else}
            MessageBox MB_OK|MB_ICONINFORMATION "$(LCRestart)$\r$\n$(LCModelSkipped)" /SD IDOK
        ${EndIf}
    ${EndIf}
!endif
    SetErrorLevel $0
    Call WriteTaskResult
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
    Call ResumeAfterFailedUpdate
FunctionEnd

Function ResumeAfterFailedUpdate
    StrCmp $FailureResumed 1 resume_done
    Call WriteTaskResult
    IfFileExists "$PLUGINSDIR\previous.exe" resume_done 0
    ${If} $UpdateMode == 1
        StrCpy $FailureResumed 1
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
