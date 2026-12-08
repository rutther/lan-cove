; Query Windows Restart Manager for the registered executable. Asking for the
; owner list does not stop applications or register them for a restart.
Var InstallExe
Var LockOwners
Var ProbeError
Var FailureResumed

; A new assistant gives Setup an absolute per-task result file. Publish the
; ASCII decimal code in one move; a polling reader never sees a partial value.
Function WriteTaskResult
    Push $0
    Push $1
    Push $2
    Push $3
    ReadEnvStr $0 "LAN_COVE_UPDATE_ASSISTANT"
    StrCmp $0 1 0 task_result_done
    ReadEnvStr $0 "LAN_COVE_UPDATE_RESULT"
    StrCmp $0 "" task_result_done
    ${GetFileName} "$0" $1
    StrCmp $1 "installer-result.txt" 0 task_result_done
    ${GetParent} "$0" $1
    StrCmp $1 "" task_result_done
    ClearErrors
    GetTempFileName $2 "$1"
    IfErrors task_result_done
    ClearErrors
    FileOpen $1 "$2" w
    IfErrors task_cleanup
    GetErrorLevel $3
    FileWrite $1 "$3"
    FileClose $1
    IfErrors task_cleanup
    System::Call 'kernel32::MoveFileExW(w r2, w r0, i 9) i.r1'
    StrCmp $1 0 task_cleanup task_result_done
    task_cleanup:
    Delete "$2"
    task_result_done:
    Pop $3
    Pop $2
    Pop $1
    Pop $0
FunctionEnd

Function DescribeFileOwners
    StrCpy $LockOwners ""
    System::Call 'rstrtmgr::RmStartSession(*i .r0, i 0, w .r1) i.r2'
    StrCmp $2 0 0 owners_done
    StrCpy $8 "$InstallExe"
    System::Call 'rstrtmgr::RmRegisterResources(i r0, i 1, *w r8, i 0, p 0, i 0, p 0) i.r2'
    StrCmp $2 0 0 end_session
    System::Call 'rstrtmgr::RmGetList(i r0, *i .r3, *i 0, p 0, *i .r4) i.r2'
    StrCmp $2 234 0 end_session
    ${If} $3 < 1
    ${OrIf} $3 > 512
        Goto end_session
    ${EndIf}
    ; RM_PROCESS_INFO consists entirely of DWORDs and inline WCHAR arrays.
    ; The application name begins after the 12-byte RM_UNIQUE_PROCESS.
    IntOp $4 $3 * 668
    System::Alloc $4
    Pop $5
    StrCmp $5 0 end_session
    System::Call 'rstrtmgr::RmGetList(i r0, *i .r4, *i r3r3, p r5, *i .r6) i.r2'
    StrCmp $2 0 0 free_list
    StrCpy $6 0
    ${DoWhile} $6 < $3
        ; Keep the readable dialog bounded even if many copies are open.
        ${If} $6 >= 6
            StrCpy $LockOwners "$LockOwners$\r$\n…"
            ${ExitDo}
        ${EndIf}
        IntOp $7 $6 * 668
        IntOp $7 $5 + $7
        System::Call '*$7(i .r8)'
        IntOp $7 $7 + 12
        System::Call '*$7(&w256 .r9)'
        StrCpy $LockOwners "$LockOwners$\r$\n$9  (PID $8)"
        IntOp $6 $6 + 1
    ${Loop}
    free_list:
    System::Free $5
    end_session:
    System::Call 'rstrtmgr::RmEndSession(i r0)'
    owners_done:
FunctionEnd

; A silent update started by the interactive old client needs a visible choice.
; Unattended installs and sessions without a visible window station stay silent.
Function LegacyInteractive
    StrCpy $0 0
    ReadEnvStr $1 "LAN_COVE_RESUME"
    StrCmp $1 "" legacy_interactive_done
    ReadEnvStr $1 "LAN_COVE_UPDATE_ASSISTANT"
    StrCmp $1 1 legacy_interactive_done
    System::Call 'user32::GetProcessWindowStation() p.r1'
    System::Call '*(i, i, i) p.r2'
    StrCmp $2 0 legacy_interactive_done
    System::Call 'user32::GetUserObjectInformationW(p r1, i 1, p r2, i 12, *i .r3) i.r4'
    ${If} $4 != 0
        System::Call '*$2(i, i, i .r3)'
        IntOp $0 $3 & 1
    ${EndIf}
    System::Free $2
    legacy_interactive_done:
FunctionEnd
