using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

namespace LanCoveSettings
{
    static class FolderDialog
    {
        [ComImport, Guid("42F85136-DB7E-439C-85F1-E4075D135FC8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IFileDialog
        {
            [PreserveSig] int Show(IntPtr owner);
            void SetFileTypes(uint count, IntPtr specs);
            void SetFileTypeIndex(uint index);
            void GetFileTypeIndex(out uint index);
            void Advise(IntPtr events, out uint cookie);
            void Unadvise(uint cookie);
            void SetOptions(uint options);
            void GetOptions(out uint options);
            void SetDefaultFolder(IShellItem item);
            void SetFolder(IShellItem item);
            void GetFolder(out IShellItem item);
            void GetCurrentSelection(out IShellItem item);
            void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string name);
            void GetFileName(out IntPtr name);
            void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string title);
            void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string label);
            void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string label);
            void GetResult(out IShellItem item);
        }

        [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IShellItem
        {
            void BindToHandler(IntPtr context, IntPtr handler, IntPtr iid, out IntPtr result);
            void GetParent(out IShellItem item);
            void GetDisplayName(uint format, out IntPtr name);
        }

        public static string Select(Window owner, string title)
        {
            var type = Type.GetTypeFromCLSID(new Guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7"));
            var dialog = (IFileDialog) Activator.CreateInstance(type);
            try
            {
                const uint pickFolders = 0x20, fileSystem = 0x40, pathExists = 0x800, noRecent = 0x02000000;
                dialog.SetOptions(pickFolders | fileSystem | pathExists | noRecent);
                dialog.SetTitle(title);
                int result = dialog.Show(new WindowInteropHelper(owner).Handle);
                if (result == unchecked((int) 0x800704C7)) return null;
                Marshal.ThrowExceptionForHR(result);
                IShellItem item;
                dialog.GetResult(out item);
                try
                {
                    IntPtr pointer;
                    const uint fileSystemPath = 0x80058000;
                    item.GetDisplayName(fileSystemPath, out pointer);
                    try { return Marshal.PtrToStringUni(pointer); }
                    finally { Marshal.FreeCoTaskMem(pointer); }
                }
                finally { Marshal.ReleaseComObject(item); }
            }
            finally { Marshal.ReleaseComObject(dialog); }
        }
    }
}
