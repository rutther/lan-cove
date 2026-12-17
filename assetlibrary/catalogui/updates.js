export async function mountUpdates(root){
  const byId = id => root.querySelector("#"+id);
  let state, proposed, awaitingRestart = false, sending = false;
  let disconnectedSince = 0;
  const bundledNotes=byId("bundled-notes");
  function renderNotes(current,latest,notes,available){
    const release=latest && (latest===current || available) && notes ? latest : null;
    const bundled=!release && bundledNotes.dataset.version===current;
    bundledNotes.hidden=!bundled;
    byId("notes-version").textContent=release || bundled ? "v"+(release || current) : "";
    const body=release ? notes : "";
    if(body!==lastNotes){lastNotes=body;showNotes(body);}
  }
  let lastNotes="";
  renderNotes(byId("installed").textContent);
  async function request(data) {
    const response = await fetch("/api/updates", data ? {
      method:"POST", headers:{"Content-Type":"application/json","X-Library-Request":"1"},
      body: JSON.stringify(data)
    } : {cache:"no-store", signal:AbortSignal.timeout(8000)});
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      if(response.status===503 && error.error==="当前启动方式未启用更新服务。"){
        byId("preferences").hidden=true;byId("action").hidden=true;
        byId("headline").textContent="更新服务未启用";
        throw new Error("请在服务电脑上通过览库桌面应用启动资料库，再检查更新。");
      }
      if(response.status===403){
        byId("preferences").hidden=true;byId("action").hidden=true;
        byId("headline").textContent="仅本机管理员可检查更新";
      }
      throw new Error(error.error || "无法读取更新信息，请在服务电脑打开本机管理地址。");
    }
    return response.json();
  }
  function render(next) {
    state = next;
    disconnectedSince = 0;
    byId("preferences").hidden=false;byId("action").hidden=false;
    const available = next.state === "available";
    const busy = ["checking","downloading","installing","restarting"].includes(next.state);
    if (next.state === "installing" || next.state === "restarting") awaitingRestart = true;
    const titles = {idle:"当前版本", checking:"正在检查更新", current:"已是最新正式版", downloading:"正在下载更新",
      available:"发现新版 " + (next.latest_label||next.latest), installing:"正在更新", restarting:"服务正在重启",error:"更新未完成"};
    byId("headline").textContent = titles[next.state];
    if(next.state==="current" && next.latest && next.latest!==next.current)
      byId("headline").textContent="更新源中的正式版：v"+next.latest;
    if(next.development_checkout){
      root.querySelector(".version-label").textContent="览库 · 开发工作区";
      if(next.state==="current")byId("headline").textContent="当前运行开发版";
    }
    byId("installed").textContent = next.current_label || next.current;
    byId("last-install").hidden = !next.last_install;
    byId("last-install").textContent = next.last_install;
    if (next.last_install && next.state !== "installing" && next.state !== "restarting") awaitingRestart = false;
    byId("action").textContent = available ? (next.installable ? "可更新 · " + (next.latest_label||next.latest) : "下载正式版") : "检查更新";
    if (next.desktop_window) byId("action").textContent = "打开桌面更新窗口";
    byId("action").disabled = !next.desktop_window && (busy || next.recovery);
    byId("recovery").hidden = !next.recovery;
    byId("recover").disabled = !!next.recovering;
    byId("verify").disabled = !!next.recovering;
    byId("auto").checked = next.auto;
    byId("auto").disabled = busy;
    renderNotes(next.current,next.latest,next.notes,available);
    byId("status").textContent = next.message || (available && !next.installable ? "此安装由外部管理，请下载正式包更新。" :
      next.checked ? "上次检查　" + new Date(next.checked*1000).toLocaleString() : "");
  }
  function showNotes(notes) {
    const content = document.createDocumentFragment();
    for (const line of notes.split(/\r?\n/)) {
      const text = line.trim();
      if (!text) continue;
      const heading = /^#{1,6}\s+/.test(text);
      const element = document.createElement(heading ? "h3" : "p");
      element.textContent = text.replace(/^#{1,6}\s+/, "").replace(/^[-*]\s+/, "• ").replace(/\x60([^\x60]+)\x60/g, "$1");
      if (heading && /影响|兼容|迁移|breaking/i.test(text)) element.className = "impact";
      content.append(element);
    }
    byId("notes").replaceChildren(content);
  }
  async function refresh(data) {
    try { render(await request(data)); }
    catch (e) {
      if (!state && !byId("action").hidden) {
        byId("headline").textContent="暂时无法检查更新";
        byId("action").disabled=false;
      }
      if (awaitingRestart && !disconnectedSince) disconnectedSince = Date.now();
      if (awaitingRestart && Date.now() - disconnectedSince >= 60000) {
        byId("headline").textContent = "尚未连接到原资料库";
        byId("status").textContent = "请在服务电脑查看运行状态和当前访问地址。";
        byId("action").textContent = "重新连接";
        byId("action").disabled = false;
      } else {
        byId("status").textContent = awaitingRestart ? "正在等待资料库服务重新连接…" : e.message;
      }
    }
  }
  async function command(data) {
    if (sending) return;
    sending = true;
    try { await refresh(data); } finally { sending = false; }
  }
  byId("action").onclick = () => {
    if (disconnectedSince) return command();
    if (state?.desktop_window) return command({action:"open_window"});
    if (state?.state !== "available") return command({action:"check"});
    if (!state.installable) { window.open(state.source,"_blank","noopener"); return; }
    proposed = {version:state.latest,digest:state.latest_digest};
    byId("confirm-title").textContent = "确定更新到 " + (state.latest_label||state.latest) + "？";
    byId("confirmation").showModal();
  };
  byId("verify").onclick=()=>command({action:"verify"});
  byId("recover").onclick=()=>command({action:"recover"});
  byId("cancel").onclick = () => byId("confirmation").close();
  byId("confirm").onclick = () => {
    byId("confirmation").close();
    command({action:"install",...proposed});
  };
  byId("auto").onchange = e => command({action:"auto",enabled:e.target.checked});
  await refresh();
  if (state?.state === "idle") await command({action:"check"});
  async function poll() {
    if (!sending && !document.hidden && !root.closest("[hidden]") && !byId("confirmation").open && !byId("action").hidden) await refresh();
    setTimeout(poll, state && ["installing","checking","restarting"].includes(state.state) ? 900 : 4000);
  }
  setTimeout(poll, 900);
}

const standalone=document.querySelector("main.update-page");
if(standalone)mountUpdates(standalone);
