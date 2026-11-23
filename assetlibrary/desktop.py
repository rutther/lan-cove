"""Small native launcher for a trusted local workstation or a private LAN."""
import json
import os
import socket
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import BooleanVar, StringVar, Tk, filedialog, messagebox, ttk

from .backup import restore
from .cli import app_home, lead_url, make_server


def lan_ips():
    import ipaddress
    found=[]
    for row in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
        addr=row[4][0]
        ip=ipaddress.ip_address(addr)
        if ip.is_private and not ip.is_loopback and not ip.is_link_local and addr not in found:
            found.append(addr)
    return found


def run():
    win=Tk()
    win.title("资产组工作台")
    win.geometry("540x335");win.minsize(480,310)
    win.columnconfigure(0,weight=1)
    pref=app_home()/"desktop.json"
    selected=app_home()/"Library"
    try:
        val=Path(json.loads(pref.read_text(encoding="utf-8"))["root"])
        if (val/"library.sqlite3").is_file():
            selected=val
    except (OSError,ValueError,KeyError,TypeError):
        pass
    state={"server":None,"lib":None,"thread":None,"url":"","root":selected,"shared":False,"busy":False}
    frame=ttk.Frame(win,padding=21);frame.grid(sticky="nsew");frame.columnconfigure(0,weight=1)
    label=StringVar();path_label=StringVar();mode=BooleanVar(value=False)
    ttk.Label(frame,text="资产组工作台",font=("Microsoft YaHei UI",18,"bold")).grid(row=0,column=0,sticky="w")
    ttk.Label(frame,textvariable=label).grid(row=1,column=0,sticky="w",pady=(5,3))
    ttk.Label(frame,textvariable=path_label,wraplength=490).grid(row=2,column=0,sticky="w",pady=(0,10))

    def stop():
        server=state["server"]
        if server:
            server.task_dispatcher.shutdown()
            server.close()
            state["thread"].join(timeout=2)
            state["server"]=None

    def launch_browser():
        if state["server"]:
            webbrowser.open(lead_url(state["lib"],state["url"],state["shared"]))

    def start(path,shared=False,addr="127.0.0.1",open_page=True):
        if state["busy"]:return
        try:
            # Bind the new server before dropping the previous one. The old library survives a failed switch.
            try:
                server,lib,url=make_server(path,addr,8786,shared)
            except OSError:
                server,lib,url=make_server(path,addr,0,shared)
            stop()
            thread=threading.Thread(target=server.run,daemon=True)
            state.update(server=server,thread=thread,url=url,lib=lib,root=Path(path),shared=shared)
            thread.start();mode.set(shared)
            path_label.set(str(path))
            label.set(("团队地址  " if shared else "单机地址  ")+url)
            pref.parent.mkdir(parents=True,exist_ok=True)
            pref.write_text(json.dumps({"root":str(path)},ensure_ascii=False),encoding="utf-8")
            if open_page:launch_browser()
        except Exception as e:
            mode.set(state["shared"]);messagebox.showerror("无法打开工作区",str(e),parent=win)

    def choose():
        selected=filedialog.askdirectory(title="选择已有工作区",parent=win)
        if not selected:return
        if not (Path(selected)/"library.sqlite3").is_file():
            messagebox.showinfo("选择工作区","请选择包含 library.sqlite3 的目录。",parent=win);return
        start(Path(selected))

    def new():
        parent=filedialog.askdirectory(title="选择新工作区的存放位置",parent=win)
        if parent:start(Path(parent)/("资产组-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")))

    def recover():
        if state["busy"]:return
        archive=filedialog.askopenfilename(title="选择工作区备份",filetypes=[("ZIP 备份","*.zip")],parent=win)
        if not archive:return
        parent=filedialog.askdirectory(title="选择恢复位置，程序会新建子目录",parent=win)
        if not parent:return
        dest=Path(parent)/("资产组-恢复-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        state["busy"]=True;label.set("正在校验并恢复备份…");result=[]
        def work():
            try:restore(archive,dest);result.append(None)
            except Exception as e:result.append(str(e))
        threading.Thread(target=work,daemon=True).start()
        def poll():
            if not result:win.after(120,poll);return
            state["busy"]=False
            if result[0] is None:start(dest)
            else:
                label.set(state["url"]);messagebox.showerror("备份恢复失败",result[0],parent=win)
        poll()

    ips=lan_ips()
    addr=StringVar(value=ips[0] if ips else "")
    def toggle():
        if state["busy"]:
            mode.set(state["shared"]);return
        if mode.get() and not addr.get():
            mode.set(False);messagebox.showinfo("开启团队模式","请先连接可信局域网，再重新打开启动器。",parent=win);return
        start(state["root"],mode.get(),addr.get() if mode.get() else "127.0.0.1")

    actions=ttk.Frame(frame);actions.grid(row=3,column=0,sticky="w",pady=5)
    for text,callback in [("打开工作台",launch_browser),("新建工作区",new),("切换工作区",choose),("恢复备份",recover)]:
        ttk.Button(actions,text=text,command=callback).pack(side="left",padx=(0,6))
    modes=ttk.Frame(frame);modes.grid(row=4,column=0,sticky="w",pady=(12,4))
    ttk.Checkbutton(modes,text="开启团队模式",variable=mode,command=toggle).pack(side="left")
    ttk.Combobox(modes,textvariable=addr,values=ips,width=17,state="readonly").pack(side="left",padx=8)
    ttk.Label(frame,text="团队模式用于可信局域网。开启后，可在「成员」中生成个人邀请链接。",wraplength=490).grid(row=5,column=0,sticky="w",pady=4)
    def close():
        if state["busy"]:
            messagebox.showinfo("正在恢复","请等备份恢复结束后再关闭。",parent=win);return
        stop();win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    win.after(80,lambda:start(selected))
    win.mainloop()
