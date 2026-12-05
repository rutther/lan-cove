const byId = id => document.getElementById(id);
let state, proposed, awaitingRestart = false, sending = false;
async function request(data) {
  const response = await fetch("/api/updates", data ? {
    method:"POST", headers:{"Content-Type":"application/json","X-Library-Request":"1"},
    body: JSON.stringify(data)
  } : {cache:"no-store"});
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.error || "无法读取更新信息，请在服务电脑打开本机管理地址。");
  }
  return response.json();
}
function render(next) {
  state = next;
  const available = next.state === "available";
  const busy = ["checking","installing","restarting"].includes(next.state);
  if (next.state === "installing" || next.state === "restarting") awaitingRestart = true;
  const titles = {idle:"当前版本", checking:"正在检查更新", current:"已是最新正式版",
    available:"发现新版 " + next.latest, installing:"正在更新", restarting:"服务正在重启",error:"更新未完成"};
  byId("headline").textContent = titles[next.state];
  byId("installed").textContent = "已安装 " + next.current;
  byId("last-install").hidden = !next.last_install;
  byId("last-install").textContent = next.last_install;
  if (next.last_install && next.state !== "installing" && next.state !== "restarting") awaitingRestart = false;
  byId("action").textContent = available ? (next.installable ? "可更新 · " + next.latest : "下载正式版") : "检查更新";
  byId("action").disabled = busy || next.recovery;
  byId("recovery").hidden = !next.recovery;
  byId("recover").disabled = !!next.recovering;
  byId("verify").disabled = !!next.recovering;
  byId("auto").checked = next.auto;
  byId("auto").disabled = busy;
  byId("release").hidden = !next.latest || next.state === "current" && next.latest !== next.current;
  if (byId("notes").dataset.version !== next.latest) {
    byId("notes").dataset.version = next.latest;
    showNotes(next.notes || "此版本没有附带更新说明。");
  }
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
  catch (e) { byId("status").textContent = awaitingRestart ? "正在等待资料库服务重新连接…" : e.message; }
}
async function command(data) {
  if (sending) return;
  sending = true;
  try { await refresh(data); } finally { sending = false; }
}
byId("action").onclick = () => {
  if (state.state !== "available") return command({action:"check"});
  if (!state.installable) { window.open(state.source,"_blank","noopener"); return; }
  proposed = state.latest;
  byId("confirm-title").textContent = "确定更新到 " + proposed + "？";
  byId("confirmation").showModal();
};
byId("verify").onclick=()=>command({action:"verify"});
byId("recover").onclick=()=>command({action:"recover"});
byId("cancel").onclick = () => byId("confirmation").close();
byId("confirm").onclick = () => {
  byId("confirmation").close();
  command({action:"install",version:proposed});
};
byId("auto").onchange = e => command({action:"auto",enabled:e.target.checked});
await refresh();
if (state?.state === "idle") await command({action:"check"});
async function poll() {
  if (!sending && !document.hidden && !byId("confirmation").open) await refresh();
  setTimeout(poll, state && ["installing","checking","restarting"].includes(state.state) ? 900 : 4000);
}
setTimeout(poll, 900);
