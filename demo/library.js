import {fileKind, kindNames} from "./library-data.js";
import {openLibrary, inventory, createGroup, createAsset, editAsset, readBlob} from "./library-store.js";

const $ = selector => document.querySelector(selector);
const workspace = $("#workspace");
const editor = $("#editor");
const form = $("#editor-form");
const searchBox = $("#search");
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const fileType = file => file?.node ? "file" : file ? fileKind(file.name) : "empty";
const assetType = asset => fileType(asset.files[0]);
const groupHref = id => id ? "#group/" + encodeURIComponent(id) : "#library";
const assetHref = asset => "#asset/" + encodeURIComponent(asset.groupId) + "/" + encodeURIComponent(asset.id);
const formatSize = bytes => !Number.isFinite(bytes) ? "" : bytes < 1024 ? bytes+" B" : bytes < 1048576 ? Math.round(bytes/1024)+" KB" : (bytes/1048576).toFixed(1)+" MB";
const kinds = Object.keys(kindNames);
const folder = '<span class="folder-icon" aria-hidden="true"></span>';
const add = '<span class="plus" aria-hidden="true">＋</span>';
let data = {groups:[], assets:[]}, viewMode = "grid", category = "", currentFile = null, lastAsset = "", lastCollection = "";
let action, busy = false, toastTimer, generation = 0, viewerModule, initialized = false;
const urls = new Map();
try { viewMode = localStorage.getItem("asset-team.library.view") === "list" ? "list" : "grid"; } catch {}
const sync = typeof BroadcastChannel === "function" ? new BroadcastChannel("asset-team.library.changed") : null;

function route() {
  let parts;
  try { parts = location.hash.slice(1).split("/").map(decodeURIComponent); } catch { parts = []; }
  if (parts[0] === "group") return {groupId:parts[1]};
  if (parts[0] === "asset") return {groupId:parts[1], assetId:parts[2]};
  return {};
}
function groupName(id) { return data.groups.find(g => g.id === id)?.name ?? "资产组"; }
function notify(text) {
  $("#notice").textContent = text;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("#notice").textContent = ""; },3200);
}
function changeRoute(hash) {
  if (location.hash === hash) render(); else location.hash = hash;
}
function groupOptions(selected) {
  return data.groups.map(g => '<option value="'+esc(g.id)+'" '+(g.id===selected?"selected":"")+'>'+esc(g.name)+'</option>').join("");
}
function activeAsset() {
  const r = route();
  return data.assets.find(a => a.groupId===r.groupId && a.id===r.assetId);
}
function activeFile() {
  const a = activeAsset();
  return a?.files.find(f => f.id === currentFile) || a?.files[0];
}
function renderNav() {
  const {groupId,assetId} = route();
  const selected = assetId ? lastCollection || groupId : groupId;
  const row = (id,name,count,icon) => '<a class="nav-item" href="'+groupHref(id)+'" '+((selected||"")===(id||"")?'aria-current="page"':'')+'>'+icon+'<span>'+esc(name)+'</span><small>'+count+'</small></a>';
  $("#nav").innerHTML = row("","全部资产",data.assets.length,'<span class="shelf-icon" aria-hidden="true">▦</span>')+
    '<div class="nav-heading">资产组</div>'+data.groups.map(g => row(g.id,g.name,data.assets.filter(a => a.groupId===g.id).length,folder)).join("")+
    '<button type="button" class="nav-new" data-cmd="new-group">'+add+'新建资产组</button>';
}
function mobileGroups(id) {
  return '<div class="mobile-groups"><label><span class="sr">选择资产组</span><select id="mobile-group"><option value="">全部资产</option>'+groupOptions(id)+'</select></label><button type="button" class="inline" data-cmd="new-group">'+add+'新建资产组</button></div>';
}
function fileBadge(a) {
  const first = a.files[0];
  return first ? (first.name.includes(".") ? first.name.split(".").pop().toUpperCase().slice(0,8) : "FILE") : "";
}
function blankArt(type) {
  return '<div class="blank-art" aria-hidden="true"><span>'+esc(type || "空资产")+'</span></div>';
}
async function blobURL(key, token) {
  if (urls.has(key)) return urls.get(key);
  const blob = await readBlob(key);
  if (token !== generation || !blob) return null;
  if (!urls.has(key)) urls.set(key,URL.createObjectURL(blob));
  return urls.get(key);
}
async function renderThumbs(token) {
  for (const image of workspace.querySelectorAll("img[data-blob]")) {
    const url = await blobURL(image.dataset.blob, token);
    if (token !== generation) return;
    if (url) image.src=url;
  }
}
function thumbnail(a) {
  if (a.cover) return '<img src="'+esc(a.cover)+'" alt="" loading="lazy">';
  const img = a.files.find(f => fileType(f)==="image" && (f.blobKey||f.src));
  if (img) return img.src ? '<img alt="" src="'+esc(img.src)+'">' : '<img alt="" data-blob="'+esc(img.blobKey)+'">';
  if (a.posterKey) return '<img alt="" data-blob="'+esc(a.posterKey)+'">';
  return blankArt(fileBadge(a));
}
function card(a) {
  const kind = assetType(a), badge = fileBadge(a);
  return '<a class="asset-card" href="'+assetHref(a)+'" aria-label="查看 '+esc(a.name)+'">'+
    '<div class="card-art">'+thumbnail(a)+(badge?'<span class="format">'+esc(badge)+'</span>':'')+'</div>'+
    '<div class="card-info"><h2>'+esc(a.name)+'</h2><p>'+esc(groupName(a.groupId))+'</p><div class="card-foot"><span>'+esc(kindNames[kind])+' <i>·</i> '+a.files.length+' 个文件</span><b>查看 <span aria-hidden="true">›</span></b></div></div></a>';
}
function listRow(a) {
  return '<a class="list-row" href="'+assetHref(a)+'" aria-label="查看 '+esc(a.name)+'"><div class="list-name"><div class="mini-art">'+thumbnail(a)+'</div><strong>'+esc(a.name)+'</strong></div><span>'+esc(groupName(a.groupId))+'</span><span>'+esc(kindNames[assetType(a)])+'</span><span>'+a.files.length+'</span><b>查看 ›</b></a>';
}
function visibleAssets() {
  const id = route().groupId;
  const q = searchBox.value.trim().toLocaleLowerCase();
  return data.assets.filter(a => (!id || a.groupId===id) && (!category || category===assetType(a)) &&
    (!q || [a.name,a.description,groupName(a.groupId),...a.files.map(f=>f.name)].join(" ").toLocaleLowerCase().includes(q)));
}
function releaseMedia() {
  generation++;
  for (const url of urls.values()) URL.revokeObjectURL(url);
  urls.clear();
}
function renderResults() {
  releaseMedia();
  const items=visibleAssets();
  const filtered=!!(category||searchBox.value.trim());
  $("#result-count").textContent = items.length + " 件资产";
  if (!items.length) {
    $("#results").innerHTML = '<section class="empty"><span class="empty-folder" aria-hidden="true">'+folder+'</span><h2>'+(filtered?"没有找到匹配的资产":"这个资产组还是空的")+'</h2><p>'+(filtered?"试试其他名称或文件类型。":"可以先建一件资产，再把模型、图片或视频放进来。")+'</p><button type="button" class="secondary" data-cmd="'+(filtered?"clear":"new-asset")+'">'+(filtered?"清除筛选":"新建第一件资产")+'</button></section>';
    return;
  }
  $("#results").innerHTML = viewMode==="grid" ? '<div class="gallery">'+items.map(card).join("")+'</div>' :
    '<div class="file-list"><div class="list-head"><span>名称</span><span>资产组</span><span>类型</span><span>文件数</span><span></span></div>'+items.map(listRow).join("")+'</div>';
  renderThumbs(generation).catch(() => {});
}
function collection() {
  const {groupId} = route();
  if(groupId && !data.groups.some(g=>g.id===groupId)) { unavailable("找不到这个资产组"); return; }
  lastCollection=groupId || "";
  document.title=(groupId?groupName(groupId):"全部资产")+" · 资产管理";
  workspace.innerHTML = mobileGroups(groupId)+'<div class="page-head"><div><div class="crumb">资产库'+(groupId?' <span>/</span> 资产组':'')+'</div><h1>'+esc(groupId?groupName(groupId):"全部资产")+'</h1></div><button type="button" data-cmd="new-asset" class="primary">'+add+'新建资产</button></div>'+
    '<div class="toolbar"><div><span id="result-count"></span><span class="divider"></span><label class="type-select"><span class="sr">筛选文件类型</span><select id="kind"><option value="">全部类型</option>'+kinds.map(k=>'<option value="'+k+'" '+(category===k?'selected':'')+'>'+esc(kindNames[k])+'</option>').join("")+'</select></label></div>'+
    '<div class="view-switch" aria-label="排列方式"><button type="button" aria-label="缩略图视图" aria-pressed="'+(viewMode==="grid")+'" data-cmd="grid"><span aria-hidden="true" class="grid-glyph"></span></button><button type="button" aria-label="列表视图" aria-pressed="'+(viewMode==="list")+'" data-cmd="list"><span aria-hidden="true" class="list-glyph"></span></button></div></div><div id="results"></div>';
  renderResults();
}
function unavailable(message) {
  workspace.innerHTML='<div class="empty"><h1>'+esc(message)+'</h1><a class="secondary" href="#library">返回全部资产</a></div>';
}
function fileButton(f) {
  return '<button class="file-row" type="button" data-file-id="'+esc(f.id)+'" aria-pressed="'+(f.id===currentFile)+'"><span class="file-page" aria-hidden="true"></span><span class="file-name">'+esc(f.name)+'<small>'+esc(f.label||kindNames[fileType(f)])+'</small></span><span class="file-size">'+formatSize(f.bytes)+'</span></button>';
}
function detail() {
  releaseMedia();
  const a=activeAsset();
  if (!a) { unavailable("找不到这件资产"); return; }
  const key=assetHref(a);
  if(key !== lastAsset) currentFile=null;
  lastAsset=key;
  const f=activeFile();
  currentFile=f?.id || null;
  document.title=a.name+" · 资产管理";
  workspace.innerHTML='<div class="detail-top"><a class="back" href="'+groupHref(lastCollection)+'">‹ 返回资产库</a><button type="button" class="inline" data-cmd="rename">编辑资产</button></div>'+
    '<div class="detail-title"><h1>'+esc(a.name)+'</h1><a class="group-tag" href="'+groupHref(a.groupId)+'">'+folder+esc(groupName(a.groupId))+'</a></div>'+
    '<div class="detail-grid"><section class="preview-panel" aria-label="文件预览"><div id="stage" class="stage"></div><div class="preview-bottom" id="preview-bar"></div></section>'+
    '<section class="asset-files"><div class="files-head"><h2>文件 <small>'+a.files.length+'</small></h2><button type="button" class="secondary small" data-cmd="add-files">'+add+'添加文件</button></div>'+
    '<div class="file-rows">'+a.files.map(fileButton).join("")+'</div>'+(a.description?'<div class="detail-note"><h3>说明</h3><p>'+esc(a.description)+'</p></div>':'')+'</section></div>';
  const previewToken=generation;
  renderPreview(a,f,previewToken).catch(()=>{ if(generation===previewToken) showFallback(f,"文件预览未能载入，可下载原文件查看。"); });
}
function fallbackHTML(message, a = null) {
  return (a?.cover?'<img class="fallback-poster" src="'+esc(a.cover)+'" alt="'+esc(a.name)+'预览图">':'')+
    '<p class="fallback-message">'+esc(message)+'</p>';
}
function showFallback(f, text) {
  const stage=$("#stage");
  if(!stage)return;
  const asset=activeAsset();
  const poster=asset?.files[0]?.id===f?.id && asset?.cover ? asset : null;
  stage.innerHTML=fallbackHTML(text,poster);
  stage.dataset.state="fallback";
  const caption=$("#preview-bar span");
  if(caption)caption.textContent=poster?"资产预览图":"原文件";
}
function downloadLink(url,name) {
  return '<a class="download" href="'+esc(url)+'" download="'+esc(name)+'">下载原文件 <span aria-hidden="true">↓</span></a>';
}
async function renderPreview(a,f,token) {
  const stage=$("#stage"), bar=$("#preview-bar");
  if (!f) {
    stage.innerHTML='<div class="empty in-stage"><h2>这件资产还没有文件</h2><button type="button" data-cmd="add-files" class="primary">'+add+'添加第一个文件</button></div>';
    stage.dataset.state="empty"; return;
  }
  if(f.node) {stage.innerHTML=fallbackHTML("这是模型中的部件名称，可在相应模型中查看。"); bar.textContent=f.name;return;}
  if(!f.src && !f.blobKey) {
    stage.innerHTML='<div class="empty in-stage"><h2>请关联原文件</h2><p>旧版只保存了这份文件的登记信息。</p><button class="secondary" data-cmd="associate">选择原文件</button></div>';
    bar.textContent=f.name; return;
  }
  const url=f.src || await blobURL(f.blobKey,token);
  if(token!==generation) return;
  if(!url) {showFallback(f,"没有读到文件，请重新添加原文件。"); return;}
  const kind=fileType(f);
  let caption=kindNames[kind]+"预览";
  if(kind==="model") caption="拖动旋转 · 滚轮缩放";
  if(kind==="file") caption="原文件";
  bar.innerHTML='<span>'+esc(caption)+'</span>'+downloadLink(url,f.name);
  if(kind==="image" || kind==="video" || kind==="audio") {
    const tag=kind==="image"?"img":kind;
    const node=document.createElement(tag);
    if(tag==="img") node.alt=a.name+" · "+f.name;
    else {node.controls=true;node.preload="metadata";if(tag==="video") node.playsInline=true;}
    node.addEventListener("error",()=>{if(token===generation)showFallback(f,"浏览器无法显示这份文件，可以下载原文件查看。");});
    stage.replaceChildren(node);node.src=url;stage.dataset.state=kind;return;
  }
  if(kind==="text") {
    const response=f.blobKey ? await readBlob(f.blobKey) : await fetch(url).then(r=>{if(!r.ok)throw Error("读取文件失败。");return r.blob();});
    const limit=256*1024, text=await response.slice(0,limit).text();
    if(token!==generation)return;
    const pre=document.createElement("pre");pre.textContent=text+(response.size>limit?"\n\n已显示前 256 KB，可下载完整文件。":"");
    stage.replaceChildren(pre);stage.dataset.state="text";return;
  }
  if(kind!=="model") {
    showFallback(f,"可下载原文件，用对应的软件打开。"); return;
  }
  stage.innerHTML=a.cover && f.id===a.files[0].id ? '<img class="fallback-poster" src="'+esc(a.cover)+'" alt="'+esc(a.name)+'渲染图"><span class="load-info">正在载入模型…</span>' : '<p class="load-info">正在载入模型…</p>';
  const poster = f.id===a.files[0].id?a.cover:null;
  viewerModule ||= import("./vendor/model-viewer.4.4.0.min.js").catch(err=>{viewerModule=null;throw err;});
  await viewerModule;
  if(token!==generation)return;
  const viewer=document.createElement("model-viewer");
  viewer.setAttribute("alt",a.name+" · "+f.name);
  viewer.setAttribute("camera-controls","");
  viewer.setAttribute("interaction-prompt","none");
  viewer.setAttribute("loading","eager");
  viewer.setAttribute("camera-orbit","36deg 65deg auto");
  viewer.setAttribute("shadow-intensity","0.45");
  viewer.setAttribute("touch-action","pan-y");
  if(poster) viewer.setAttribute("poster",poster);
  viewer.addEventListener("load",()=>{
    if(token!==generation)return;
    stage.dataset.state="model";
    if(f.blobKey && a.files[0]?.id===f.id && !a.cover && !a.posterKey && !a.files.some(item=>fileType(item)==="image")) {
      saveModelThumbnail(viewer,a).catch(()=>{}); // The original file remains usable if a cover cannot be generated.
    }
  },{once:true});
  viewer.addEventListener("error",()=>{if(token===generation) showFallback(f,"三维预览未能加载，可以下载原模型。");},{once:true});
  stage.replaceChildren(viewer);stage.dataset.state="loading-model";viewer.src=url;
}
async function saveModelThumbnail(viewer,asset) {
  const shot=await viewer.toBlob({mimeType:"image/png"});
  const bitmap=await createImageBitmap(shot);
  const canvas=document.createElement("canvas");
  const scale=Math.min(1,480/Math.max(bitmap.width,bitmap.height));
  canvas.width=Math.max(1,Math.round(bitmap.width*scale));
  canvas.height=Math.max(1,Math.round(bitmap.height*scale));
  const ctx=canvas.getContext("2d");
  ctx.fillStyle="#e5ebe6";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
  bitmap.close();
  const poster=await new Promise(resolve=>canvas.toBlob(resolve,"image/webp",.82));
  if(!poster)return;
  const saved=await editAsset(asset.groupId,asset.id,{poster});
  const inList=data.assets.find(a=>a.id===asset.id && a.groupId===asset.groupId);
  if(inList)inList.posterKey=saved.posterKey;
  if(!route().assetId)renderResults();
}
function render() {
  if(!initialized)return;
  renderNav();
  if(route().assetId) detail(); else {lastAsset="";collection();}
}
function field(label,html) {return '<label class="field"><span>'+label+'</span>'+html+'</label>';}
function fileInput(required=false) {
  return field("本机文件",'<input name="files" type="file" multiple '+(required?"required":"")+'>');
}
function modal(title,html,submit,handler) {
  $("#dialog-title").textContent=title; $("#fields").innerHTML=html;$("#error").hidden=true;
  $("#confirm").textContent=submit;action=handler;editor.showModal();
}
function groupForm() {
  modal("新建资产组",field("资产组名称",'<input name="name" required maxlength="100" placeholder="例如 生产线零部件" autofocus>'),"创建资产组",async fd=>{
    const id=await createGroup(String(fd.get("name")));
    return {hash:groupHref(id),message:"已创建资产组"};
  });
}
function assetForm() {
  const dest=route().groupId || data.groups[0]?.id;
  modal("新建资产",field("资产名称",'<input name="name" required maxlength="160" placeholder="例如 输送带驱动轮" autofocus>')+
    field("放入资产组",'<select name="group" required>'+groupOptions(dest)+'</select>')+
    fileInput()+'<p class="form-hint">可以先创建，再添加文件。</p>',"创建资产",async fd=>{
      const files=fd.getAll("files").filter(f=>f.name);
      const a=await createAsset(String(fd.get("group")),String(fd.get("name")),"",files);
      return {hash:assetHref(a),message:"已创建资产"};
    });
}
function attachForm() {
  const a=activeAsset();if(!a)return;
  modal("添加文件",'<p class="form-target">'+esc(a.name)+'</p>'+fileInput(true),"保存文件",async fd=>{
    const fs=fd.getAll("files").filter(f=>f.name);if(!fs.length)throw Error("请选择文件。");
    const next=await editAsset(a.groupId,a.id,{files:fs});
    currentFile=next.files[next.files.length-fs.length].id;
    return {hash:assetHref(a),message:"文件已保存"};
  });
}
function renameForm() {
  const a=activeAsset();if(!a)return;
  modal("编辑资产",field("资产名称",'<input name="name" required maxlength="160" value="'+esc(a.name)+'" autofocus>')+
    field("说明（选填）",'<textarea name="desc" maxlength="1500">'+esc(a.description)+'</textarea>'),"保存修改",async fd=>{
      await editAsset(a.groupId,a.id,{name:String(fd.get("name")),description:String(fd.get("desc"))});return {hash:assetHref(a),message:"已保存修改"};
    });
}
function associateForm() {
  const a=activeAsset(), item=activeFile();if(!item?.legacy)return;
  modal("关联原文件",'<p class="form-target">'+esc(item.name)+'</p>'+field("选择本机原件",'<input type="file" name="file" required>'),"保存原件",async fd=>{
    const file=fd.get("file");if(!file?.name)throw Error("请选择原文件。");
    if(item.sha256) {
      const digest=new Uint8Array(await crypto.subtle.digest("SHA-256",await file.arrayBuffer()));
      const hex=Array.from(digest,b=>b.toString(16).padStart(2,"0")).join("");
      if(hex.toLowerCase()!==item.sha256.toLowerCase())throw Error("文件内容与原登记记录不一致，请选择原来的文件。");
    } else if(file.name!==item.name || (Number.isFinite(item.bytes)&&item.bytes!==file.size)) throw Error("文件名或大小与原记录不同。");
    await editAsset(a.groupId,a.id,{associate:{id:item.id,file}});return {hash:assetHref(a),message:"已保存原件"};
  });
}
function closeDialog(){if(!busy && editor.open)editor.close();}
function clearFilters(){searchBox.value="";category="";}
document.addEventListener("click",e=>{
  const file=e.target.closest("[data-file-id]");
  if(file) {currentFile=file.dataset.fileId;detail();return;}
  const anchor=e.target.closest(".nav-item,.brand,.group-tag");
  if(anchor) {clearFilters();if(anchor.hash===location.hash)render();}
  const control=e.target.closest("[data-cmd]");if(!control)return;
  const cmd=control.dataset.cmd;
  if(cmd==="new-group")groupForm();
  if(cmd==="new-asset")assetForm();
  if(cmd==="add-files")attachForm();
  if(cmd==="rename")renameForm();
  if(cmd==="associate")associateForm();
  if(cmd==="close")closeDialog();
  if(cmd==="clear"){clearFilters();collection();}
  if(cmd==="grid"||cmd==="list") {
    viewMode=cmd;try{localStorage.setItem("asset-team.library.view",cmd);}catch{}
    collection();
  }
});
document.addEventListener("change",e=>{
  if(e.target.id==="kind"){category=e.target.value;renderResults();}
  if(e.target.id==="mobile-group"){clearFilters();changeRoute(groupHref(e.target.value));}
  if(e.target.name==="files" && form.elements.name && !form.elements.name.value && e.target.files[0]) {
    form.elements.name.value=e.target.files[0].name.replace(/\.[^.]+$/,"");
  }
});
searchBox.addEventListener("input",()=>{if(!initialized)return;if(route().assetId)changeRoute("#library");else renderResults();});
editor.addEventListener("cancel",e=>{if(busy)e.preventDefault();});
form.addEventListener("submit",async e=>{
  e.preventDefault();if(busy || !action)return;
  busy=true;$("#confirm").disabled=true;$("#error").hidden=true;
  try {
    const outcome=await action(new FormData(form));
    data=await inventory();clearFilters();editor.close();changeRoute(outcome.hash);
    sync?.postMessage("updated");notify(outcome.message);
  } catch(err) {
    $("#error").textContent=err.name==="QuotaExceededError"?"浏览器存储空间不足，未保存。请选择较小的文件。":err.message||"保存失败，请重试。";
    $("#error").hidden=false;
  } finally {busy=false;$("#confirm").disabled=false;}
});
window.addEventListener("hashchange",()=>{closeDialog();render();window.scrollTo(0,0);});
sync?.addEventListener("message",async()=>{if(!initialized)return;data=await inventory();if(!editor.open)render();});
try {
  await openLibrary();data=await inventory();initialized=true;render();
} catch(err) {
  workspace.innerHTML='<section class="empty"><h1>资产库没有打开</h1><p>此页面需要本机浏览器存储。请允许本地存储后重新加载。</p></section>';
  console.error(err);
}

