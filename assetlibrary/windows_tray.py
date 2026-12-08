"""Native notification icon with its own Win32 message loop."""
import hashlib
import threading
import time

import pywintypes
import win32api
import win32con as wc
import win32event
import win32gui as gui
import winerror

NOTIFY = wc.WM_APP + 41
REOPEN = wc.WM_APP + 42
UPDATE = wc.WM_APP + 43
OPEN, MANAGE, COPY, EXIT, CHECK = range(1, 6)


class Tray:
    def __init__(self, home, icon_file, dispatch, translate):
        suffix = hashlib.sha256(str(home.resolve()).casefold().encode()).hexdigest()[:20]
        self.name = "AssetTeam.Notification." + suffix
        self.mutex = win32event.CreateMutex(None, False, "Local\\" + self.name)
        self.existing = win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS
        self.hwnd = self.icon = None
        self.visible = False
        self.skip_release = False
        self.dispatch = dispatch
        self.text = translate
        self.status = (translate("正在启动"), "")
        self.thread = None
        self.icon_file = str(icon_file)
        self.instance = win32api.GetModuleHandle(None)

    def activate_existing(self, background):
        if background:
            return True
        for _ in range(40):
            hwnd = gui.FindWindow(self.name, None)
            if hwnd:
                gui.PostMessage(hwnd, REOPEN, 0, 0)
                return True
            time.sleep(.075)
        return False

    def install(self):
        ready = threading.Event()
        def pump():
            try:
                self.create_window()
                self.refresh()
            except pywintypes.error:
                self.visible = False
            finally:
                ready.set()
            if self.hwnd:
                try:
                    gui.PumpMessages()
                finally:
                    self.remove_window()
        self.thread = threading.Thread(target=pump, name="Asset Team tray", daemon=True)
        self.thread.start()
        ready.wait()

    def create_window(self):
        cls = gui.WNDCLASS()
        cls.hInstance = self.instance
        cls.lpszClassName = self.name
        cls.lpfnWndProc = {
            NOTIFY: self.on_icon,
            REOPEN: lambda *_: self.dispatch(MANAGE) or 0,
            UPDATE: lambda *_: self.try_refresh(),
            wc.WM_CLOSE: lambda *_: gui.PostQuitMessage(0) or 0,
            gui.RegisterWindowMessage("TaskbarCreated"): self.on_restart,
        }
        gui.RegisterClass(cls)
        self.hwnd = gui.CreateWindow(self.name, "", 0, 0, 0, 0, 0, 0, 0, self.instance, None)
        self.icon = gui.LoadImage(0, self.icon_file, wc.IMAGE_ICON,
                                  win32api.GetSystemMetrics(wc.SM_CXSMICON),
                                  win32api.GetSystemMetrics(wc.SM_CYSMICON), wc.LR_LOADFROMFILE)

    def refresh(self):
        status, _ = self.status
        data = (self.hwnd, 1, gui.NIF_ICON | gui.NIF_MESSAGE | gui.NIF_TIP,
                NOTIFY, self.icon, self.text("览库") + " · " + status)
        gui.Shell_NotifyIcon(gui.NIM_MODIFY if self.visible else gui.NIM_ADD, data)
        self.visible = True

    def set_status(self, status, address, address_label):
        self.status = status, f"{address_label}  {address}" if address else ""
        if self.hwnd:
            gui.PostMessage(self.hwnd, UPDATE, 0, 0)

    def try_refresh(self):
        try:
            self.refresh()
        except pywintypes.error:
            self.visible = False
            self.dispatch(MANAGE)
        return 0

    def notify_update(self, version):
        if self.visible:
            try:
                gui.Shell_NotifyIcon(gui.NIM_MODIFY, (self.hwnd, 1, gui.NIF_INFO, NOTIFY,
                    self.icon, self.text("览库"), self.text("点击查看更新内容并选择安装时间。"), 10000,
                    self.text("览库 {version} 可更新", version=version), gui.NIIF_INFO))
            except pywintypes.error:
                pass

    def on_restart(self, *_):
        self.visible = False
        return self.try_refresh()

    def on_icon(self, hwnd, msg, icon_id, event):
        if event == wc.WM_USER + 5:  # NIN_BALLOONUSERCLICK
            self.dispatch(CHECK)
        elif event == wc.WM_LBUTTONDBLCLK:
            self.skip_release = True
        elif event == wc.WM_LBUTTONUP:
            if not self.skip_release:
                self.dispatch(OPEN)
            self.skip_release = False
        elif event in (wc.WM_RBUTTONUP, wc.WM_CONTEXTMENU):
            status, address = self.status
            menu = gui.CreatePopupMenu()
            try:
                gui.AppendMenu(menu, wc.MF_STRING | wc.MF_GRAYED, 0, status)
                if address:
                    gui.AppendMenu(menu, wc.MF_STRING | wc.MF_DISABLED, 0, address)
                active = wc.MF_STRING if address else wc.MF_GRAYED
                gui.AppendMenu(menu, active, OPEN, self.text("打开资料库"))
                gui.AppendMenu(menu, active, COPY, self.text("复制访问地址"))
                gui.AppendMenu(menu, wc.MF_SEPARATOR, 0, "")
                gui.AppendMenu(menu, wc.MF_STRING, MANAGE, self.text("设置"))
                gui.AppendMenu(menu, wc.MF_STRING, CHECK, self.text("软件更新"))
                gui.AppendMenu(menu, wc.MF_SEPARATOR, 0, "")
                gui.AppendMenu(menu, wc.MF_STRING, EXIT, self.text("退出并停止服务"))
                gui.SetMenuDefaultItem(menu, OPEN if address else MANAGE, False)
                try:
                    gui.SetForegroundWindow(hwnd)
                except pywintypes.error:
                    # Windows can withhold foreground activation while another app has focus.
                    pass
                x, y = gui.GetCursorPos()
                choice = gui.TrackPopupMenu(menu, wc.TPM_RIGHTBUTTON | wc.TPM_RETURNCMD, x, y, 0, hwnd, None)
                gui.PostMessage(hwnd, wc.WM_NULL, 0, 0)
                if choice:
                    self.dispatch(choice)
            finally:
                gui.DestroyMenu(menu)
        return 0

    def remove_window(self):
        if self.hwnd:
            try:
                if self.visible:
                    gui.Shell_NotifyIcon(gui.NIM_DELETE, (self.hwnd, 1))
            finally:
                gui.DestroyWindow(self.hwnd)
                gui.UnregisterClass(self.name, self.instance)
        if self.icon:
            gui.DestroyIcon(self.icon)

    def close(self):
        if self.thread and self.thread.is_alive() and self.hwnd:
            gui.PostMessage(self.hwnd, wc.WM_CANCELMODE, 0, 0)
            gui.PostMessage(self.hwnd, wc.WM_CLOSE, 0, 0)
            self.thread.join(timeout=3)
        self.mutex.Close()
