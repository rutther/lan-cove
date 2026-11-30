import {$,api,escape as h,enc,fmt,date,notify,folderPath,folderOptions,copy} from "./common.js";
import {assetForm,groupForm,versionForm,decision,locationForm,manageTags,saveFilter,moveForm} from "./forms.js";
import {groupTree,toggleBranch} from "./groups.js";
import {mountOverview,overviewMarkup} from "./overview.js";

let info, current=null, version=null, selected=null, generation=0, modality="tree", lastList="#/", debounce;
const viewStorageKey="asset-team.studio-view";
try {
  const saved=sessionStorage.getItem(viewStorageKey);
  if (["tree","grid","list"].includes(saved)) modality=saved;
} catch { /* The workspace can still open without session storage. */ }
let overview;
let selectionItems = [];
let picking=false, downloading=false;
const picked=new Map();
const main=$("#workspace"), input=$("#search");
const icon='<span class="folder-icon" aria-hidden="true"></span>';
const readOnlyActions=new Set(["new","edit","version","delete","untrash","restore-version","edit-group","delete-group","tags","save-filter"]);
const btn=(name,act,cls="secondary")=>info?.can_manage===false && readOnlyActions.has(act) && !(act==="new" && info.can_create || act==="version" && info.can_upload)?"":'<button type="button" class="'+cls+'" data-act="'+act+'">'+h(name)+'</button>';
const url=(v,f,inline=false)=>"/api/v1/versions/"+enc(v)+"/files/"+f+(inline?"?inline=1":"");
main.addEventListener("error",e=>{
  const el=e.target;
  if(!(el instanceof Element) || !el.matches("img,audio,video"))return;
  const stage=el.closest(".stage"), card=el.closest(".card-art,.mini-art");
  if(!stage && !card)return;
  const message=document.createElement(stage?"p":"div");
  message.className=stage?"unsupported":"art-txt";
  message.textContent=stage?"当前浏览器无法预览这个文件，可下载原文件打开。":(el.closest(".asset-card")?.querySelector(".format")?.textContent||"文件");
  el.replaceWith(message);
},true);
const assetLink=(a,v="",f=0)=>"#/a/"+enc(a)+(v?"?v="+enc(v)+"&f="+Number(f):"");
function openAsset(link) {
  const r=route();
  const origin=r.id?(history.state?.assetList||lastList):listHash(r.params);
  clearTimeout(debounce);debounce=null;
  if(location.hash===link)history.replaceState({assetList:origin},"",link);
  else history.pushState({assetList:origin},"",link);
  return render();
}
function route() {
  const [path,q=""]=location.hash.slice(1).split("?");
  return {id:path?.startsWith("/a/")?path.slice(3):null,params:new URLSearchParams(q)};
}
function listHash(params) {return "#/"+(params.size?"?"+params:"");}
function editedParams(params, edit) {
  const p=new URLSearchParams(params);
  p.delete("offset");
  for(const [key,value] of Object.entries(edit)) {
    p.delete(key);
    for(const v of Array.isArray(value)?value:[value]) if(v) p.append(key,v);
  }
  const folder=p.get("folder");
  if(!folder||folder==="unassigned"||("folder" in edit && !info.folders.some(f=>f.parent===folder)))p.delete("include_children");
  return p;
}
function filters(edit={},replace=false) {
  const r=route(), p=r.id?new URLSearchParams(lastList.split("?")[1]||""):r.params;
  if(debounce) {
    clearTimeout(debounce);debounce=null;
    edit={q:input.value.trim(),...edit};
  }
  const link=listHash(editedParams(p,edit));
  if(replace){history.replaceState(null,"",link);render();}
  else if(location.hash!==link) location.hash=link;else render();
}
const active = v=>v?' aria-current="page"':"";
function scopeHref(params, folder) {
  return listHash(editedParams(params,{folder,trash:null}));
}
function sidebar(p, query=p) {
  const group=p.get("folder"),trash=p.get("trash")==="1";
  const nav=$("#nav"),focus=nav.contains(document.activeElement)?document.activeElement.id:"";
  const href=id=>scopeHref(query,id);
  nav.innerHTML='<a class="nav-item" id="scope-all" data-scope="" href="'+h(href(null))+'"'+active(!trash&&!group)+'><span class="shelf-icon" aria-hidden="true">▦</span><span>全部素材</span><small>'+
    Object.values(info.counts).reduce((a,b)=>a+b,0)+'</small></a>'+
    (!info.restricted_folders && info.features?.includes("folder_scopes")?'<a class="nav-item" id="scope-unassigned" data-scope="unassigned" href="'+h(href("unassigned"))+'"'+active(!trash&&group==="unassigned")+'><span class="inbox-icon" aria-hidden="true"></span><span>未分组</span><small>'+info.unassigned+'</small></a>':"")+
    '<div class="nav-heading">资产组<button type="button" class="quiet rail-create" data-act="group"><span aria-hidden="true">＋</span> 新建资产组</button></div>'+
    groupTree(info,trash?null:group,href)+(info.saved?.length?'<div class="nav-heading">常用筛选</div>'+info.saved.map(s=>'<div class="saved"><a class="nav-item" href="#/?'+h(s.query)+'">'+h(s.name)+'</a><button type="button" class="quiet" data-unpin="'+h(s.id)+'" aria-label="移除常用筛选 '+h(s.name)+'">×</button></div>').join(""):"")+'<div class="rule"></div>'+
    '<a class="nav-item" href="#/?trash=1"'+active(trash)+'><span aria-hidden="true">↶</span><span>回收站</span><small>'+info.trash+'</small></a>';
  if(focus)document.getElementById(focus)?.focus({preventScroll:true});
}
function art(a,index=0) {
  const image='<img loading="'+(index<6?"eager":"lazy")+'" alt="" src="';
  if(a.preview && a.version) return image+'/api/v1/versions/'+enc(a.version)+'/cover">';
  const ext=(a.filename?.split(".").pop()||"").toUpperCase();
  if(info.can_download!==false && a.kind==="drawing" && ext==="SVG") return image+url(a.version,0,true)+'">';
  if(info.can_download!==false && a.kind==="image" && a.version) return image+url(a.version,0,true)+'">';
  return '<div class="art-txt '+h(a.kind)+'">'+h(ext||info.types[a.kind])+'</div>';
}
function resultItem(a, layout, body) {
  if(!picking)return '<a class="'+layout+'" href="'+assetLink(a.id)+'">'+body+'</a>';
  return '<label class="'+layout+' pickable">'+body+'<input type="checkbox" class="pick-item" data-pick="'+h(a.id)+'" data-rev="'+a.rev+
    '" data-name="'+h(a.name)+'" aria-label="选择 '+h(a.name)+'"'+(picked.has(a.id)?" checked":"")+'></label>';
}
function card(a,index) {
  const group=folderPath(info,a.folder);
  const kind='<span class="format">'+h(info.types[a.kind])+'</span>';
  return resultItem(a,"asset-card",'<div class="card-art">'+art(a,index)+kind+'</div>'+
    '<div class="card-info"><div class="card-name"><h2>'+h(a.name)+'</h2><b class="card-version">'+(a.number?"V"+a.number:"空素材")+'</b></div>'+
    '<p title="'+h(group)+'">'+h(group||"未分组")+'</p></div>');

}
function listRow(a,index) {
  return resultItem(a,"list-row",'<div class="list-name"><div class="mini-art">'+art(a,index)+'</div><strong>'+h(a.name)+'</strong></div><span>'+
    h(folderPath(info,a.folder)||"未分组")+'</span><span>'+h(info.types[a.kind])+'</span><span>'+(a.number?"V"+a.number:"空素材")+'</span><b>'+(picking?"":"查看")+'</b>');
}
function endSelection() {
  picking=false;
  picked.clear();
}
function pickItem(box) {
  if(box.checked)picked.set(box.dataset.pick,{id:box.dataset.pick,rev:Number(box.dataset.rev),name:box.dataset.name});
  else picked.delete(box.dataset.pick);
}
function showPickCount() {
  const total=selectionItems.length;
  const all=$("#pick-all");
  if(!all)return;
  const count=picked.size;
  $("#pick-count").textContent="已选 "+count+" 件"+(count>100?" · 单次最多移动 100 件":"");
  const move=$("#move-picked");
  if(move)move.disabled=count===0 || count>100;
  $("#download-picked").disabled=count===0 || downloading;
  all.checked=total>0 && total===count;
  all.indeterminate=count>0 && count<total;
}
const narrowScreen=matchMedia("(max-width:700px)");
const navSwitch=$("#nav-switch");
function setNavigation(open, remember=false) {
  $("#library-sidebar").hidden=!open;
  $(".layout").classList.toggle("nav-expanded",open);
  navSwitch.setAttribute("aria-expanded",String(open));
  navSwitch.title=open?"收起分组导航":"展开分组导航";
  if(remember)try{sessionStorage.setItem("studio.nav."+narrowScreen.matches,String(open));}catch{}
}
function restoreNavigation(){
  let saved=null;
  try{saved=sessionStorage.getItem("studio.nav."+narrowScreen.matches);}catch{}
  setNavigation(saved===null?!narrowScreen.matches:saved==="true");
}
navSwitch.onclick=()=>setNavigation(navSwitch.getAttribute("aria-expanded")!=="true",true);
narrowScreen.addEventListener("change",restoreNavigation);
restoreNavigation();
const header=$(".studio-header");
new ResizeObserver(()=>document.documentElement.style.setProperty("--header-height",header.offsetHeight+"px")).observe(header);
async function list(p,token) {
  if(lastList!==listHash(p))endSelection();
  lastList=listHash(p);current=null;version=null;selected=null;sidebar(p);
  input.value=p.get("q")||"";
  const graphMode=modality==="tree";
  const query=new URLSearchParams(p);
  if(graphMode){
    query.delete("offset");
    query.set("limit","100");
  }
  const result=await api("/assets?"+query);
  if(token!==generation) return;
  if(graphMode && result.total>result.items.length){
    const items=new Map(result.items.map(item=>[item.id,item]));
    for(let offset=result.limit;offset<result.total;offset+=result.limit){
      query.set("offset",String(offset));
      const page=await api("/assets?"+query);
      if(token!==generation) return;
      for(const item of page.items)items.set(item.id,item);
    }
    result.items=[...items.values()];
    result.limit=Math.max(1,result.total);
  }
  if(result.offset>0 && result.items.length===0){
    const lastOffset=Math.max(0,Math.floor((result.total-1)/result.limit)*result.limit);
    filters({offset:lastOffset?String(lastOffset):null},true);
    return;
  }
  if(picking){
    const visible=new Set(result.items.map(a=>a.id));
    for(const id of picked.keys())if(!visible.has(id))picked.delete(id);
    if(!visible.size)endSelection();
  }
  const folder=p.get("folder"), trash=p.get("trash")==="1", narrowed=["q","kind","tag","extension"].some(x=>p.has(x));
  const filtered=!!folder||narrowed;
  const scopeTools=info.features?.includes("folder_scopes");
  const unassigned=scopeTools && folder==="unassigned";
  const group=info.folders.find(x=>x.id===folder);
  const missingGroup=!!folder&&!group&&!unassigned;
  const title=trash?"回收站":unassigned?"未分组":missingGroup?"找不到这个资产组":group?.name||"全部素材";
  document.title=title+" · 览库";
  const typeOptions=Object.entries(info.types).map(([k,n])=>'<option '+(p.get("kind")===k?"selected":"")+' value="'+k+'">'+h(n)+'</option>').join("");
  const tags=p.getAll("tag");
  const hasChildren=group && info.folders.some(f=>f.parent===group.id);
  const direct=hasChildren && p.get("include_children")==="0";
  let emptyGroup=false;
  if(info.can_manage && group && !trash && !narrowed && !hasChildren && result.total===0){
    const deleted=await api("/assets?"+new URLSearchParams({folder,trash:"1",limit:"1"}));
    if(token!==generation)return;
    emptyGroup=deleted.total===0;
  }
  const emptySearch=narrowed||missingGroup||(trash&&!!folder);
  let emptyTitle="素材库里还没有素材";
  if(missingGroup)emptyTitle="请选择其他资产组";
  else if(emptySearch)emptyTitle="没有匹配的素材";
  else if(trash)emptyTitle="回收站是空的";
  else if(unassigned)emptyTitle="暂无未分组素材";
  else if(direct)emptyTitle="本组没有直接归入的素材";
  else if(group)emptyTitle="这个资产组里没有素材";
  selectionItems=result.items;
  const back=folder&&!trash?'<a class="scope-back secondary" data-scope="" href="'+h(scopeHref(p,null))+'" aria-label="返回全部素材"><i aria-hidden="true"></i>全部</a>':"";
  const focus=main.contains(document.activeElement)?document.activeElement.id:"";
  const filtersOpen=Boolean(main.querySelector(".filter-disclosure[open]"));
  const tree=graphMode && result.items.length>0;
  main.innerHTML='<div class="page-head"><div class="scope-heading">'+back+'<h1>'+h(title)+'</h1></div><div class="actions">'+
    (trash||missingGroup?"":(group?btn("编辑资产组","edit-group","quiet"):"")+(info.can_manage?'<a class="secondary" href="/library-ui/scene.html'+(group?'?folder='+enc(group.id):'')+'">新建场景</a>':"")+btn("＋ 新建素材","new","primary"))+'</div></div>'+
    '<div class="catalog-controls"><details class="filter-disclosure"><summary>筛选'+(filtered?' · 已启用':'')+'</summary><section class="catalog-filters" aria-label="素材筛选"><div class="facet-fields">'+
    '<label class="facet facet-group"><span>资产组</span><select id="folder" class="filter">'+folderOptions(info,folder,"全部资产组",scopeTools)+
    (missingGroup?'<option selected disabled value="'+h(folder)+'">原资产组已不可用</option>':"")+'</select></label>'+
    '<label class="facet"><span>类型</span><select id="kind" class="filter" aria-label="素材类型"><option value="">全部类型</option>'+typeOptions+'</select></label>'+
    '<label class="facet"><span>文件扩展名</span><input class="filter" id="extension" maxlength="17" placeholder="如 PSD" value="'+h(p.get("extension")||"")+'"></label>'+
    '<label class="facet"><span>标签</span><select id="add-tag" class="filter" aria-label="按标签筛选"><option value="">'+(tags.length?"添加标签":"全部标签")+'</option>'+info.tags.filter(t=>!tags.includes(t.name)).map(t=>'<option>'+h(t.name)+'</option>').join("")+'</select></label></div>'+
    '<div class="facet-actions">'+btn("管理标签","tags","quiet")+(filtered?btn("清除筛选","clear","quiet")+(!trash?btn("保存筛选","save-filter","quiet"):""):"")+'</div>'+
    (tags.length?'<div class="selected-tags"><span>已选标签</span>'+tags.map(t=>'<button type="button" class="tagchip" data-unfilter="'+h(t)+'">'+h(t)+' ×</button>').join("")+'</div>':"")+'</section></details>'+
    '<div class="toolbar result-bar"><div class="result-summary"><strong id="result-count" role="status">'+result.total+' 件素材</strong>'+
    (hasChildren?(scopeTools?'<label class="include-subgroups"><input id="include-children" type="checkbox" '+(direct?"":"checked")+'>包含子组</label>':'<span>含子组</span>'):"")+'</div><div class="controls">'+
    (!trash && result.items.length>0?'<button class="secondary small pick-toggle" type="button" data-act="pick" aria-pressed="'+picking+'">'+(picking?"取消选择":"选择素材")+'</button>':"")+
    '<select id="sort" class="filter" aria-label="排序"><option value="new">最近更新</option><option value="name">按名称</option><option value="old">最早更新</option></select>'+
    '<div class="view-switch"><button type="button" class="tree-view-switch" data-act="tree" aria-label="树状全览" title="树状全览" aria-pressed="'+(modality==="tree")+'"><i class="tree-glyph" aria-hidden="true"></i><span>树状全览</span></button><button type="button" data-act="grid" aria-label="网格视图" aria-pressed="'+(modality==="grid")+'"><i class="grid-glyph"></i></button><button type="button" data-act="list" aria-label="列表视图" aria-pressed="'+(modality==="list")+'"><i class="list-glyph"></i></button></div></div></div></div>'+
    (tree||picking?'<div class="selection-bar"'+(picking?"":" hidden")+'><button type="button" class="secondary small" id="download-picked" data-act="download-picked" title="打包下载所选素材的当前版本文件" disabled>下载 ZIP</button><label><input type="checkbox" id="pick-all">'+(tree?"选中全部结果":"选中本页")+'</label><span id="pick-count" role="status"></span>'+(info.can_manage!==false && info.features?.includes("batch_move")?'<button type="button" class="primary small" id="move-picked" data-act="move" disabled>移动到资产组</button>':"")+'</div>':"")+
    (tree?overviewMarkup(result.items.length,result.total):
    result.items.length?(modality!=="list"?'<div class="gallery">'+result.items.map(card).join("")+'</div>':'<div class="list-head"><b>素材名称</b><span>资产组</span><span>类型</span><span>版本</span><span></span></div>'+result.items.map(listRow).join("")):
      '<div class="empty">'+icon+'<h2>'+emptyTitle+'</h2>'+
      (emptySearch?btn("重置筛选条件","clear"):direct?btn("查看子组素材","show-children"):trash?"":btn("新建资产","new","primary"))+'</div>')+
    (result.total>result.limit?'<div class="pagination">'+(result.offset?btn("上一页","prev"):"")+'第 '+(1+Math.floor(result.offset/result.limit))+' 页 / '+Math.ceil(result.total/result.limit)+' 页'+(result.offset+result.limit<result.total?btn("下一页","next"):"")+'</div>':"")+
    (emptyGroup?'<div class="ranges">'+btn("删除空组","delete-group","quiet danger")+'</div>':"");
  $("#sort").value=p.get("sort")||"new";
  if(picking)showPickCount();
  if(filtersOpen)main.querySelector(".filter-disclosure").open=true;
  if(focus)document.getElementById(focus)?.focus({preventScroll:true});
  if(tree){
    const rootLabel=group||unassigned||trash?title:"素材库";
    overview=mountOverview($(".asset-graph-shell"),info,result.items,folder,rootLabel,!narrowed&&!trash&&!direct&&result.total<=result.limit,{
      active:()=>picking,
      has:id=>picked.has(id),
      change(ids,checked){
        for(const item of ids) {
          if(checked)picked.set(item.id,item);
          else picked.delete(item.id);
        }
        showPickCount();
      }
    });
  }
}
function pathBox(f) {
  if(!f || !info.local) return "";
  return '<div class="file-ops"><button type="button" class="secondary small" data-act="export">在文件夹中显示原名副本</button><code id="work-copy"></code></div>'+
    '<div class="pathline"><span>库内文件路径</span><code>'+h(f.path)+'</code>'+btn("复制库内路径","copy","quiet")+'</div>'+
    (f.source?'<div class="pathline"><span>导入时的源文件</span><code>'+h(f.source)+'</code>'+btn("复制来源路径","source","quiet")+'</div>':"");
}
function viewer(a,v,f) {
  if(info.can_download===false)return v && v.id===a.version && a.preview?'<img alt="素材封面" src="/api/v1/versions/'+enc(v.id)+'/cover">':'<p class="unsupported">此密钥可查看素材信息。完整预览需要读取原文件。</p>';
  if(!f) return '<p class="unsupported">上传首个版本后即可查看文件。</p>';
  if(a.kind==="scene" && f.ordinal===0){
    const link="/library-ui/scene.html?asset="+enc(a.id)+"&version="+enc(v.id);
    return '<a class="scene-cover" href="'+link+'">'+(v.files.some(x=>x.name==="cover.png")?'<img alt="场景预览" src="/api/v1/versions/'+enc(v.id)+'/cover">':"")+'<b>打开三维场景 ↗</b></a>';
  }
  const src=url(v.id,f.ordinal,true),name=h(f.name),ext=f.name.split(".").pop().toLowerCase();
  if(f.preview_mode==="model" || ext==="glb") return '<model-viewer aria-label="'+name+'" src="'+src+'" camera-controls touch-action="pan-y" interaction-prompt="none" shadow-intensity="0.75" exposure="1.1"></model-viewer>';
  if((f.preview_mode || f.type)==="image"||ext==="svg") return '<img alt="'+name+'" src="'+src+'">';
  if((f.preview_mode || f.type)==="video") return '<video controls preload="metadata" playsinline src="'+src+'"></video>';
  if((f.preview_mode || f.type)==="audio") return '<audio controls preload="metadata" src="'+src+'"></audio>';
  if(f.type==="html" || (ext==="zip" && a.kind==="site")) return '<iframe title="'+name+'" sandbox="allow-scripts" src="/api/v1/versions/'+enc(v.id)+'/open/'+f.ordinal+'"></iframe>';
  if((f.preview_mode || f.type)==="text") return '<pre id="text-preview" aria-label="文本预览">正在读取文本…</pre>';
  return '<p class="unsupported">此格式需用本机软件打开。<a class="download" href="'+url(v.id,f.ordinal)+'">下载 '+name+'</a></p>';
}
function fileRow(version,file,active){
  const ext=/\.([a-z0-9]{1,10})$/i.exec(file.name)?.[1].toUpperCase()||"文件";
  return '<div class="version-file"><button type="button" class="file-row" data-file="'+file.ordinal+'" aria-pressed="'+active+'">'+
    '<span class="file-format" aria-hidden="true">'+h(ext)+'</span><span class="file-name">'+h(file.name)+'</span><span class="file-size">'+fmt(file.size)+'</span></button>'+
    '<a class="file-download" href="'+url(version.id,file.ordinal)+'" download aria-label="下载原文件 '+h(file.name)+'">下载</a></div>';
}
async function detail(r,token) {
  const a=await api("/assets/"+enc(r.id));
  if(token!==generation)return;
  endSelection();
  current=a;sidebar(new URLSearchParams(a.deleted?{trash:"1"}:{folder:a.folder||(info.features?.includes("folder_scopes")?"unassigned":"")}),new URLSearchParams(lastList.split("?")[1]||""));
  const v=a.versions.find(x=>x.id===r.params.get("v"))||a.versions[0], f=v?.files.find(x=>x.ordinal===Number(r.params.get("f")??v.entry_ordinal??0))||v?.files[0];
  version=v;selected=f;document.title=a.name+" · 览库";
  const disabled=!!a.deleted;
  const slug=v?"V"+v.num:"尚无版本";
  main.innerHTML='<div class="detail-top"><a class="back" href="'+h(lastList)+'">← 返回素材列表</a><div class="actions">'+
    (disabled?btn("从回收站恢复","untrash","primary"):btn("编辑","edit")+(a.kind==="scene" && v ? (info.can_manage?'<a class="primary" href="/library-ui/scene.html?asset='+enc(a.id)+'&version='+enc(v.id)+'">编排场景</a>':""):btn("上传新版本","version","primary"))+btn("删除","delete","secondary danger"))+
    '</div></div><div class="detail-title"><h1>'+h(a.name)+'</h1></div>'+
    '<div class="detail-facts"><span class="group-tag">'+icon+h(folderPath(info,a.folder)||"未分组")+'</span>'+
    '<span>'+h([info.types[a.kind],...a.tags].join(" · "))+'</span></div>'+
    (a.description?'<p class="detail-blurb">'+h(a.description)+'</p>':"")+
    '<div class="detail-grid"><section class="preview-panel"><div class="stage">'+viewer(a,v,f)+'</div>'+
    '<div class="preview-bottom"><span>'+h(f?.name||"暂无文件")+'　'+slug+'</span>'+
    '</div></section><section class="asset-files"><div class="files-head"><h2>版本记录</h2><small>'+a.versions.length+' 版</small></div>'+
    '<div class="versions">'+a.versions.map(x=>'<button class="version" type="button" data-ver="'+h(x.id)+'" aria-pressed="'+(x===v)+'"><b>V'+x.num+'</b><span>'+h(x.note||(x.num===1?"首个版本":"版本更新"))+'</span><small>'+(x.num===a.number?"当前 · ":"")+date(x.created)+'</small></button>').join("")+'</div>'+
    (v && v.num!==a.number && !disabled?'<div class="file-ops">'+btn("将此版恢复为新版本","restore-version","secondary small")+'</div>':"")+
    '<div class="files-head"><h2>'+slug+' 的文件</h2><small>'+(v?.files.length||0)+' 个</small></div>'+
    (v?.files||[]).map(x=>fileRow(v,x,x===f)).join("")+
    (f && info.local?'<div class="detail-note">'+pathBox(f)+'</div>':"")+'</section></div>';
  if(v && info.features?.includes("dependency_tree")){
    const panel=document.createElement("details");
    panel.className="asset-usage";panel.innerHTML='<summary>哪些作品用了 '+slug+'</summary><div></div>';
    main.append(panel);
    let loading=false;
    panel.ontoggle=async()=>{
      if(!panel.open||loading)return;
      loading=true;
      const list=panel.querySelector("div");list.textContent="正在查询作品引用…";
      try{
        const response=await fetch("/api/v2/impact?version_id="+enc(v.id));
        if(!response.ok)throw Error("读取失败，请收起后重试。");
        const result=await response.json(),uses=new Map();
        for(const x of result.items)uses.set(x.snapshot_id+"-"+x.shot_id,x);
        list.innerHTML=Array.from(uses.values(),x=>'<p><a href="/works/#'+enc(x.work_id)+'/'+enc(x.snapshot_id)+'">'+h(x.work_name||"作品")+' · V'+String(x.seq||"").padStart(3,"0")+' · '+h(x.shot)+'</a></p>').join("")||
          "<p>尚无已冻结的作品引用此版。</p>";
        if(result.receipts.length)list.insertAdjacentHTML("beforeend","<p>另有 "+result.receipts.length+" 项宿主使用记录。</p>");
        panel.ontoggle=null;
      }catch(e){list.textContent=e.message;}finally{loading=false;}
    };
  }
  if(info.can_download!==false)await hydrateViewer(main,v,f);
}
async function hydrateViewer(container,v,f) {
  const model=container.querySelector("model-viewer");
  if(model){
    model.addEventListener("error",()=>{
      if(model.isConnected)model.replaceWith(Object.assign(document.createElement("p"),{
        className:"unsupported",textContent:"当前浏览器无法显示此模型，可下载原文件。"
      }));
    });
    model.addEventListener("load",()=>{
      const clips=model.availableAnimations || [];
      if(!clips.length || !model.isConnected)return;
      const controls=document.createElement("div");
      controls.className="clip-controls";
      const clip=document.createElement("select");
      clip.setAttribute("aria-label","动画片段");
      for(const name of clips)clip.add(new Option(name,name));
      const toggle=document.createElement("button");
      toggle.type="button";
      function play(){model.animationName=clip.value; model.play(); toggle.textContent="暂停动画";}
      toggle.textContent="播放动画";
      toggle.onclick=()=>{if(model.paused)play();else{model.pause();toggle.textContent="播放动画";}};
      clip.onchange=play;
      controls.append(clip,toggle);
      model.closest(".stage").after(controls);
    },{once:true});
    await import("/library-ui/vendor/model-viewer.4.4.0.min.js");
  }
  const textArea=container.querySelector("#text-preview");
  if(textArea && f){
    const res=await fetch(url(v.id,f.ordinal),{headers:{Range:"bytes=0-98303"}});
    if(!res.ok)throw new Error("读取文本失败");
    const text=await res.text();
    if(textArea.isConnected)textArea.textContent=text+(f.size>98304?"\n…（预览前 96 KiB）":"");
  }
}
async function render(refresh=false) {
  overview?.dispose();
  overview=undefined;
  const token=++generation;
  try{
    const invite=location.hash.match(/^#\/invite\/([^/]+)$/);
    if(invite){
      history.replaceState(null,"",location.pathname);
      info=null;
      const response=await fetch("/api/session/exchange",{method:"POST",headers:{"Content-Type":"application/json","X-Library-Request":"1"},body:JSON.stringify({token:invite[1]})});
      if(!response.ok){
        const error=await response.json();
        main.innerHTML='<h1>邀请未生效</h1><p role="alert">'+h(error.error||"请联系组长重新获取邀请链接。")+'</p>';
        return;
      }
    }
    if(refresh||!info){
      const data=await api("/info");
      if(token!==generation)return;
      // A previously opened project preview uses the old server until its window closes.
      if(location.port==="8842" && ["localhost","127.0.0.1"].includes(location.hostname) && !Array.isArray(data.saved)){
        const currentUrl=new URL(location.href);currentUrl.port="8786";
        location.replace(currentUrl);
        return;
      }
      info=data;
      $("#guest-help").hidden=!!data.can_manage;
      $("#key-management").hidden=!data.can_manage;
      if (data.can_manage && location.hostname === "127.0.0.1" && !document.getElementById("release-notice")) {
        const notice = document.createElement("a");
        notice.id = "release-notice";
        notice.href = "/library-ui/updates.html";
        notice.hidden = true;
        $("#key-management").before(notice);
        const checkNotice = async () => {
          if (document.hidden) return;
          try {
            const response = await fetch("/api/updates", {cache:"no-store"});
            if (!response.ok) return;
            const update = await response.json();
            notice.hidden = update.state !== "available";
            notice.textContent = "可更新 · " + update.latest;
          } catch { notice.hidden = true; }
        };
        checkNotice();
        setInterval(checkNotice, 30000);
      }
      $("#team-workspace").hidden=true;
      document.body.classList.toggle("key-create-group",!!data.access_key && !!data.can_group);
      document.body.classList.toggle("key-no-download",data.can_download===false);
      document.body.classList.toggle("lan-guest",!!data.guest||!!data.access_key);
      document.body.classList.toggle("member-readonly",data.can_manage===false);
      const indicator=$(".local-indicator");
      if(data.local){
        indicator.disabled=false;
        indicator.dataset.act="location";
        indicator.setAttribute("aria-haspopup","dialog");
        indicator.textContent="本机资料库";
      }else{
        indicator.textContent="团队资料库 · "+data.member_name;
        indicator.removeAttribute("data-act");
        indicator.removeAttribute("aria-haspopup");
        indicator.disabled=false;
        indicator.dataset.act=data.can_manage?"manage-keys":"enter-key";
        indicator.textContent=data.can_manage?"访问密钥":data.access_key?"密钥 · "+data.member_name:"输入访问密钥";
        if(/^#\/(desk|members|projects|job|assets|asset|uses)(\/|$)/.test(location.hash)){
          location.replace("/team/"+location.hash);
          return;
        }
      }
    }
    const r=route();
    if(r.id){
      lastList=history.state?.assetList||lastList;
      if(!history.state?.assetList)history.replaceState({assetList:lastList},"");
      await detail(r,token);
    }else await list(r.params,token);
  }catch(err){
    if(token!==generation)return;
    if(err.status===401){
      info=null;
      $("#nav").replaceChildren();
      $("#team-workspace").hidden=true;
      document.body.classList.add("member-readonly");
      const indicator=$(".local-indicator");
      indicator.textContent="团队资料库 · 仅限邀请";
      indicator.removeAttribute("data-act");
      indicator.removeAttribute("aria-haspopup");
      indicator.disabled=true;
      $("#key-management").hidden=true;
      main.innerHTML='<h1>访问资料库</h1><p>输入负责人发给你的 8 位访问密钥。</p><a class="primary" href="/library-ui/access.html">输入访问密钥</a>';
      return;
    }
    main.innerHTML='<p class="body-error" role="alert">'+h(err.message)+'</p>'+btn("重新读取","reload");
  }
}
async function afterAsset(a) {
  info=await api("/info");
  await openAsset(assetLink(a.id));
}
async function afterFolder(f) {info=await api("/info");filters({folder:f.id,trash:null});}
document.addEventListener("click",async e=>{
  const link=e.target.closest("a");
  if(link?.closest("#library-sidebar") && narrowScreen.matches)setNavigation(false,true);
  if(link && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && e.button===0){
    if(link.hasAttribute("data-scope")){
      e.preventDefault();filters({folder:link.dataset.scope,trash:null});return;
    }
    if(link.getAttribute("href")?.startsWith("#/a/") && link.matches(".asset-card,.list-row,.graph-asset-open,.graph-node-file,.graph-file-open")){
      e.preventDefault();await openAsset(link.hash);return;
    }
  }
  const b=e.target.closest("button");
  if(!b)return;
  const r=route(),act=b.dataset.act;
  try{
    if(b.dataset.branch){toggleBranch(b);return;}
    if(b.dataset.unfilter){filters({tag:r.params.getAll("tag").filter(x=>x!==b.dataset.unfilter)});return;}
    if(b.dataset.unpin){await api("/filters/"+b.dataset.unpin,"DELETE");await render(true);return;}
    if(b.dataset.ver){await openAsset(assetLink(current.id,b.dataset.ver));return;}
    if(b.dataset.file!==undefined){await openAsset(assetLink(current.id,version.id,b.dataset.file));return;}
    if(act==="close")$("#editor").close();
    if(act==="reload"){await render(true);return;}
    if(!info)return;
    switch(act){
      case "manage-keys":case "enter-key":location.assign("/library-ui/access.html");break;
      case "new":assetForm(info,r.params.get("folder"),null,afterAsset);break;
      case "edit":assetForm(info,null,current,afterAsset);break;
      case "version":versionForm(info,current,afterAsset);break;
      case "group":groupForm(info,r.params.get("folder")||current?.folder,afterFolder);break;
      case "edit-group":{
        const g=info.folders.find(f=>f.id===r.params.get("folder"));
        if(g)groupForm(info,g.parent,afterFolder,g);break;}
      case "location":locationForm(info);break;
      case "tags":manageTags(info,()=>render(true));break;
      case "save-filter":saveFilter(r.params,()=>render(true));break;
      case "pick":
        if(picking)endSelection();else picking=true;
        if(overview){
          b.textContent=picking?"取消选择":"选择素材";
          b.setAttribute("aria-pressed",String(picking));
          $(".selection-bar").hidden=!picking;
          overview.refreshSelection();
          showPickCount();
        }else await render();
        break;
      case "download-picked":{
        if(downloading || !picked.size)break;
        const items=selectionItems.filter(item=>picked.has(item.id));
        downloading=true;b.disabled=true;
        try {
          const {downloadSelection}=await import("./downloads.js");
          const empty=await downloadSelection(items,msg=>{b.textContent=msg;});
          notify(empty?"已打包，跳过 "+empty+" 件空素材。":"已开始下载 ZIP");
        } finally {
          downloading=false;b.textContent="下载 ZIP";showPickCount();
        }
        break;
      }
      case "move":
        if(picked.size)moveForm(info,[...picked.values()],async()=>{endSelection();await render(true);});
        break;
      case "show-children":filters({include_children:null});break;
      case "copy":await copy(selected.path);break;
      case "source":await copy(selected.source);break;
      case "export":{
        const v=version.id,f=selected.ordinal;
        const result=await api("/versions/"+v+"/files/"+f+"/export","POST",{reveal:true});
        if(version?.id===v && selected?.ordinal===f)$("#work-copy").textContent=result.path;
        notify("已生成可用原名打开的文件副本");break;}
      case "tree":case "grid":case "list":
        modality=act;
        try { sessionStorage.setItem(viewStorageKey,modality); } catch { /* Optional persistence. */ }
        await render();
        break;
      case "clear":filters({folder:null,kind:null,extension:null,tag:null,q:null});break;
      case "prev":case "next":{
        const step=Number(r.params.get("limit")||48);
        const offset=Math.max(0,Number(r.params.get("offset")||0)+(act==="next"?step:-step));
        filters({offset:offset?String(offset):null});break;}
      case "delete":{
        const a=current;
        decision("删除素材","将「"+a.name+"」移入回收站？历史作品仍可取回已引用的版本，素材也可恢复。","移入回收站",async()=>{
          await api("/assets/"+a.id,"DELETE",{rev:a.rev});info=await api("/info");location.hash=lastList;notify("素材已移入回收站");});break;}
      case "untrash":await afterAsset(await api("/assets/"+current.id+"/restore","POST",{rev:current.rev}));notify("素材已恢复");break;
      case "restore-version":{
        const a=current,v=version;
        decision("恢复旧版本","以 V"+v.num+" 的全部文件创建 V"+(a.number+1)+"。","恢复为新版本",async()=>{
          await afterAsset(await api("/assets/"+a.id+"/versions/"+v.id+"/restore","POST",{rev:a.rev}));});break;}
      case "delete-group":{
        const group=r.params.get("folder");
        const parent=info.folders.find(f=>f.id===group)?.parent;
        decision("删除空组","删除「"+folderPath(info,group)+"」？","删除空组",async()=>{await api("/folders/"+group,"DELETE");info=await api("/info");filters({folder:parent});notify("空组已删除");});break;}
    }
  }catch(err){notify(err.message);}
});
main.addEventListener("change",e=>{
  const {id,value}=e.target;
  if(e.target.matches(".pick-item")){pickItem(e.target);showPickCount();return;}
  if(id==="pick-all"){
    for(const item of selectionItems){
      if(e.target.checked)picked.set(item.id,item);
      else picked.delete(item.id);
    }
    for(const box of main.querySelectorAll(".pick-item"))box.checked=e.target.checked;
    overview?.refreshSelection();
    showPickCount();return;
  }
  if(id==="include-children")filters({include_children:e.target.checked?null:"0"});
  if(id==="extension")filters({extension:value.trim().toLowerCase().replace(/^\./,"")});
  if(id==="folder"||id==="kind"||id==="sort")filters({[id]:value});
  if(id==="add-tag" && value)filters({tag:[...route().params.getAll("tag"),value]});

});
input.addEventListener("input",()=>{clearTimeout(debounce);debounce=setTimeout(()=>{debounce=null;filters({q:input.value.trim()},true);},150);});
document.addEventListener("pointerdown",event=>{
  const sheet=main.querySelector(".filter-disclosure[open]");
  if(sheet&&!sheet.contains(event.target))sheet.open=false;
  if(narrowScreen.matches && !$("#library-sidebar").hidden && !event.target.closest("#nav-switch,#library-sidebar,dialog"))setNavigation(false,true);
});
document.addEventListener("keydown",e=>{
  const sheet=main.querySelector(".filter-disclosure[open]");
  if($("#editor").open)return;
  if(e.key==="Escape" && sheet){sheet.open=false;sheet.querySelector("summary").focus();return;}
  const typing=e.target.closest("input,select,textarea,[contenteditable]");
  if((e.key.toLowerCase()==="k"&&(e.ctrlKey||e.metaKey))||(!typing&&e.key==="/")){
    e.preventDefault();input.focus();input.select();
  }else if(!typing && e.key.toLowerCase()==="n" && !e.altKey && !e.ctrlKey && !e.metaKey && info && info.can_manage!==false){
    e.preventDefault();assetForm(info,route().params.get("folder"),null,afterAsset);
  }else if(e.key==="Escape" && !$("#library-sidebar").hidden && (narrowScreen.matches || $("#library-sidebar").contains(e.target))){
    setNavigation(false,true);navSwitch.focus();
  }else if(e.key==="Escape" && route().id){location.hash=lastList;}
});
window.addEventListener("hashchange",()=>render());
render();
