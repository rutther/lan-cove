"use strict";

const $ = (s) => document.querySelector(s);
const main = $("#main"), dialog = $("#dialog"), form = $("#dialog-form");
const categories = ["模型","材质","图像","动画","文档","其他"];
const rights = {internal:"内部使用", public:"可公开使用", unknown:"许可待确认"};
const states = {pending:"待审",approved:"已审定",returned:"已退修",pin:"尚未核对",match:"文件相符",mismatch:"文件有差异"};
const filter = {q:"",cat:"",status:"",useQ:"",verify:""};
let assets = [], uses = [], current = null, selected = null, routeNumber = 0, onSubmit = null;
let noticeTimer;

function esc(x) {
  return String(x ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function vnum(n) { return "v"+String(n).padStart(2,"0"); }
function when(s) { return s ? new Date(s).toLocaleString(window.LanCoveI18n?.language||"zh-CN",{hour12:false}) : ""; }
function size(n) { return n>=1048576?(n/1048576).toFixed(1)+" MiB":Math.max(1,Math.round(n/1024))+" KiB"; }
function tag(s) { return `<span class="tag ${esc(s)}">${esc(states[s]||s)}</span>`; }
function btn(label, action, cls="", id="") { return `<button type="button" class="${cls}" data-do="${action}" data-id="${esc(id)}">${esc(label)}</button>`; }
function options(items,value) {
  return items.map(item=>{const [k,label,userName]=Array.isArray(item)?item:[item,item];
    return `<option value="${esc(k)}"${userName?' translate="no"':""}${k===value?" selected":""}>${esc(label)}</option>`;}).join("");
}
function field(label,control,hint="") {
  return `<label class="field"><span>${esc(label)}</span>${control}${hint?`<small>${esc(hint)}</small>`:""}</label>`;
}
function textField(label,name,value="",limit=140,must=false) {
  return field(label,`<input name="${name}" value="${esc(value)}" maxlength="${limit}" ${must?"required":""}>`);
}
function area(label,name,val="") { return field(label,`<textarea name="${name}" rows="2" maxlength="1500">${esc(val)}</textarea>`); }
function selectField(label,name,items,value) { return field(label,`<select name="${name}" required>${options(items,value)}</select>`); }
function assetFields(a={}) { return textField("资产名称","name",a.name,140,true)
  +selectField("类别","category",categories,a.category||"模型")
  +textField("负责人（选填）","owner",a.owner,100)+area("说明（选填）","description",a.description); }
function fileFields() {
  return field("资产文件",'<input type="file" name="file" required>',"单个文件上限 256 MiB。有外部依赖时，可将整套文件打成 ZIP。")
  +field("预览图（选填）",'<input type="file" name="preview" accept="image/jpeg,image/png">',"PNG 或 JPEG，最多 12 MiB。")
  +selectField("使用许可","rights",Object.entries(rights),"internal")+area("版本说明（选填）","note");
}
function picture(hash,filename,cls,name) {
  const ext=(filename||"文件").split(".").pop().slice(0,9).toUpperCase();
  return `<div class="${cls}">${hash?`<img src="/api/images/${esc(hash)}" alt="${esc(name)}的版本预览">`:`<span class="blankpic">${esc(ext)}</span>`}</div>`;
}
function title(t,desc,action="",userContent=false) {return `<div class="titlebar"><div><h1${userContent?' translate="no"':''}>${esc(t)}</h1>${desc?`<p${userContent?' translate="no"':''}>${esc(desc)}</p>`:""}</div>${action}</div>`;}
function search(id,placeholder,value) {return `<label class="search"><input type="search" id="${id}" aria-label="${placeholder}" placeholder="${placeholder}" value="${esc(value)}"></label>`;}
function selectFilter(id,label,items,val) {return `<select id="${id}" aria-label="${label}">${options([["",label],...items],val)}</select>`;}
function notify(msg) {$("#notice").textContent=msg;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{$("#notice").textContent="";},4000);}
async function api(path,method="GET",data=null) {
  const headers = method==="GET"?{}:{"X-Library-Request":"1"};
  let payload=data;
  if(data!==null && !(data instanceof FormData)){headers["Content-Type"]="application/json";payload=JSON.stringify(data);}
  let res;
  try {res=await fetch("/api/"+path,{method,headers,body:payload});} catch {throw Error("无法连接本机资料库。请确认程序仍在运行。");}
  const type=res.headers.get("Content-Type")||"";
  const body=type.includes("json")?await res.json():null;
  if(!res.ok){const error=Error(body?.error||"操作失败。请检查资料库后重试。");error.status=res.status;throw error;}
  return body;
}

function card(a) {
  return `<a class="card" href="#/asset/${a.id}" aria-label="打开${esc(a.name)}">${picture(a.preview,a.filename,"cardimage",a.name)}
    <div class="cardbody"><div class="split"><span class="meta">${esc(a.category)} · ${esc(a.filename.split(".").pop().toUpperCase())}</span>${tag(a.status)}</div>
    <h2>${esc(a.name)}</h2><div class="split"><span class="ver">${vnum(a.num)}</span><span class="meta">${a.use_count} 个使用位置</span></div></div></a>`;
}
function showCards() {
  const q=filter.q.trim().toLocaleLowerCase();
  const rows=assets.filter(a=>(!q||[a.name,a.owner,a.description,a.filename].join(" ").toLocaleLowerCase().includes(q))
    &&(!filter.cat||a.category===filter.cat)&&(!filter.status||a.status===filter.status));
  $("#counts").textContent="共 "+rows.length+" 项";
  $("#results").innerHTML=rows.length?`<div class="grid">${rows.map(card).join("")}</div>`:
    `<div class="empty"><h2>没有匹配的资产</h2><p>换个关键词，或清除筛选查看全部资产。</p>${btn("清除筛选","clear")}</div>`;
}
function libraryView() {
  document.title="资产库 · 资产组工作台";
  main.innerHTML=title("资产库","浏览制作文件、审定版本，查看哪些作品正在选用。",btn("＋ 添加资产","new","primary"))+
  (assets.length?`<div class="tools">${search("q","搜索名称、负责人或文件名",filter.q)}<div class="filters">
    ${selectFilter("cat","全部类别",categories,filter.cat)}${selectFilter("status","全部审定状态",["pending","approved","returned"].map(k=>[k,states[k]]),filter.status)}<span class="counter" id="counts"></span></div></div><section id="results" aria-label="资产列表"></section>`:
    `<div class="empty"><h2>资料库还是空的</h2><p>添加第一个制作文件，或用三件示例模型体验审定和选用。</p><div class="row">${btn("添加第一个资产","new","primary")}${btn("载入示例资产","demo")}</div></div>`);
  if(assets.length)showCards();
}
function useRows(rows,global=false) {
  if(!rows.length)return '<p class="mutedblock">这里还没有登记的使用位置。</p>';
  return `<div class="uselist">${rows.map(u=>`<article class="useline"><div><strong translate="no">${esc(u.place)}</strong>
    <small><span translate="no">${esc(u.project)}</span> · <span>${esc(u.kind)}</span> · ${u.scope==="public"?"公开":"内部"}${global?` · <a translate="no" href="#/asset/${u.asset}/${u.version}">${esc(u.asset_name)}</a>`:""}</small></div>
    <div class="row"><span class="ver">${vnum(u.num)}</span>${tag(u.verification)}${btn("管理","manage","smallbtn",u.id)}</div></article>`).join("")}</div>`;
}
function drawUses() {
  const q=filter.useQ.trim().toLocaleLowerCase();
  const rows=uses.filter(u=>(!q||[u.project,u.place,u.asset_name].join(" ").toLocaleLowerCase().includes(q))
    &&(!filter.verify||u.verification===filter.verify));
  $("#use-results").innerHTML=useRows(rows,true);
  $("#use-count").textContent="共 "+rows.length+" 处";
}
function usesView() {
  document.title="使用位置 · 资产组工作台";
  main.innerHTML=title("使用位置","查看每个镜头或网页选定的版本，以及交付文件的核对结果。")+
    `<div class="tools">${search("use-q","搜索项目、位置或资产",filter.useQ)}<div class="filters">${selectFilter("verify","全部核对状态",["pin","match","mismatch"].map(k=>[k,states[k]]),filter.verify)}<span class="counter" id="use-count"></span></div></div><section id="use-results"></section>`;
  drawUses();
}
function detailView(a,versionId) {
  current=a;
  selected=a.versions.find(v=>v.id===versionId)||a.versions[0];
  const v=selected;
  document.title=a.name+" · 资产组工作台";
  const facts=[["文件",v.filename+" · "+size(v.size)],["使用许可",rights[v.rights]],["版本说明",v.note||"—"],["登记时间",when(v.created)]];
  if(v.reviewed)facts.push(["审定记录",[v.reviewer,when(v.reviewed),v.review_note].filter(Boolean).join(" · ")]);
  main.innerHTML=`<a href="#/assets" class="back">← 资产库</a>`+title(a.name,[a.category,a.owner].filter(Boolean).join(" · "),btn("＋ 添加版本","version","primary"),true)+
    `<div class="columns"><section class="panel">${picture(v.preview,v.filename,"bigimage",a.name)}
    <div class="inside"><div class="sectionhead"><h2>资产资料</h2>${btn("编辑资料","edit","smallbtn")}</div><p class="dim"${a.description?' translate="no"':""}>${esc(a.description||"尚未填写资产说明。")}</p></div></section>
    <section class="panel pad"><div class="sectionhead"><h2>版本</h2>${tag(v.status)}</div><nav aria-label="选择版本" class="versionlist">${a.versions.map(x=>`<a aria-current="${x.id===v.id}" href="#/asset/${a.id}/${x.id}">${vnum(x.num)}</a>`).join("")}</nav>
    <dl class="facts">${facts.map(([k,val])=>`<dt>${esc(k)}</dt><dd${["文件","版本说明","审定记录"].includes(k)?' translate="no"':""}>${esc(val)}</dd>`).join("")}</dl>
    <details><summary>文件指纹 SHA-256</summary><code class="digest">${esc(v.digest)}</code></details>
    <div class="row space">${v.status==="pending"?btn("审定版本","review","primary"):v.status==="approved"?btn("登记使用","use","primary"):""}
    <a class="btn" href="/api/versions/${v.id}/file" download>下载文件</a></div></section></div>
    <section class="section"><div class="sectionhead"><h2>使用位置 <span class="counter">${a.uses.length} 处</span></h2></div>${useRows(a.uses)}</section>`;
}
async function route() {
  const stamp=++routeNumber;
  const [,page,key,ver]=location.hash.replace(/^#/,"").split("/");
  const active=["assets","asset"].includes(page)?"assets":["uses","projects","members"].includes(page)?page:"desk";
  for(const tab of ["desk","projects","members","assets","uses"]) {
    const nav=$("#nav-"+tab);
    if(tab===active)nav.setAttribute("aria-current","page");else nav.removeAttribute("aria-current");
  }
  try {
    if(!await sessionReady(page,key) || stamp!==routeNumber)return;
    if(!["asset","assets","uses"].includes(page)){
      await teamView(page,key,stamp);return;
    }
    if(page==="asset"&&key){
      const a=await api("assets/"+encodeURIComponent(key));if(stamp!==routeNumber)return;detailView(a,ver);
    } else if(page==="uses"){
      const rows=await api("uses");if(stamp!==routeNumber)return;uses=rows;current=null;usesView();
    } else {
      const rows=await api("assets");if(stamp!==routeNumber)return;
      assets=rows.sort((a,b)=>b.use_count-a.use_count||a.name.localeCompare(b.name,"zh-CN"));current=null;libraryView();
    }
  } catch(e) {if(stamp===routeNumber)main.innerHTML=title("无法打开这一页",e.message)+btn("重试","reload")+ ' <a class="btn" href="#/assets">返回资产库</a>';}
}
function modal(label,body,submit,fn,extra="") {
  $("#dialog-title").textContent=label;
  $("#dialog-body").innerHTML=body;
  $("#dialog-error").hidden=true;
  $("#dialog-actions").innerHTML=extra+(submit?btn("取消","close")+
    `<button type="submit" class="primary">${esc(submit)}</button>`:btn("关闭","close"));
  onSubmit=fn;
  if(!dialog.open)dialog.showModal();
}
function showErr(e) {const p=$("#dialog-error");p.textContent=e.message||String(e);p.hidden=false;}
form.addEventListener("submit",async e=>{
  e.preventDefault();if(!onSubmit)return;
  const submit=form.querySelector('[type="submit"]');submit.disabled=true;
  try {await onSubmit(new FormData(form));} catch(err){showErr(err);} finally{submit.disabled=false;}
});
async function done(message,hash=null) {
  dialog.close();notify(message);
  if(hash&&location.hash!==hash)location.hash=hash;else await route();
}
function pairValues(a){return Object.fromEntries(["name","category","owner","description"].map(k=>[k,a[k]]));}
function locateUse(id){return (current?.uses||uses).find(u=>u.id===id);}
async function manage(id) {
  const u=locateUse(id); if(!u)throw Error("使用位置已变化，请刷新后重试。");
  const history=await api("uses/"+id+"/history");
  modal(u.place,`<p class="dim">${esc(u.project)} · ${esc(u.asset_name)} · ${vnum(u.num)}</p>
    <p class="row space">${tag(u.verification)}${btn("核对交付文件","check","smallbtn",id)}${btn("切换选用版本","switch","smallbtn",id)}</p>
    <h3 class="section">使用记录</h3><ul class="history">${history.map(e=>`<li>${e.action==="pin"?"选用 "+vnum(e.num):esc(states[e.action])+" · "+esc(e.detail)}<time>${esc(when(e.created))}</time></li>`).join("")}</ul>`,null,null);
}
const actions={
  close:()=>dialog.close(),reload:route,
  clear:()=>{Object.assign(filter,{q:"",cat:"",status:""});libraryView();},
  demo:()=>modal("载入示例资产","<p>将三件原创模型、四个版本和两处示例选用记录加入当前空库。</p>","载入示例",async()=>{await api("demo","POST",{});await done("已载入示例资产");}),
  new:()=>modal("添加资产",assetFields()+fileFields(),"存入资产库",async data=>{const res=await api("assets","POST",data);await done("资产已登记，首版待审","#/asset/"+res.id);}),
  edit:()=>{const a=current;modal("编辑资产资料",assetFields(a),"保存资料",async data=>{
    await api("assets/"+a.id,"PATCH",{...Object.fromEntries(data),previous:pairValues(a)});await done("资料已保存");});},
  version:()=>{const a=current;modal("添加版本",`<p class="dim">${esc(a.name)} · 新版本 ${vnum(a.versions[0].num+1)}</p>`+fileFields(),"保存新版本",async data=>{
    const res=await api("assets/"+a.id+"/versions","POST",data);await done("新版本已登记","#/asset/"+a.id+"/"+res.version);});},
  review:()=>{const v=selected;modal("审定 "+vnum(v.num),selectField("审定结果","status",[["approved","审定通过"],["returned","退回修改"]],"approved")+
    textField("审定人（选填）","reviewer","",100)+area("审定意见","review_note"),"保存审定结果",async data=>{
    if(data.get("status")==="returned"&&!data.get("review_note").trim())throw Error("退修时请写明要修改的地方。");
    await api("versions/"+v.id+"/review","POST",Object.fromEntries(data));await done("审定结果已保存");});},
  use:()=>{const v=selected,a=current;modal("登记使用",`<p class="dim">${esc(a.name)} · ${vnum(v.num)}</p>`+
    textField("项目","project","",180,true)+textField("位置名称","place","",180,true)+selectField("用途","kind",["镜头","网页","其他"],"镜头")+
    selectField("发布范围","scope",[["internal","内部"],["public","公开"]],"internal"),"登记选用",async data=>{
    await api("uses","POST",{...Object.fromEntries(data),asset:a.id,version:v.id});await done("已登记这处选用");});},
  manage,
  check:id=>{const u=locateUse(id);modal("核对交付文件",`<p class="dim">${esc(u.place)} · ${vnum(u.num)}</p>`+field("此位置实际收到的文件",'<input type="file" name="file" required>',"系统按文件内容核对。核对记录保留文件名与摘要。"),"开始核对",async data=>{
    data.set("generation",String(u.generation));const r=await api("uses/"+id+"/verify","POST",data);await done(r.match?"交付文件与选用版本相符":"发现差异，已记入使用记录");});},
  switch:async id=>{const u=locateUse(id);const a=await api("assets/"+u.asset);
    const vers=a.versions.filter(v=>v.id!==u.version&&v.status==="approved"&&(u.scope!=="public"||v.rights==="public"));
    if(!vers.length){modal("切换选用版本","<p>当前没有其他适用于该位置的已审定版本。</p>",null,null);return;}
    modal("切换选用版本",`<p class="dim">${esc(u.project)} / ${esc(u.place)} · 当前 ${vnum(u.num)}</p>`+
    selectField("选用版本","version",vers.map(v=>[v.id,vnum(v.num)+" · "+v.filename]),vers[0].id)+
    '<p class="help">此操作更新这一处的登记。替换作品里的实际文件后，请重新核对。</p>',"确定切换",async data=>{
    await api("uses/"+id+"/version","POST",{version:data.get("version"),generation:u.generation});await done("已切换选用版本");});},
  backup:()=>modal("备份工作区","<p>下载一个 ZIP，内含项目、成员、任务历史、文件版本和交付记录。</p><p class='help'>恢复时在桌面启动器选择「恢复备份」，软件将另建资料库。</p>",null,null,'<a class="btn primary" href="/api/backup" download>下载完整备份</a>'),
  about:()=>modal("关于资产组工作台","<p>版本 0.1.0 · MIT 许可证</p><p class='help'>数据保存在这台电脑，浏览器关闭后仍可再次打开。Windows 启动器显示当前资料目录。</p>",null,null)
};
document.addEventListener("click",async e=>{
  const el=e.target.closest("[data-do]");if(!el||!actions[el.dataset.do])return;
  try{await actions[el.dataset.do](el.dataset.id);}catch(err){if(dialog.open)showErr(err);else notify(err.message);}
});
document.addEventListener("input",e=>{if(e.target.id==="q"){filter.q=e.target.value;showCards();}
  if(e.target.id==="use-q"){filter.useQ=e.target.value;drawUses();}});
document.addEventListener("change",e=>{if(["cat","status"].includes(e.target.id)){filter[e.target.id]=e.target.value;showCards();}
  if(e.target.id==="verify"){filter.verify=e.target.value;drawUses();}});
window.addEventListener("hashchange",()=>{if(dialog.open)dialog.close();route();window.scrollTo(0,0);});
