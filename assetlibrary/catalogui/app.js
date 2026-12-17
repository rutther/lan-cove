import {renderBin} from "./recycle-bin.js";
import {tagChip,tagStrip,tagPicker} from "./tags.js";
import {$,api,atDirectory,escape as h,enc,fmt,date,notify,folderPath,folderTrail,folderOptions,copy,versionLabel,newRequestKey,storageName} from "./common.js";
import {directoryBatch,destinationForm,assetForm,groupForm,versionForm,decision,locationForm,manageTags,saveFilter,moveForm,trashForm,trashedGroupsForm} from "./forms.js";
import {groupTree,groupColors,toggleBranch} from "./groups.js";
import {mountOverview,overviewMarkup} from "./overview.js";

let info, current=null, version=null, selected=null, generation=0, lastList="#/", debounce;
const viewStorageKey="asset-team.studio-view";
const views={assets:"grid",scenes:"grid"};
function viewKey(collection){return collection==="scenes"?viewStorageKey+".scenes":viewStorageKey;}
for(const collection of Object.keys(views)){
  try {
    const saved=sessionStorage.getItem(viewKey(collection));
    if(["tree","grid","list"].includes(saved))views[collection]=saved;
  } catch { /* Storage is optional. */ }
}
let overview;
let filesCollapsed=false, webHeight=720;
let fileListVersion, fileType="", fileOrder="original";
const fileNames=new Intl.Collator("zh-CN",{numeric:true,sensitivity:"base"});
try {
  filesCollapsed=sessionStorage.getItem("studio.files-collapsed")==="true";
  const savedHeight=Number(sessionStorage.getItem("studio.web-height"));
  if(savedHeight>=360 && savedHeight<=1440 && savedHeight%60===0)webHeight=savedHeight;
} catch { /* Storage is optional. */ }
let selectionItems = [];
let picking=false, downloading=false;
const picked=new Map();
const main=$("#workspace"), input=$("#search");
for(const type of ["dragover","drop"])window.addEventListener(type,async event=>{
  if(event.defaultPrevented || !info?.can_manage || !main.querySelector(".catalog-page-header") ||
      document.querySelector("dialog[open]") || !event.dataTransfer?.types.includes("Files"))return;
  event.preventDefault();
  if(type==="dragover"){event.dataTransfer.dropEffect="copy";return;}
  const files=event.dataTransfer.files;
  if(files.length!==1 || !/\.zip$/i.test(files[0].name)){notify("请拖入一个览库 ZIP。");return;}
  const file=files[0],opener=main.querySelector('[data-act="scene-import"]');
  try{
    const {openSceneImport}=await import("/library-ui/scene-import.js");
    openSceneImport(info,opener,()=>render(true),file);
  }catch(e){notify(e.message);}
});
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
  const origin=r.id?(history.state?.assetList||lastList):location.hash||"#/";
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
  const params=editedParams(p,edit);
  const link=localCollection()?(localCollection()==="scenes"?localScenes:localAssets)+(params.size?"?"+params:""):listHash(params);
  if(replace){history.replaceState(null,"",link);render();}
  else if(location.hash!==link) location.hash=link;else render();
}
const active = v=>v?' aria-current="page"':"";
const sceneList="#/?kind=scene";
const localAssets="#/local-assets",localScenes="#/local-scenes";
let directorySummaries=[];
const sharedView=()=>info?.features?.includes("shared_directories");
function directoryEndpoint(data){
  if(data.local_directories)return "/desktop/directories";
  return data.features?.includes("shared_directories")?"/shared-directories":null;
}
function localCollection(){
  const path=location.hash.split("?")[0];
  if(!sharedView()&&(!info?.local_directories||directorySummaries.length<2))return null;
  if(path==="#/"){
    const params=route().params;
    if([...params.keys()].every(k=>["kind","sort","q","type","tag","extension"].includes(k))){
      if(params.get("kind")==="scene")return "scenes";
      if(!params.has("kind"))return "assets";
    }
  }
  if(path===localScenes)return "scenes";
  return path===localAssets || !location.hash || location.hash==="#/" ? "assets" : null;
}
function sceneCollection(params){
  return params.get("kind")==="scene"&&params.get("trash")!=="1";
}
function scopeHref(params, folder) {
  return listHash(editedParams(sceneCollection(params)?new URLSearchParams():params,{folder,trash:null}));
}
let showEmpty=false, newFolder=null;
function visibleTree(catalog){
  const empty=new Set(catalog.empty_folders||[]);
  if(showEmpty||!empty.size)return catalog;
  // A newly created group remains reachable while the user files its first asset.
  if(newFolder && (catalog===info || catalog.current) && empty.has(newFolder)){
    for(const g of folderTrail(catalog,newFolder))empty.delete(g.id);
  }
  return {...catalog,folders:(catalog.folders||[]).filter(f=>!empty.has(f.id))};
}
function emptySwitch(sources){
  if(!info.can_group||!sources.some(d=>d.empty_folders?.length))return "";
  return '<button class="empty-switch" data-act="toggle-empty" aria-pressed="'+showEmpty+'">'+(showEmpty?"隐藏空组":"显示空组")+'</button>';
}
function updateBin(selected){
  const link=$("#recycle-bin");
  link.hidden=!info.can_manage;
  if(link.hidden)return;
  if(selected)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");
  const rows=directorySummaries.length>1?directorySummaries:[info];
  const count=rows.reduce((total,d)=>total+(d.trash||0),0);
  link.querySelector("small").textContent=count+(rows.some(d=>d.asset_count===null||d.trash==null)?"+":"");
}
const sceneOpen = new Map();
let previousSceneFolder;
function sceneNavigation(selected, inScenes) {
  if(!info.types.scene)return "";
  const direct=info.scene_counts||{}, groups=new Map(info.folders.map(g=>[g.id,g]));
  const totals=new Map(), children=new Map();
  for(const [folder,count] of Object.entries(direct)){
    const seen=new Set();
    for(let g=groups.get(folder);g && !seen.has(g.id);g=groups.get(g.parent)){
      seen.add(g.id);totals.set(g.id,(totals.get(g.id)||0)+count);
    }
  }
  for(const g of groups.values())if(totals.has(g.id)){
    if(!children.has(g.parent))children.set(g.parent,[]);
    children.get(g.parent).push(g);
  }
  const ancestry=new Set(inScenes?folderTrail(info,selected).slice(0,-1).map(g=>g.id):[]);
  if(inScenes && selected!==previousSceneFolder){
    for(const id of ancestry)sceneOpen.set(id,true);
    previousSceneFolder=selected;
  }
  const colors=groupColors(info);
  const groupLink=id=>sceneList+(id?'&folder='+enc(id):'&scope=directory');
  function branch(g,level){
    const kids=children.get(g.id)||[];
    const expanded=sceneOpen.get(g.id)??ancestry.has(g.id);
    const subtree="scene-children-"+g.id;
    const toggle=kids.length
      ? '<button type="button" class="tree-toggle" data-scene-branch="'+h(g.id)+'" aria-label="展开或收起 '+h(g.name)+'" aria-controls="'+h(subtree)+'" aria-expanded="'+expanded+'"><i aria-hidden="true"></i></button>'
      : '<span class="tree-end" aria-hidden="true"></span>';
    const link='<a class="tree-link scene-scope" href="'+h(groupLink(g.id))+'" title="'+h(folderPath(info,g.id))+'"'+active(inScenes&&selected===g.id)+'><span>'+h(g.name)+'</span><small>'+totals.get(g.id)+'</small></a>';
    const nested=kids.length?'<ul id="'+h(subtree)+'"'+(expanded?'':' hidden')+'>'+kids.map(k=>branch(k,level+1)).join('')+'</ul>':'';
    return '<li style="--level:'+level+';--group-color:'+colors.get(g.id)+'"><div class="tree-row'+(inScenes&&selected===g.id?' selected':'')+'">'+toggle+link+'</div>'+nested+'</li>';
  }
  const create=info.can_manage?'<a class="rail-create" href="'+sceneEditorHref(inScenes&&groups.has(selected)?selected:null)+'" aria-label="在场景组中新建场景">＋ 新建场景</a>':'';
  const emptyScope=!info.counts.scene && info.library_name
    ? '<div class="scene-library-note"><span>'+h('“'+info.library_name+'”中没有可见场景。')+'</span>'+
      (info.desktop_settings?btn("查看其他库","desktop-settings","quiet"):"")+'</div>' : "";
  return '<section class="nav-section scene-section" aria-labelledby="scene-section-title"><div class="nav-heading"><h2 id="scene-section-title">场景组</h2>'+create+'</div>'+
    scopeRow("scope-scenes","全部",info.counts.scene||0,groupLink(null),inScenes&&!selected)+
    scopeRow("scope-scenes-unassigned","未分组",direct.unassigned||0,groupLink("unassigned"),inScenes&&selected==="unassigned")+
    '<ul class="group-tree scene-tree" aria-label="场景目录">'+(children.get(null)||[]).map(g=>branch(g,0)).join('')+'</ul>'+emptyScope+'</section>';
}
function sceneEditorHref(folder) {
  return "/library-ui/scene.html"+(folder?"?folder="+enc(folder):"");
}
function scopeRow(id,label,count,href,selected,folder){
  return '<a class="nav-item" id="'+id+'"'+(folder===undefined?'':' data-scope="'+h(folder)+'"')+' href="'+h(href)+'"'+active(selected)+'><span>'+h(label)+'</span><small>'+count+'</small></a>';
}
function localNav(collection){
  const total=field=>{
    const verified=directorySummaries.filter(row=>row[field]!=null);
    if(!verified.length)return "—";
    return verified.reduce((sum,row)=>sum+row[field],0)+(verified.length<directorySummaries.length?"+":"");
  };
  return '<section class="nav-section"><div class="nav-heading"><h2>'+(sharedView()?"共享目录 · 只读":"全部存储库")+'</h2></div>'+
    scopeRow("scope-local-assets","全部资产",total("asset_count"),localAssets,collection==="assets")+
    scopeRow("scope-local-scenes","全部场景",total("scene_count"),localScenes,collection==="scenes")+'</section>';
}

let localIndexTime=0;
function directoryHref(collection, source, folder, query, sort=route().params.get("sort")) {
  const params=new URLSearchParams();
  for(const [k,v] of route().params)if(["tag","extension","type"].includes(k))params.append(k,v);
  if(source)params.set("source",source);
  if(folder)params.set("folder",folder);
  if(query)params.set("q",query);
  if(sort && sort!=="new")params.set("sort",sort);
  return (collection==="scenes"?localScenes:localAssets)+(params.size?"?"+params:"");
}

const closedSources=new Set(JSON.parse(sessionStorage.getItem("closed-sources")||"[]"));
// Resolve names once per response so confirmation dialogs use the same targets as the rail.
function namedDirectories(rows){
  rows=rows.map(d=>({...d,name:storageName(d.name,d.root)}));
  const names=rows.map(d=>{
    if(rows.filter(r=>r.name===d.name).length===1)return d.name;
    return d.root?.split(/[\\/]/).pop()||d.name;
  });
  return rows.map((d,i)=>({...d,name:names.indexOf(names[i])===names.lastIndexOf(names[i])
    ?names[i]:names[i]+" · "+(d.key||"").slice(0,6)}));
}
function directoryBranches(directories, collection, source, folder, query, kinds=["assets","scenes"]) {
  return kinds.map(kind=>{
    const scenes=kind==="scenes";
    const trees=directories.filter(d=>d.key && (!scenes || d.scene_count)).map(dir=>{
      const prefix=kind+"-"+dir.key+"-";
      const all=visibleTree(dir).folders||[];
      const used=new Set();
      if(scenes){
        for(const item of dir.items||[])if(item.kind==="scene" && !used.has(item.folder_id)){
          for(const group of folderTrail({folders:all},item.folder_id))used.add(group.id);
        }
      }
      const folders=all.filter(g=>!scenes||used.has(g.id)).map(g=>({...g,id:prefix+g.id,parent:g.parent?prefix+g.parent:null}));
      const selected=collection===kind && source===dir.key;
      const scope=directoryHref(kind,dir.key,null,query);
      const loose=scenes && dir.items?.filter(item=>item.kind==="scene" && !item.folder_id).length;
      return '<section class="local-source'+(scenes?' scene-tree':'')+'"><div class="source-title">'+
        (folders.length?'<button type="button" class="tree-toggle" data-source-toggle="'+h(prefix)+'" aria-controls="'+h(prefix)+'groups" aria-label="展开或收起 '+h(dir.name)+'" aria-expanded="'+!closedSources.has(prefix)+'"><i></i></button>':'')+
        '<a class="nav-item" href="'+h(scope)+'"'+active(selected&&!folder)+'><span translate="no">'+
        h(dir.name)+'</span><small>'+h((scenes?dir.scene_count:dir.asset_count)??"—")+(scenes?" 个场景":" 项资产")+'</small></a></div><div id="'+h(prefix)+'groups"'+(closedSources.has(prefix)?' hidden':'')+'>'+
        (loose?scopeRow("loose-"+h(dir.key),"未分组场景",loose,directoryHref(kind,dir.key,"unassigned",query),selected&&folder==="unassigned"):"")+
        groupTree({folders},selected&&folder?prefix+folder:null,id=>directoryHref(kind,dir.key,id.slice(prefix.length),query))+'</div></section>';
    }).join("");
    const create=sharedView()?"":scenes?btn("＋ 新建场景","local-create-scene","quiet rail-create"):btn("＋ 新建资产组","local-create-group","quiet rail-create");
    return '<section class="nav-section"><div class="nav-heading"><h2>'+(scenes?"场景组":"资产组")+'</h2>'+create+'</div>'+(scenes?'':emptySwitch(directories))+trees+'</section>';
  }).join("");
}

const sortControl='<select id="sort" class="filter" aria-label="排序"><option value="new">最近更新</option><option value="name">按名称</option><option value="old">最早更新</option><option value="size-desc">文件大小：从大到小</option><option value="size-asc">文件大小：从小到大</option></select>';

// A scene-only response can populate the rail, never the all-assets gallery.
let localIndexKind;
async function loadDirectoryIndex(kind,token){
  if(Date.now()-localIndexTime<3000 && (localIndexKind==="assets" || localIndexKind===kind))return;
  const {directories}=await api(directoryEndpoint(info)+"?items="+kind);
  if(token!==generation)return;
  directorySummaries=namedDirectories(directories);
  localIndexKind=kind;
  localIndexTime=Date.now();
}
function viewSwitcher(mode){
  const views=[["tree","树状全览","tree-glyph"],["grid","网格视图","grid-glyph"],["list","列表视图","list-glyph"]];
  return '<div class="view-switch">'+views.map(([value,name,icon])=>
    '<button type="button" class="'+(value==="tree"?"tree-view-switch":"")+'" data-act="'+value+'" title="'+name+
    '" aria-label="'+name+'" aria-pressed="'+(mode===value)+'"><i aria-hidden="true" class="'+icon+'"></i>'+
    (value==="tree"?"<span>树状全览</span>":"")+'</button>').join("")+'</div>';
}

function directoryControls(params,scenes,count,mode,names){
  const tags=params.getAll("tag"),type=params.get("type"),ext=params.get("extension");
  const filter='<details class="filter-disclosure"><summary>筛选'+(tags.length||type||ext?" · 已启用":"")+
    '</summary><section class="catalog-filters"><div class="facet-fields">'+
    (scenes?"":'<label class="facet">类型<select class="filter" id="kind"><option value="">全部类型</option>'+
    Object.entries(info.types).map(([k,v])=>'<option value="'+h(k)+'" '+(k===type?"selected":"")+'>'+h(v)+'</option>').join("")+'</select></label>')+
    '<label class="facet">文件扩展名<input id="extension" class="filter" placeholder="如 PSD" value="'+h(ext)+'"></label>'+
    tagPicker(names,tags)+'</div><div class="facet-actions">'+btn("清除筛选","clear","secondary small")+'</div></section></details>';
  const actions='<div class="selection-bar"'+(picking?'':' hidden')+'><label><input type="checkbox" id="pick-all">选中全部结果</label>'+
    '<span role="status" id="pick-count"></span><button class="secondary small" id="download-picked" data-act="download-picked">下载 ZIP</button>'+
    (sharedView()?"":'<button class="secondary small" id="move-picked" data-act="move">移动到资产组</button>'+
    '<button class="secondary small" id="trash-picked" data-act="trash-picked">移入回收站</button>')+'</div>';
  return '<div class="catalog-controls">'+filter+'<div class="toolbar result-bar"><div class="result-summary"><strong id="result-count" role="status">'+count+
    '</strong></div><div class="controls"><button type="button" class="secondary small pick-toggle" data-act="pick" aria-pressed="'+picking+'">'+
    (picking?"取消选择":scenes?"选择场景":"选择资产")+'</button>'+sortControl+viewSwitcher(mode)+'</div></div></div>'+actions;
}

async function directoryList(collection,params,token){
  await loadDirectoryIndex(collection,token);
  if(token!==generation)return;
  const directories=directorySummaries;
  if(sharedView()){
    for(const [id,row] of picked){
      if(!directories.some(d=>d.key===row.source&&d.items?.some(i=>i.id===row.assetId)))picked.delete(id);
    }
  }
  const scenes=collection==="scenes", source=params.get("source"), folder=params.get("folder");
  const query=(params.get("q")||"").trim(), needle=query.toLocaleLowerCase();
  input.value=query;
  const sourceRecord=directories.find(d=>d.key===source);
  if(folder && folder!=="unassigned" && sourceRecord?.asset_count!=null &&
      !visibleTree(sourceRecord).folders?.some(g=>g.id===folder)){
    const parent=folderTrail(sourceRecord,folder).reverse().find(g=>!sourceRecord.empty_folders?.includes(g.id));
    history.replaceState(null,"",location.hash.split("?")[0]+"?"+editedParams(params,{folder:parent?.id}));
    return render();
  }
  const loose=scenes && folder==="unassigned";
  const title=loose?"未分组场景":sourceRecord?.folders?.find(g=>g.id===folder)?.name || (sourceRecord&&sourceRecord.name) || (scenes?"全部场景":"全部资产");
  if(!picking && history.state?.checked && history.state.instance===info.instance_id){
    for(const row of history.state.checked){
      const dir=directories.find(d=>d.key===row.source&&d.binding===row.binding);
      if(dir?.items?.some(a=>a.id===row.assetId&&a.rev===row.rev&&a.version===row.version))picked.set(row.id,row);
    }
    picking=!!picked.size;
    history.replaceState(null,"");
  }
  const scroll=Number(sessionStorage.getItem("rail-scroll"));
  updateBin(false);
  $("#nav").innerHTML=localNav(!source?collection:null)+directoryBranches(directories,collection,source,folder,query);
  $("#nav").scrollTop=scroll;
  $("#library-identity").hidden=!info.desktop_settings;
  const items=[], groups=[], byId=new Map(), names=new Set();
  const tags=params.getAll("tag"),ext=params.get("extension")?.toLowerCase(),type=params.get("type");
  current=null;version=null;selected=null;lastList=location.hash||localAssets;
  const sources=directories.filter(d=>!source||source===d.key);
  for(const dir of sources){
    if(dir.asset_count==null)continue;
    const catalog={folders:visibleTree(dir).folders||[]};
    groups.push({id:dir.key,name:dir.name,parent:null});
    for(const g of catalog.folders)groups.push({...g,id:dir.key+"/"+g.id,parent:g.parent?dir.key+"/"+g.parent:dir.key});
    for(const item of dir.items||[]){
      if(scenes && item.kind!=="scene")continue;
      const trail=folderTrail(catalog,item.folder_id);
      if(loose?item.folder_id:folder&&!trail.some(g=>g.id===folder))continue;
      for(const tag of item.tags||[])names.add(tag);
      if(!tags.every(t=>item.tags?.includes(t))||(!scenes&&type&&type!==item.kind))continue;
      if(ext&&![item.filename,...item.filenames||[]].some(n=>n?.toLowerCase().endsWith("."+ext)))continue;
      if(needle&&![dir.name,item.name,item.filename||"",...(item.filenames||[]),...(item.tags||[]),...trail.map(g=>g.name)].some(s=>s.toLocaleLowerCase().includes(needle)))continue;
      const id=dir.key+"/"+item.id;
      const entry={...item,id,assetId:item.id,source:dir.key,binding:dir.binding,sourceName:dir.name,groupTrail:sharedView()?trail:undefined,kind:item.kind||"other",
        folder:item.folder_id?dir.key+"/"+item.folder_id:dir.key,path:[dir.name,...trail.map(g=>g.name)].join(" / "),
        href:sharedView()?assetLink(item.id):"#/from/"+enc(dir.key)+"/"+enc(item.id)};
      items.push(entry);
      byId.set(id,entry);
    }
  }
  const sort=params.get("sort")||"new";
  const compareText=new Intl.Collator(document.documentElement.lang||"zh-CN",{numeric:true}).compare;
  items.sort((a,b)=>{
    if(sort==="size-desc" || sort==="size-asc"){
      const size=(a.bytes??0)-(b.bytes??0);
      if(size)return sort==="size-desc"?-size:size;
    }else if(sort!=="name"){
      const time=(a.modified||"").localeCompare(b.modified||"");
      if(time)return sort==="old"?time:-time;
    }
    return compareText(a.name,b.name)||compareText(a.path,b.path)||a.id.localeCompare(b.id);
  });
  const mode=views[collection], count=items.length+(scenes?" 个场景":" 项资产");
  selectionItems=items;
  const scoped=sourceRecord?'<a class="secondary small" href="'+(scenes?localScenes:localAssets)+'">'+(scenes?"全部场景":"全部资产")+'</a>':"";
  const actions=sharedView()?"":scenes?btn("导入场景","local-import")+btn("新建场景","local-create-scene","primary"):btn("＋ 新建资产","new","primary");
  const offline=source&&!sourceRecord?"目录暂时不可用":sources.filter(d=>d.asset_count==null).map(d=>h(d.name)).join("、");
  main.innerHTML='<header class="catalog-page-header"><div class="page-head"><h1>'+h(title)+'</h1><div class="actions">'+scoped+actions+'</div></div></header>'+
    directoryControls(params,scenes,count,mode,[...names].sort())+
    (!sharedView()&&undoRows.length?'<div class="selection-bar"><span>已移入回收站</span>'+btn("恢复","undo-batch","secondary small")+'</div>':"")+
    (offline?'<p role="status">目录离线或暂时无法读取 · '+offline+'</p>':'')+
    (items.length===0&&offline?"":items.length===0?'<div class="empty"><h2>没有匹配的结果</h2></div>':mode==="tree"?overviewMarkup(items.length,items.length):
    '<div class="'+(mode==="grid"?"gallery local-gallery":"local-list")+'">'+items.map(item=>directoryItem(item,mode)).join("")+'</div>');
  $("#sort").value=sort;
  if(picking)showPickCount();
  if(mode==="tree"&&items.length){
    overview=mountOverview($(".asset-graph-shell"),{types:info.types,folders:groups,features:info.features,can_download:info.can_download},items,
      !loose&&folder&&source?source+"/"+folder:source,title,!needle&&!scenes,{
        active:()=>picking,has:id=>picked.has(id),
        change(rows,checked){
          for(const row of rows)if(checked)picked.set(row.id,byId.get(row.id));else picked.delete(row.id);
          showPickCount();
        },
        async loadWorks(){
          const rows=[];
          for(const dir of sources.filter(d=>d.has_dependencies)){
            let cursor=["",""];
            do{
              if(token!==generation)return [];
              const page=await api("/desktop/directories/"+enc(dir.key)+"/open","POST",{dependencies:cursor,binding:dir.binding});
              for(const row of page.dependencies.items){
                rows.push({...row,asset:dir.key+"/"+row.asset,source:dir.key,origin:new URL(page.url).origin});
              }
              cursor=page.dependencies.next;
            }while(cursor);
          }
          return rows;
        },
        async loadAsset(id){
          const item=byId.get(id);
          if(sharedView())return api("/assets/"+enc(item.assetId));
          const result=await api("/desktop/directories/"+enc(item.source)+"/open","POST",{asset:item.assetId,binding:item.binding});
          return {...result.asset,baseUrl:new URL(result.url).origin};
        }
      });
  }
}

function directoryItem(item,mode){
  const kind=info.types[item.kind]||item.kind;
  const cover=sharedView()?(item.preview?"/api/v1/versions/"+enc(item.version)+"/cover":url(item.version,0,true))
    :"/api/v1/desktop/directories/"+enc(item.source)+"/covers/"+enc(item.version);
  const thumb=item.version&&(item.preview||item.kind==="image")
    ? '<img loading="lazy" alt="" src="'+cover+'">'
    : '<div class="art-txt">'+h((item.filename||"").split(".").pop()?.toUpperCase()||kind)+'</div>';
  const version=item.number?"V"+item.number:"";
  const text='<span translate="no">'+h(item.name)+'</span>';
  const path='<span translate="no" title="'+h(item.path)+'">'+h(item.path)+'</span>';
  const body=mode==="grid"?'<div class="card-art">'+thumb+'<span class="format">'+h(kind)+'</span></div>'+
    '<div class="card-info"><div class="card-name"><h2>'+text+'</h2><b class="card-version">'+version+'</b></div><p class="card-meta">'+path+'<span class="asset-bytes">'+fmt(item.bytes)+'</span></p>'+tagStrip(item.tags,3)+'</div>'
    :'<div class="list-name"><div class="mini-art">'+thumb+'</div><div class="list-copy"><strong>'+text+'</strong>'+tagStrip(item.tags,2)+'</div></div>'+path+'<span>'+h(kind)+'</span><span>'+version+'</span><span>'+fmt(item.bytes)+'</span>';
  if(picking)return resultItem(item,mode==="grid"?"asset-card":"list-row",body);
  return '<a class="'+(mode==="grid"?"asset-card":"list-row")+'" href="'+h(item.href)+'" data-item="'+h(item.assetId)+'">'+body+'</a>';
}

function createInDirectory(action){
  const params=route().params;
  const selected=params.get("source")||directorySummaries.find(d=>d.current)?.key;
  destinationForm(directorySummaries,selected,async key=>{
    const folder=key===params.get("source")?params.get("folder"):null;
    if(action==="asset" && directorySummaries.some(d=>d.current && d.key===key)){
      assetForm(info,folder,null,afterAsset);
      return;
    }
    const {url}=await api("/desktop/directories/"+enc(key)+"/open","POST",{binding:directorySummaries.find(d=>d.key===key)?.binding});
    if(action==="scene")location.assign(new URL(sceneEditorHref(folder),url));
    else{
      const address=new URL(url);
      address.searchParams.set("new",action);
      if(action==="asset")address.searchParams.set("returnOnCancel","1");
      const scope=new URLSearchParams({scope:"directory"});
      if(action==="import")scope.set("kind","scene");
      if(folder)scope.set("folder",folder);
      // Other directories use their own loopback port. Keep the browsing route
      // separate from the write target, including search, group and sort.
      address.hash=action==="asset" ? location.hash||localAssets : "/?"+scope;
      location.assign(address);
    }
  });
}

function newAsset(){
  if(localCollection())createInDirectory("asset");
  else assetForm(info,route().params.get("folder"),null,afterAsset);
}

function sidebar(p, query=p) {
  const group=p.get("folder"),trash=p.get("trash")==="1";
  updateBin(trash);
  const nav=$("#nav"),focus=nav.contains(document.activeElement)?document.activeElement.id:"";
  const href=id=>scopeHref(query,id);
  const scenes=sceneCollection(p);
  $("#library-identity").hidden=!info.desktop_settings;
  const multi=info.local_directories && directorySummaries.length>1;
  const source=directorySummaries.find(d=>d.current)?.key;
  const sceneRail=multi ? directoryBranches(directorySummaries,scenes?"scenes":"assets",source,group,"",["scenes"]) : sceneNavigation(group,scenes);
  nav.innerHTML=(multi?localNav(null):"")+'<section class="nav-section asset-section" aria-labelledby="asset-section-title"><div class="nav-heading"><h2 id="asset-section-title">资产组</h2>'+
    (info.can_group?'<button type="button" class="quiet rail-create" data-act="group"><span aria-hidden="true">＋</span> 新建资产组</button>':'')+'</div>'+
    scopeRow("scope-all","全部",Object.values(info.counts).reduce((a,b)=>a+b,0),href(null),!trash&&!group&&!scenes,"")+
    (info.features?.includes("folder_scopes")?scopeRow("scope-unassigned","未分组",info.unassigned||0,href("unassigned"),!trash&&!scenes&&group==="unassigned","unassigned"):"")+
    (info.folders.length>1?'<input type="search" id="group-find" aria-label="查找资产组" placeholder="按组名或路径查找"><div id="group-hits" hidden></div>':'')+
    emptySwitch([info])+groupTree(visibleTree(info),trash||scenes?null:group,href)+'</section>'+sceneRail+(info.saved?.length?'<div class="nav-heading">常用筛选</div>'+info.saved.map(s=>'<div class="saved"><a class="nav-item" href="#/?'+h(s.query)+'">'+h(s.name)+'</a><button type="button" class="quiet" data-unpin="'+h(s.id)+'" aria-label="移除常用筛选 '+h(s.name)+'">×</button></div>').join(""):"");
  const finder=nav.querySelector("#group-find");
  if(finder){
    const hits=nav.querySelector("#group-hits"), tree=nav.querySelector(".group-tree");
    const paths=info.folders.map(f=>({id:f.id,path:folderPath(info,f.id)}));
    finder.oninput=()=>{
      const words=finder.value.trim().toLocaleLowerCase().split(/[\s/]+/).filter(Boolean);
      tree.hidden=words.length>0;
      hits.hidden=!tree.hidden;
      if(tree.hidden){
        const matches=paths.filter(f=>words.every(w=>f.path.toLocaleLowerCase().includes(w)));
        hits.innerHTML=matches.map(f=>'<a data-scope="'+h(f.id)+'" href="'+h(href(f.id))+'">'+h(f.path)+'</a>').join("")||'<p>没有匹配的资产组</p>';
      }
    };
    finder.onkeydown=e=>{
      if(e.key==="Escape"){finder.value="";finder.oninput();}
      if(e.key==="Enter"&&!hits.hidden)hits.querySelector("a")?.focus();
    };
  }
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
    '<div class="card-info"><div class="card-name"><h2>'+h(a.name)+'</h2><b class="card-version">'+(a.number?"V"+a.number:"空资产")+'</b></div>'+
    '<p class="card-meta"><span '+(group?'translate="no" ':'')+'title="'+h(group)+'">'+h(group||"未分组")+'</span><span class="asset-bytes" title="当前版本可见文件大小">'+fmt(a.bytes)+'</span></p>'+tagStrip(a.tags,3)+'</div>');

}
function listRow(a,index) {
  return resultItem(a,"list-row",'<div class="list-name"><div class="mini-art">'+art(a,index)+'</div><div class="list-copy"><strong>'+h(a.name)+'</strong>'+tagStrip(a.tags,2)+'</div></div><span'+(a.folder?' translate="no"':'')+'>'+
    h(folderPath(info,a.folder)||"未分组")+'</span><span>'+h(info.types[a.kind])+'</span><span>'+(a.number?"V"+a.number:"空资产")+'</span><span class="asset-bytes">'+fmt(a.bytes)+'</span><b>'+(picking?"":"查看")+'</b>');
}
function endSelection() {
  picking=false;
  picked.clear();
}
function pickItem(box) {
  if(box.checked){
    const item=selectionItems.find(item=>item.id===box.dataset.pick);
    if(item)picked.set(item.id,item);
  }
  else picked.delete(box.dataset.pick);
}
function showPickCount() {
  const total=selectionItems.length;
  const all=$("#pick-all");
  if(!all)return;
  const count=picked.size;
  $("#pick-count").textContent="已选 "+count+" 件"+(count>1000?" · 单次最多删除 1000 件":count>100?" · 单次最多移动 100 件":"");
  const move=$("#move-picked");
  if(move)move.disabled=count===0 || count>100;
  const remove=$("#trash-picked");
  if(remove)remove.disabled=!count || count>1000 || downloading;
  $("#download-picked").disabled=!info.can_download || count===0 || downloading;
  const visible=selectionItems.filter(i=>picked.has(i.id)).length;
  if(localCollection()&&count){
    const sources=new Set([...picked.values()].map(i=>i.source));
    $("#pick-count").textContent+=" · "+sources.size+" 个目录 · 隐藏 "+(count-visible)+" 件";
  }
  all.checked=total>0 && total===visible;
  all.indeterminate=visible>0 && visible<total;
}
const narrowScreen=matchMedia("(max-width:700px)");
$("#nav").addEventListener("scroll",()=>{
  if(!$("#library-sidebar").hidden)sessionStorage.setItem("rail-scroll",$("#nav").scrollTop);
});
const navSwitch=$("#nav-switch"), navReopen=$("#nav-reopen");
function setNavigation(open, remember=false) {
  if(!open)sessionStorage.setItem("rail-scroll",$("#nav").scrollTop);
  $("#library-sidebar").hidden=!open;
  if(open)$("#nav").scrollTop=Number(sessionStorage.getItem("rail-scroll"));
  $(".layout").classList.toggle("nav-expanded",open);
  navSwitch.setAttribute("aria-expanded",String(open));
  navReopen.hidden=open;
  navSwitch.title=open?"收起分组导航":"展开分组导航";
  if(remember)try{sessionStorage.setItem("studio.nav."+narrowScreen.matches,String(open));}catch{}
}
function restoreNavigation(){
  let saved=null;
  try{saved=sessionStorage.getItem("studio.nav."+narrowScreen.matches);}catch{}
  setNavigation(saved===null?!narrowScreen.matches:saved==="true");
}
navSwitch.onclick=()=>{setNavigation(false,true);navReopen.focus();};
navReopen.onclick=()=>{setNavigation(true,true);navSwitch.focus();};
narrowScreen.addEventListener("change",restoreNavigation);
restoreNavigation();
const header=$(".studio-header");
new ResizeObserver(()=>document.documentElement.style.setProperty("--header-height",header.offsetHeight+"px")).observe(header);
async function list(p,token) {
  if(lastList!==listHash(p))endSelection();
  lastList=listHash(p);current=null;version=null;selected=null;sidebar(p);
  input.value=p.get("q")||"";
  const requested=p.get("folder");
  if(requested && requested!=="unassigned" && p.get("trash")!=="1" &&
     info.empty_folders?.includes(requested) && !visibleTree(info).folders.some(f=>f.id===requested)){
    const parent=folderTrail(info,requested).reverse().find(g=>!info.empty_folders.includes(g.id));
    history.replaceState(null,"",listHash(editedParams(p,{folder:parent?.id})));
    return render();
  }
  const scenes=sceneCollection(p), modality=views[scenes?"scenes":"assets"];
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
  const allowTrash=info.can_manage && info.features?.includes("batch_trash");
  const archives=trash && allowTrash ? (await api("/trash/folders")).items : [];
  if(token!==generation)return;
  const filtered=!!folder||(scenes?["q","tag","extension"].some(x=>p.has(x)):narrowed);
  const scopeTools=info.features?.includes("folder_scopes");
  const unassigned=scopeTools && folder==="unassigned";
  const group=info.folders.find(x=>x.id===folder);
  const missingGroup=!!folder&&!group&&!unassigned;
  const scoped=info.local_directories && directorySummaries.length>1 && !folder && !trash && !scenes;
  const title=trash?"回收站":unassigned?(scenes?"未分组场景":"未分组"):missingGroup?"找不到这个资产组":group?.name||(scenes?"三维场景":scoped?info.library_name:"全部资产");
  document.querySelector("title").toggleAttribute("data-user-title",!!group||!!scoped);document.title=title+" · 览库";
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
  const emptySearch=(scenes?filtered:narrowed)||missingGroup||(trash&&!!folder);
  let emptyTitle="存储库里还没有资产";
  if(missingGroup)emptyTitle="请选择其他资产组";
  else if(scenes)emptyTitle=emptySearch?"没有匹配的场景":info.guest?"此共享范围内没有场景":"还没有三维场景";
  else if(emptySearch)emptyTitle="没有匹配的资产";
  else if(trash)emptyTitle=archives.length?"回收站中有已删除的资产组":"回收站是空的";
  else if(unassigned)emptyTitle="暂无未分组资产";
  else if(direct)emptyTitle=scenes?"本目录没有直接存放的场景":"本组没有直接归入的资产";
  else if(group)emptyTitle=scenes?"这个目录里没有场景":"这个资产组里没有资产";
  selectionItems=result.items;
  const focus=main.contains(document.activeElement)?document.activeElement.id:"";
  const filtersOpen=Boolean(main.querySelector(".filter-disclosure[open]"));
  const tree=graphMode && result.items.length>0;
  const parents=group?folderTrail(info,group.id).slice(0,-1):[];
  const crumbs=folder&&!trash?[{id:null,name:scenes?"全部场景":"全部资产"},...parents]:[];
  const trail=crumbs.length?'<nav class="group-ancestors" aria-label="上级目录">'+crumbs.map((f,index)=>{
    const parent=index===crumbs.length-1;
    const href=scenes?sceneList+(f.id?'&folder='+enc(f.id):'&scope=directory'):scopeHref(p,f.id);
    const scope=scenes?'':' data-scope="'+h(f.id||'')+'"';
    const back=parent?'<span class="back-to-parent">返回 </span>':'';
    return '<a'+scope+' href="'+h(href)+'">'+back+'<span'+(f.id?' translate="no"':'')+'>'+h(f.name)+'</span></a>';
  }).join('<span aria-hidden="true">›</span>')+'</nav>':"";
  const sceneActions=scenes&&info.can_manage?btn("导入场景","scene-import","secondary")+'<a class="primary" href="'+sceneEditorHref(group?.id)+'">新建场景</a>':"";
  main.innerHTML='<header class="catalog-page-header">'+trail+'<div class="page-head"><div class="scope-heading"><h1'+(group || scoped?' translate="no"':'')+'>'+h(title)+'</h1></div><div class="actions">'+
    (archives.length?btn("恢复资产组","restore-group","secondary"):"")+
    (group && !trash && !scenes && info.can_group?btn("新建子组","child-group","secondary small"):"")+
    (trash||missingGroup?"":(group && !scenes?btn("编辑资产组","edit-group","quiet"):"")+sceneActions+(scenes?"":btn("＋ 新建资产","new","primary")))+'</div></div></header>'+
    '<div class="catalog-controls"><details class="filter-disclosure"><summary>筛选'+(filtered?' · 已启用':'')+'</summary><section class="catalog-filters" aria-label="资产筛选"><div class="facet-fields">'+
    '<label class="facet facet-group"><span>资产组</span><select id="folder" class="filter">'+folderOptions(info,folder,"全部资产组",scopeTools)+
    (missingGroup?'<option selected disabled value="'+h(folder)+'">原资产组已不可用</option>':"")+'</select></label>'+
    '<label class="facet"><span>类型</span><select id="kind" class="filter" aria-label="资产类型"><option value="">全部类型</option>'+typeOptions+'</select></label>'+
    '<label class="facet"><span>文件扩展名</span><input class="filter" id="extension" maxlength="17" placeholder="如 PSD" value="'+h(p.get("extension")||"")+'"></label>'+
    tagPicker(info.tags.map(t=>t.name),tags)+'</div>'+
    '<div class="facet-actions">'+btn("管理标签","tags","quiet")+(filtered?btn("清除筛选","clear","quiet")+(!trash?btn("保存筛选","save-filter","quiet"):""):"")+'</div>'+
    (tags.length?'<div class="selected-tags"><span>已选标签</span>'+tags.map(t=>tagChip(t,"unfilter")).join("")+'</div>':"")+'</section></details>'+
    '<div class="toolbar result-bar"><div class="result-summary"><strong id="result-count" role="status">'+result.total+(scenes?' 个场景':' 项资产')+'</strong>'+
    (hasChildren?(scopeTools?'<label class="include-subgroups"><input id="include-children" type="checkbox" '+(direct?"":"checked")+'>'+(scenes?'显示下级目录的场景':'包含子组')+'</label>':'<span>含子组</span>'):"")+'</div><div class="controls">'+
    (!trash && result.items.length>0?'<button class="secondary small pick-toggle" type="button" data-act="pick" aria-pressed="'+picking+'">'+(picking?"取消选择":scenes?"选择场景":"选择资产")+'</button>':"")+
    sortControl+
    viewSwitcher(modality)+'</div></div></div>'+
    (tree||picking?'<div class="selection-bar"'+(picking?"":" hidden")+'><button type="button" class="secondary small" id="download-picked" data-act="download-picked" title="打包下载所选资产的当前版本文件" disabled>下载 ZIP</button><label><input type="checkbox" id="pick-all">'+(tree?"选中全部结果":"选中本页")+'</label><span id="pick-count" role="status"></span>'+
      (info.can_manage!==false && info.features?.includes("batch_move")?'<button type="button" class="primary small" id="move-picked" data-act="move" disabled>移动到资产组</button>':"")+
      (allowTrash&&!trash?'<button type="button" class="secondary small" id="trash-picked" data-act="trash-picked" disabled>'+trashIcon+'删除</button>':"")+'</div>':"")+
    (tree?overviewMarkup(result.items.length,result.total):
    result.items.length?(modality!=="list"?'<div class="gallery">'+result.items.map(card).join("")+'</div>':'<div class="list-head"><b>资产名称</b><span>资产组</span><span>类型</span><span>版本</span><span title="当前版本可见文件大小">文件大小</span><span></span></div>'+result.items.map(listRow).join("")):
      '<div class="empty">'+icon+'<h2>'+emptyTitle+'</h2>'+
      (scenes && !emptySearch && !folder && info.library_name
        ? '<p class="help">当前存储库：'+h(info.library_name)+'</p>'+(info.desktop_settings?btn("选择其他存储库","desktop-settings"):"") : "")+
      (emptySearch?btn("重置筛选条件","clear"):direct?btn("查看子组资产","show-children"):trash||scenes?"":btn("新建资产","new","primary"))+'</div>')+
    (result.total>result.limit?'<div class="pagination">'+(result.offset?btn("上一页","prev"):"")+'第 '+(1+Math.floor(result.offset/result.limit))+' 页 / '+Math.ceil(result.total/result.limit)+' 页'+(result.offset+result.limit<result.total?btn("下一页","next"):"")+'</div>':"")+
    (emptyGroup?'<div class="ranges">'+btn(allowTrash?"删除资产组":"删除空组","delete-group","quiet danger")+'</div>':"");
  $("#sort").value=p.get("sort")||"new";
  const restoreButton=main.querySelector('[data-act="restore-group"]');
  if(restoreButton)restoreButton.onclick=()=>trashedGroupsForm(archives,async key=>{
    const result=await api("/trash/folders/"+enc(key)+"/restore","POST",{},newRequestKey());
    await refreshTrash(listHash(new URLSearchParams({scope:"directory",folder:result.id})));
    notify("资产组已恢复");
  });
  if(picking)showPickCount();
  if(filtersOpen)main.querySelector(".filter-disclosure").open=true;
  if(focus)document.getElementById(focus)?.focus({preventScroll:true});
  if(tree){
    const rootLabel=group||unassigned||trash||scenes?title:"存储库";
    overview=mountOverview($(".asset-graph-shell"),visibleTree(info),result.items,folder,rootLabel,!narrowed&&!trash&&!direct&&result.total<=result.limit,{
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
  if(info.can_download===false)return v && v.id===a.version && a.preview?'<img alt="资产封面" src="/api/v1/versions/'+enc(v.id)+'/cover">':'<p class="unsupported">此密钥可查看资产信息。完整预览需要读取原文件。</p>';
  if(!f) return '<p class="unsupported">上传首个版本后即可查看文件。</p>';
  if(a.kind==="scene" && f.ordinal===0){
    const link="/library-ui/scene.html?asset="+enc(a.id)+"&version="+enc(v.id);
    return '<a class="scene-cover" href="'+link+'">'+(v.files.some(x=>x.name==="cover.png")?'<img alt="场景预览" src="/api/v1/versions/'+enc(v.id)+'/cover">':"")+'<b>打开三维场景 ↗</b></a>';
  }
  const src=url(v.id,f.ordinal,true),name=h(f.name),ext=f.name.split(".").pop().toLowerCase();
  if(f.preview_mode==="model" || ext==="glb") return '<model-viewer data-user-aria-label aria-label="'+name+'" src="'+src+'" camera-controls touch-action="pan-y" interaction-prompt="none" shadow-intensity="0.75" exposure="1.1"></model-viewer>';
  if((f.preview_mode || f.type)==="image"||ext==="svg") return '<img alt="'+name+'" src="'+src+'">';
  if((f.preview_mode || f.type)==="video") return '<video controls preload="metadata" playsinline src="'+src+'"></video>';
  if((f.preview_mode || f.type)==="audio") return '<audio controls preload="metadata" src="'+src+'"></audio>';
  if(f.type==="html" || (ext==="zip" && a.kind==="site")) return '<iframe title="'+name+'" sandbox="allow-scripts" src="/api/v1/versions/'+enc(v.id)+'/open/'+f.ordinal+'"></iframe>';
  if((f.preview_mode || f.type)==="text") return '<pre id="text-preview" aria-label="文本预览">正在读取文本…</pre>';
  return '<p class="unsupported">此格式需用本机软件打开。<a class="download" href="'+url(v.id,f.ordinal)+'">下载 '+name+'</a></p>';
}
function fileExtension(file){
  return /[^/.]\.([^./]+)$/.exec(file.name)?.[1].toUpperCase()||"无扩展名";
}
function fileRow(version,file,active){
  const ext=fileExtension(file);
  return '<div class="version-file"><button type="button" class="file-row" data-file="'+file.ordinal+'" aria-pressed="'+active+'">'+
    '<span class="file-format" aria-hidden="true">'+h(ext)+'</span><span class="file-name">'+h(file.name)+'</span><span class="file-size">'+fmt(file.size)+'</span></button>'+
    '<a class="file-download" href="'+url(version.id,file.ordinal)+'" download aria-label="下载原文件 '+h(file.name)+'">下载</a></div>';
}
function showVersionFiles(v,selectedFile){
  const entries=v?.files||[], list=main.querySelector("#version-file-list");
  if(fileListVersion!==v?.id){
    fileListVersion=v?.id;
    fileType="";
  }
  const type=main.querySelector("#file-type"), order=main.querySelector("#file-order");
  const counts=new Map();
  for(const file of entries){
    const ext=fileExtension(file);
    counts.set(ext,(counts.get(ext)||0)+1);
  }
  for(const ext of [...counts.keys()].sort(fileNames.compare))type.add(new Option(ext+" ("+counts.get(ext)+")",ext));
  if(!counts.has(fileType))fileType="";
  type.value=fileType;
  order.value=fileOrder;
  function render(){
    fileType=type.value;
    fileOrder=order.value;
    const rows=entries.filter(file=>!fileType||fileExtension(file)===fileType);
    const byName=(a,b)=>fileNames.compare(a.name,b.name);
    if(fileOrder==="name")rows.sort(byName);
    if(fileOrder==="type")rows.sort((a,b)=>fileNames.compare(fileExtension(a),fileExtension(b))||byName(a,b));
    if(fileOrder==="size")rows.sort((a,b)=>b.size-a.size||byName(a,b));
    main.querySelector("#file-count").textContent=(fileType?rows.length+" / "+entries.length:entries.length)+" 个";
    list.innerHTML=rows.map(file=>fileRow(v,file,file.ordinal===selectedFile?.ordinal)).join("");
  }
  type.onchange=order.onchange=render;
  render();
}
async function detail(r,token) {
  const a=await api("/assets/"+enc(r.id));
  if(token!==generation)return;
  const origin=new URLSearchParams(lastList.split("?")[1]||"");
  current=a;
  let context=info;
  if(sharedView()&&a.id.includes("~")){
    const source=a.id.split("~")[0];
    await loadDirectoryIndex("assets",token);
    if(token!==generation)return;
    context=directorySummaries.find(d=>d.key===source)||{folders:[]};
    $("#nav").innerHTML=localNav(null)+directoryBranches(directorySummaries,a.kind==="scene"?"scenes":"assets",source,a.folder,"");
    if(!history.state?.assetList)lastList=a.kind==="scene"?localScenes:localAssets;
  }else sidebar(!a.deleted&&a.kind==="scene"&&sceneCollection(origin)?origin:new URLSearchParams(a.deleted?{trash:"1"}:{folder:a.folder||(info.features?.includes("folder_scopes")?"unassigned":"")}),origin);
  const v=a.versions.find(x=>x.id===r.params.get("v"))||a.versions[0], f=v?.files.find(x=>x.ordinal===Number(r.params.get("f")??v.entry_ordinal??0))||v?.files[0];
  version=v;selected=f;document.querySelector("title").setAttribute("data-user-title","");document.title=a.name+" · 览库";
  const disabled=!!a.deleted;
  const slug=v?"V"+v.num:"尚无版本";
  main.innerHTML='<div class="detail-top"><a class="back" href="'+h(lastList)+'">← '+(lastList.startsWith(localScenes)||sceneCollection(origin)?"返回场景列表":"返回资产列表")+'</a><div class="actions">'+
    (a.kind==="scene" && v && info.can_download?btn("下载完整场景","scene-package","secondary"):"")+(disabled?btn("从回收站恢复","untrash","primary"):btn("编辑","edit")+(a.kind==="scene" && v ? (info.can_manage?'<a class="primary" href="/library-ui/scene.html?asset='+enc(a.id)+'&version='+enc(v.id)+'">编排场景</a>':""):btn("上传新版本","version","primary"))+btn("删除","delete","secondary danger"))+
    '</div></div><div class="detail-title"><h1>'+h(a.name)+'</h1></div>'+
    '<div class="detail-facts"><span class="group-tag"'+(a.folder?' translate="no"':'')+'>'+icon+h(folderPath(context,a.folder)||"未分组")+'</span>'+
    '<span>'+h(info.types[a.kind])+'</span></div>'+tagStrip(a.tags)+
    (a.description?'<p class="detail-blurb">'+h(a.description)+'</p>':"")+
    '<div class="detail-preview-tools"></div>'+
    '<div class="detail-grid"><section class="preview-panel"><div class="stage">'+viewer(a,v,f)+'</div>'+
    '<div class="preview-bottom"><span>'+h(f?.name||"暂无文件")+'　'+slug+'</span>'+
    '</div></section><section id="asset-files" class="asset-files"><div class="files-head history-head"><h2>版本记录</h2><small>'+a.versions.length+' 版</small><button type="button" class="secondary panel-toggle" id="files-toggle" aria-controls="asset-files"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M16 4v16m-8-12 4 4-4 4"/></svg></button></div>'+
    '<div class="versions">'+a.versions.map(x=>'<button class="version" type="button" data-ver="'+h(x.id)+'" aria-pressed="'+(x===v)+'"><b>V'+x.num+'</b><small>'+(x.num===a.number&&a.versions.length>1?'<span>最新版</span> · ':"")+'<time data-date-only datetime="'+h(x.created)+'">'+date(x.created)+'</time>'+'</small><span'+(x.note?' translate="no"':'')+'>'+h(x.note||(x.num===1?"首个版本":"版本更新"))+'</span></button>').join("")+'</div>'+
    (v && v.num!==a.number && !disabled?'<div class="file-ops">'+btn("将此版恢复为新版本","restore-version","secondary small")+'</div>':"")+
    '<div class="files-head"><h2>'+slug+' 的文件</h2><small id="file-count" aria-live="polite"></small></div>'+
    '<div class="file-controls"'+(v?.files.length>1?'':' hidden')+'><select id="file-type" aria-label="按文件类型筛选"><option value="">全部类型</option></select><select id="file-order" aria-label="文件排序"><option value="original">原始顺序</option><option value="type">按类型</option><option value="name">按名称</option><option value="size">从大到小</option></select></div><div id="version-file-list"></div>'+
    (f && info.local?'<div class="detail-note">'+pathBox(f)+'</div>':"")+'</section></div>';
  const files=main.querySelector("#asset-files"), toggle=main.querySelector("#files-toggle");
  const historyHead=toggle.parentElement, previewTools=main.querySelector(".detail-preview-tools");
  showVersionFiles(v,f);
  function showFiles(){
    (filesCollapsed?previewTools:historyHead).append(toggle);
    files.hidden=filesCollapsed;
    files.parentElement.classList.toggle("files-collapsed",filesCollapsed);
    toggle.setAttribute("aria-expanded",String(!filesCollapsed));
    toggle.title=filesCollapsed?"展开版本记录":"收起版本记录";
    toggle.setAttribute("aria-label",toggle.title);
  }
  toggle.onclick=()=>{
    filesCollapsed=!filesCollapsed;
    showFiles();
    toggle.focus({preventScroll:true});
    try { sessionStorage.setItem("studio.files-collapsed",String(filesCollapsed)); } catch {}
  };
  showFiles();
  const webStage=main.querySelector(".stage:has(>iframe)");
  if(webStage){
    previewTools.insertAdjacentHTML("afterbegin",'<label class="web-height">网页高度 <input type="range" min="360" max="1440" step="60" aria-label="网页预览高度"><output></output></label>');
    const range=main.querySelector(".web-height input"), output=range.nextElementSibling;
    function sizePreview(){
      webStage.style.height=webHeight+"px";
      output.value=webHeight+" px";
      range.setAttribute("aria-valuetext",webHeight+" 像素");
    }
    range.value=webHeight;
    sizePreview();
    range.oninput=()=>{webHeight=Number(range.value);sizePreview();};
    range.onchange=()=>{try { sessionStorage.setItem("studio.web-height",String(webHeight)); } catch {}};
  }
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
  closeGroupMenu();
  if(refresh)localIndexTime=0;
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
    const bin=route().params.get("trash")==="1"&&!route().id;
    if(refresh||!info||bin){
      const data=await api("/info");
      if(token!==generation)return;
      // A previously opened project preview uses the old server until its window closes.
      if(location.port==="8842" && ["localhost","127.0.0.1"].includes(location.hostname) && !Array.isArray(data.saved)){
        const currentUrl=new URL(location.href);currentUrl.port="8786";
        location.replace(currentUrl);
        return;
      }
      const endpoint=directoryEndpoint(data);
      const summaries=endpoint?(await api(endpoint)).directories:[];
      if(token!==generation)return;
      directorySummaries=namedDirectories(summaries);
      const activeDirectory=directorySummaries.find(d=>d.current);
      if(activeDirectory&&data.local_directories)data.library_name=activeDirectory.name;
      else if(data.local)data.library_name=storageName(data.library_name,data.root);
      localIndexTime=0;
      info=data;
      if(!newFolder && history.state?.instance===data.instance_id)newFolder=history.state.newFolder;
      if(!data.empty_folders?.includes(newFolder))newFolder=null;
      const version=$("#product-version");
      version.textContent=versionLabel(data);
      version.title=data.build_commit||version.textContent;
      version.hidden=!data.version;
      if(data.can_manage)version.href="/library-ui/access.html#updates";
      else version.removeAttribute("href");
      version.setAttribute("aria-label","当前版本 "+version.textContent+(data.can_manage?"，查看软件版本更新":""));
      const identity=$("#library-identity");
      identity.hidden=!data.desktop_settings;
      $("#open-library-picker").hidden=!data.desktop_settings;
      $("#guest-help").hidden=!!data.can_manage;
      $("#key-management").hidden=!data.can_manage;
      if (data.can_manage && location.hostname === "127.0.0.1" && !document.getElementById("release-notice")) {
        const notice = document.createElement("a");
        notice.id = "release-notice";
        notice.href = "/library-ui/access.html#updates";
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
        indicator.textContent="存储位置";
      }else{
        indicator.removeAttribute("aria-haspopup");
        indicator.disabled=false;
        indicator.dataset.act=data.can_manage?"manage-keys":"enter-key";
        indicator.textContent=data.can_manage?"访问密钥":data.access_key?"密钥 · "+data.member_name:
          data.member_name && !data.guest?"团队存储库 · "+data.member_name:"输入访问密钥";
        if(/^#\/(desk|members|projects|job|assets|asset|uses)(\/|$)/.test(location.hash)){
          location.replace("/team/"+location.hash);
          return;
        }
      }
    }
    updateBin(bin);
    if(bin && !info.can_manage){
      history.replaceState(null,"","#/");
      return render();
    }
    if(bin){
      current=null;version=null;selected=null;lastList=location.hash;
      endSelection();undoRows=[];
      document.title="回收站 · 览库";
      input.value=route().params.get("q")||"";
      if(directorySummaries.length>1){
        await loadDirectoryIndex("assets",token);
        if(token!==generation)return;
        $("#nav").innerHTML=localNav(null)+directoryBranches(directorySummaries,null,null,null,"");
        $("#library-identity").hidden=!info.desktop_settings;
        updateBin(true);
      }else sidebar(route().params);
      await renderBin(main,info,directorySummaries,input.value,()=>generation===token,refreshTrash);
      return;
    }
    const from=location.hash.match(/^#\/from\/([^/]+)\/([^/?]+)$/);
    if(from){
      const key=decodeURIComponent(from[1]);
      const {url}=await api("/desktop/directories/"+enc(key)+"/open","POST",{binding:directorySummaries.find(d=>d.key===key)?.binding});
      if(token===generation){
        const address=new URL(url);
        address.hash=assetLink(decodeURIComponent(from[2]))+"?back=results";
        location.replace(address);
      }
      return;
    }
    const r=route();
    if(localCollection()){
      await directoryList(localCollection(),r.params,token);
      return;
    }
    if(info.local_directories && directorySummaries.length>1){
      await loadDirectoryIndex("scenes",token);
      if(token!==generation)return;
    }
    if(r.id){
      lastList=history.state?.assetList||lastList;
      if(!history.state?.assetList&&!sharedView())history.replaceState({assetList:lastList},"");
      await detail(r,token);
    }else await list(r.params,token);
  }catch(err){
    if(token!==generation)return;
    if(err.status===401){
      endSelection();undoRows=[];
      info=null;
      $("#nav").replaceChildren();
      $("#library-identity").hidden=true;
      $("#product-version").hidden=true;
      $("#team-workspace").hidden=true;
      document.body.classList.add("member-readonly");
      const indicator=$(".local-indicator");
      indicator.textContent="团队存储库 · 仅限邀请";
      indicator.removeAttribute("data-act");
      indicator.removeAttribute("aria-haspopup");
      indicator.disabled=true;
      $("#key-management").hidden=true;
      $("#recycle-bin").hidden=true;
      main.innerHTML='<h1>访问存储库</h1><p>输入负责人发给你的 8 位访问密钥。</p><a class="primary" href="/library-ui/access.html">输入访问密钥</a>';
      return;
    }
    main.innerHTML='<p class="body-error" role="alert">'+h(err.message)+'</p>'+btn("重新读取","reload");
  }
}
async function afterAsset(a) {
  localIndexTime=0;
  info=await api("/info");
  newFolder=null;
  await openAsset(assetLink(a.id));
}
async function afterFolder(f) {
  newFolder=f.id;
  localIndexTime=0;
  info=await api("/info");
  clearTimeout(debounce);debounce=null;
  const dest=listHash(new URLSearchParams({folder:f.id}));
  const state={instance:info.instance_id,newFolder:f.id};
  if(dest===location.hash)history.replaceState(state,"",dest);
  else history.pushState(state,"",dest);
  await render();
}
const trashIcon='<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M9 6V3h6v3M5 6l1 14a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1l1-14M10 10v7m4-7v7"/></svg>';
async function refreshTrash(hash) {
  clearTimeout(debounce);debounce=null;
  endSelection();
  if(hash)history.replaceState(null,"",hash);
  await render(true);
}
let undoRows=[];
async function batch(action){
  if(!picked.size||sharedView())return;
  await directoryBatch(action,[...picked.values()],directorySummaries,async succeeded=>{
    for(const id of succeeded){
      if(action==="trash")undoRows.push(picked.get(id));
      picked.delete(id);
    }
    if(!picked.size)endSelection();
    await render(true);
  });
}
async function reviewTrash(folder=null) {
  if(!info.can_manage || !info.features?.includes("batch_trash"))return;
  const token=generation, group=folder && info.folders.find(f=>f.id===folder);
  if(folder && !group)return;
  const target=group?{folder}:{items:[...picked.values()].map(({id,rev})=>({id,rev}))};
  const plan=await api("/trash/preview","POST",target);
  if(token!==generation || document.querySelector("dialog[open]"))return;
  if(!group && (!picking || picked.size!==target.items.length || target.items.some(i=>picked.get(i.id)?.rev!==i.rev)))return;
  const key=newRequestKey();
  const activeFolder=route().params.get("folder");
  const leave=group && folderTrail(info,activeFolder).some(f=>f.id===folder);
  trashForm(plan,group && folderPath(info,folder),async()=>{
    await api("/trash","POST",{...target,token:plan.token},key);
    await refreshTrash(leave?listHash(editedParams(route().params,{folder:group.parent,offset:null})):null);
    notify(group?"资产组已移入回收站":"已将 "+plan.count+" 项资产移入回收站");
  });
}

// The menu always acts on the row that opened it, independent of the current filter.
let groupMenu;
function closeGroupMenu(returnFocus=false) {
  if(!groupMenu)return;
  const {element,trigger}=groupMenu;
  groupMenu=null;
  element.remove();
  trigger.setAttribute("aria-expanded","false");
  if(returnFocus)trigger.focus({preventScroll:true});
}
function openGroupMenu(trigger,event) {
  const group=info.folders.find(f=>f.id===trigger.dataset.groupMenu);
  if(!group || !info.can_manage)return;
  if(groupMenu?.trigger===trigger && !event){closeGroupMenu(true);return;}
  closeGroupMenu();
  const menu=document.createElement("div");
  menu.className="group-menu";
  menu.setAttribute("role","menu");
  menu.setAttribute("aria-label",group.name);
  menu.innerHTML='<button role="menuitem" type="button" data-option="new">新建子组</button>'+
    '<button role="menuitem" type="button" data-option="edit">编辑资产组</button>'+
    '<button role="menuitem" type="button" data-option="trash">'+trashIcon+'删除资产组</button>';
  document.body.append(menu);
  groupMenu={element:menu,trigger};
  trigger.setAttribute("aria-expanded","true");
  const rect=trigger.getBoundingClientRect();
  const x=rect.right+6, y=event?.clientY || rect.bottom;
  menu.style.left=Math.max(6,Math.min(x,innerWidth-menu.offsetWidth-8))+"px";
  menu.style.top=Math.max(6,Math.min(y,innerHeight-menu.offsetHeight-8))+"px";
  menu.querySelector("button").focus({preventScroll:true});
  menu.onkeydown=e=>{
    const buttons=[...menu.querySelectorAll("button")];
    if(e.key==="Tab"){closeGroupMenu(true);return;}
    if(!["ArrowUp","ArrowDown","Escape"].includes(e.key))return;
    e.preventDefault();e.stopPropagation();
    if(e.key==="Escape"){closeGroupMenu(true);return;}
    buttons[(buttons.indexOf(e.target)+(e.key==="ArrowUp"?-1:1)+buttons.length)%buttons.length].focus();
  };
  menu.onclick=async e=>{
    const option=e.target.closest("button")?.dataset.option;
    if(!option)return;
    e.stopPropagation();
    closeGroupMenu(true);
    if(option==="edit")groupForm(info,group.parent,afterFolder,group);
    if(option==="new")groupForm(info,group.id,afterFolder,null,true);
    if(option==="trash")try{await reviewTrash(group.id);}catch(err){notify(err.message);}
  };
}
$("#nav").addEventListener("contextmenu",e=>{
  const trigger=e.target.closest(".tree-row")?.querySelector("[data-group-menu]");
  if(trigger){e.preventDefault();openGroupMenu(trigger,e);}
});
$("#nav").addEventListener("click",e=>{
  const trigger=e.target.closest("[data-group-menu]");
  if(trigger){e.stopPropagation();openGroupMenu(trigger);}
});
document.addEventListener("pointerdown",e=>{
  if(groupMenu && !groupMenu.element.contains(e.target) && !groupMenu.trigger.contains(e.target))closeGroupMenu();
});
window.addEventListener("resize",()=>closeGroupMenu());
window.addEventListener("scroll",()=>closeGroupMenu(),true);
document.addEventListener("click",async e=>{
  const link=e.target.closest("a");
  if(link&&localCollection()&&picking&&picked.size&&link.hash?.startsWith("#/from/")){
    history.replaceState({instance:info.instance_id,checked:[...picked.values()]},"");
  }
  if(link?.closest("#library-sidebar") && narrowScreen.matches)setNavigation(false,true);
  if(link?.matches(".detail-top .back")&&route().params.has("back")&&history.length>1){
    e.preventDefault();history.back();return;
  }
  if(link && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && e.button===0){
    if(link.closest("#recycle-bin,.scene-section,.group-ancestors") && !link.hasAttribute("data-scope")){
      clearTimeout(debounce);debounce=null;
    }
    if(link.hasAttribute("data-scope") && !link.closest(".local-source")){
      e.preventDefault();
      const p=route().id?new URLSearchParams(lastList.split("?")[1]||""):route().params;
      if(sceneCollection(p)){
        clearTimeout(debounce);debounce=null;location.hash=scopeHref(p,link.dataset.scope);
      }else filters({folder:link.dataset.scope,trash:null});
      return;
    }
    if(link.getAttribute("href")?.startsWith("#/a/") && link.matches(".asset-card,.list-row,.graph-asset-open,.graph-node-file,.graph-file-open")){
      e.preventDefault();await openAsset(link.hash);return;
    }
  }
  const b=e.target.closest("button");
  if(!b)return;
  const r=route(),act=b.dataset.act;
  try{
    if(b.dataset.sourceToggle){
      const prefix=b.dataset.sourceToggle, target=document.getElementById(prefix+"groups");
      target.hidden=!target.hidden;
      if(target.hidden)closedSources.add(prefix);else closedSources.delete(prefix);
      b.setAttribute("aria-expanded",String(!target.hidden));
      sessionStorage.setItem("closed-sources",JSON.stringify([...closedSources]));
      return;
    }
    if(b.dataset.sceneBranch){
      const open=b.getAttribute("aria-expanded")!=="true";
      b.setAttribute("aria-expanded",String(open));b.parentElement.nextElementSibling.hidden=!open;
      sceneOpen.set(b.dataset.sceneBranch,open);
      return;
    }
    if(b.dataset.branch){toggleBranch(b);return;}
    if(b.dataset.unfilter){filters({tag:r.params.getAll("tag").filter(x=>x!==b.dataset.unfilter)});return;}
    if(b.dataset.unpin){await api("/filters/"+b.dataset.unpin,"DELETE");await render(true);return;}
    if(b.dataset.ver){await openAsset(assetLink(current.id,b.dataset.ver));return;}
    if(b.dataset.file!==undefined){await openAsset(assetLink(current.id,version.id,b.dataset.file));return;}
    if(act==="close")$("#editor").close();
    if(act==="reload"){await render(true);return;}
    if(!info)return;
    switch(act){
      case "toggle-empty":
        showEmpty=!showEmpty;newFolder=null;
        await render();break;
      case "manage-keys":case "enter-key":location.assign("/library-ui/access.html");break;
      case "scene-import":{
        if(info.can_manage && sceneCollection(r.params))await import("/library-ui/scene-import.js").then(({openSceneImport})=>openSceneImport(info,b,()=>render(true)));
        break;
      }
      case "new":newAsset();break;
      case "local-create-scene":createInDirectory("scene");break;
      case "local-import":createInDirectory("import");break;
      case "local-create-group":createInDirectory("group");break;
      case "edit":assetForm(info,null,current,afterAsset);break;
      case "version":versionForm(info,current,afterAsset);break;
      case "group":groupForm(info,null,afterFolder);break;
      case "child-group":{
        const parent=r.params.get("folder");
        if(info.can_group && info.folders.some(f=>f.id===parent))groupForm(info,parent,afterFolder,null,true);
        break;
      }
      case "edit-group":{
        const g=info.folders.find(f=>f.id===r.params.get("folder"));
        if(g)groupForm(info,g.parent,afterFolder,g);break;}
      case "location":locationForm(info,directorySummaries);break;
      case "desktop-settings":
        await api("/desktop/settings","POST",{});
        notify("已打开桌面存储库列表。");break;
      case "open-directory":{
        b.disabled=true;
        try {
          const {url}=await api("/desktop/directories/"+enc(b.dataset.library)+"/open","POST",{binding:directorySummaries.find(d=>d.key===b.dataset.library)?.binding});
          location.assign(url+(b.dataset.item?assetLink(b.dataset.item):(localCollection()==="scenes"?sceneList+"&scope=directory":"#/?scope=directory")));
        }finally{b.disabled=false;}
        break;
      }
      case "tags":{
        const dir=localCollection()&&directorySummaries.find(d=>d.key===r.params.get("source"));
        const target=dir?{source:dir.key,binding:dir.binding}:null;
        const data=dir?await api(atDirectory("/info",target)):info;
        manageTags({...data,library_name:dir?.root||info.root||data.library_name},async(old,name)=>{
          if(old&&r.params.getAll("tag").includes(old)){
            const q=editedParams(r.params,{tag:r.params.getAll("tag").map(t=>t===old?name:t)});
            history.replaceState(history.state,"",location.hash.split("?")[0]+"?"+q);
          }
          await render(true);
        },target);
        break;
      }
      case "save-filter":saveFilter(r.params,()=>render(true));break;
      case "pick":
        if(picking)endSelection();else picking=true;
        if(overview){
          b.textContent=picking?"取消选择":(localCollection()==="scenes"||sceneCollection(r.params))?"选择场景":"选择资产";
          b.setAttribute("aria-pressed",String(picking));
          $(".selection-bar").hidden=!picking;
          overview.refreshSelection();
          showPickCount();
        }else await render();
        break;
      case "scene-package":{
        const id=version.id;
        b.disabled=true;
        try{await api("/versions/"+enc(id)+"/scene-package?check=1");location.assign("/api/v1/versions/"+enc(id)+"/scene-package");}
        finally{b.disabled=false;}
        break;
      }
      case "download-picked":{
        if(!info.can_download || downloading || !picked.size)break;
        const items=[...picked.values()];
        downloading=true;b.disabled=true;
        try {
          const {downloadSelection}=await import("./downloads.js");
          const empty=await downloadSelection(items,msg=>{b.textContent=msg;});
          notify(empty?"已打包，跳过 "+empty+" 件空资产。":"已开始下载 ZIP");
        } finally {
          downloading=false;b.textContent="下载 ZIP";showPickCount();
        }
        break;
      }
      case "undo-batch":{
        b.disabled=true;
        try{
          while(undoRows.length){
            const item=undoRows[0];
            await api(atDirectory("/assets/"+enc(item.assetId)+"/restore",item),"POST",{rev:item.rev+1},newRequestKey());
            undoRows.shift();
          }
        }finally{await render(true);}
        break;
      }
      case "trash-picked":
        if(localCollection())await batch("trash");else if(picking && picked.size)await reviewTrash();
        break;
      case "move":
        if(localCollection())await batch("move");else if(picked.size)moveForm(info,[...picked.values()],async()=>{endSelection();await render(true);});
        break;
      case "show-children":filters({include_children:null});break;
      case "copy":await copy(selected.path);break;
      case "source":await copy(selected.source);break;
      case "export":{
        const v=version.id,f=selected.ordinal;
        const result=await api("/versions/"+v+"/files/"+f+"/export","POST",{reveal:true});
        if(version?.id===v && selected?.ordinal===f)$("#work-copy").textContent=result.path;
        notify("已生成可用原名打开的文件副本");break;}
      case "tree":case "grid":case "list":{
        const collection=localCollection()||(sceneCollection(r.params)?"scenes":"assets");
        views[collection]=act;
        try { sessionStorage.setItem(viewKey(collection),act); } catch { /* Optional persistence. */ }
        await render();
        break;}
      case "clear-tags":filters({tag:null});break;
      case "clear":if(localCollection()){filters({type:null,extension:null,tag:null,q:null});break;}filters({folder:null,kind:sceneCollection(r.params)?"scene":null,extension:null,tag:null,q:null});break;
      case "prev":case "next":{
        const step=Number(r.params.get("limit")||48);
        const offset=Math.max(0,Number(r.params.get("offset")||0)+(act==="next"?step:-step));
        filters({offset:offset?String(offset):null});break;}
      case "delete":{
        const a=current;
        const usage=await api("/assets/"+enc(a.id)+"/scene-usage");
        if(current?.id!==a.id)break;
        const affected=usage.items.map(s=>s.name+" V"+s.version+"（"+s.count+" 处）");
        const message=["将「"+a.name+"」移入回收站？",affected.length?"以下场景使用了它，访客可能看不到这些部件。"+affected.join("、"):"",usage.unreadable?"有 "+usage.unreadable+" 个场景版本未能核对。":""].filter(Boolean).join(" ");
        decision("删除资产",message,"移入回收站",async()=>{
          await api("/assets/"+a.id,"DELETE",{rev:a.rev});localIndexTime=0;info=await api("/info");location.hash=lastList;notify("资产已移入回收站");});break;}
      case "untrash":await afterAsset(await api("/assets/"+current.id+"/restore","POST",{rev:current.rev}));notify("资产已恢复");break;
      case "restore-version":{
        const a=current,v=version;
        decision("恢复旧版本","以 V"+v.num+" 的全部文件创建 V"+(a.number+1)+"。","恢复为新版本",async()=>{
          await afterAsset(await api("/assets/"+a.id+"/versions/"+v.id+"/restore","POST",{rev:a.rev}));});break;}
      case "delete-group":{
        const group=r.params.get("folder");
        if(info.features?.includes("batch_trash")){await reviewTrash(group);break;}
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
  if(id==="sort"&&localCollection()){
    const params=route().params;
    location.hash=directoryHref(localCollection(),params.get("source"),params.get("folder"),input.value.trim(),value);
    return;
  }
  if(id==="kind"&&localCollection()){filters({type:value});return;}
  if(id==="folder"||id==="kind"||id==="sort")filters({[id]:value});
  if(e.target.closest(".tag-options")){
    const tags=Array.from(main.querySelectorAll(".tag-options input:checked"),c=>c.value);
    const query=$("#tag-query").value;
    const again=()=>{
      const target=[...main.querySelectorAll(".tag-options input")].find(c=>c.value===value);
      if(target){
        target.closest("details").open=true;
        $("#tag-query").value=query;
        $("#tag-query").dispatchEvent(new Event("input",{bubbles:true}));
        target.focus();
      }
    };
    const observer=new MutationObserver(()=>{if(!e.target.isConnected){observer.disconnect();again();}});
    observer.observe(main,{childList:true});
    filters({tag:tags});
  }

});
input.addEventListener("input",()=>{clearTimeout(debounce);debounce=setTimeout(()=>{
  debounce=null;
  if(localCollection()){
    const query=input.value.trim();
    const params=route().params;
    history.replaceState(null,"",directoryHref(localCollection(),params.get("source"),params.get("folder"),query));render();
  }else if(sharedView()&&route().id){
    location.hash=directoryHref("assets",null,null,input.value.trim());
  }else filters({q:input.value.trim()},true);
},150);});
document.addEventListener("pointerdown",event=>{
  const sheet=main.querySelector(".filter-disclosure[open]");
  if(sheet&&!sheet.contains(event.target))sheet.open=false;
  if(narrowScreen.matches && !$("#library-sidebar").hidden && !event.target.closest("#nav-switch,#library-sidebar,dialog,.group-menu"))setNavigation(false,true);
});
document.addEventListener("keydown",e=>{
  const sheet=main.querySelector(".filter-disclosure[open]");
  if(document.querySelector("dialog[open]"))return;
  if(e.key==="Escape" && sheet){sheet.open=false;sheet.querySelector("summary").focus();return;}
  const typing=e.target.closest("input,select,textarea,[contenteditable]");
  if((e.key.toLowerCase()==="k"&&!e.shiftKey&&(e.ctrlKey||e.metaKey))||(!typing&&e.key==="/")){
    e.preventDefault();input.focus();input.select();
  }else if(!typing && e.key.toLowerCase()==="n" && !e.altKey && !e.ctrlKey && !e.metaKey && info && info.can_manage!==false){
    e.preventDefault();newAsset();
  }else if(e.key==="Escape" && !$("#library-sidebar").hidden && (narrowScreen.matches || $("#library-sidebar").contains(e.target))){
    setNavigation(false,true);navReopen.focus();
  }else if(e.key==="Escape" && route().id){main.querySelector(".detail-top .back")?.click();}
});
window.addEventListener("hashchange",()=>render());
let checkingDirectories=false;
async function refreshDirectoryAvailability(){
  if(checkingDirectories||document.hidden||!info||(!directoryEndpoint(info)&&!info.guest)||document.querySelector("dialog[open]"))return;
  checkingDirectories=true;
  const token=generation;
  try{
    if(!directoryEndpoint(info)){
      const data=await api("/info");
      if(token===generation&&directoryEndpoint(data))await render(true);
      return;
    }
    const {directories}=await api(directoryEndpoint(info));
    if(token!==generation)return;
    const signature=rows=>JSON.stringify(rows.map(d=>[d.key,d.binding,d.name,d.asset_count,d.scene_count,d.trash]));
    if(signature(namedDirectories(directories))!==signature(directorySummaries)){
      await render(true);
    }
  }catch(error){
    if(sharedView()&&[401,403].includes(error.status))await render(true);
  }
  finally{checkingDirectories=false;}
}
window.addEventListener("focus",refreshDirectoryAvailability);
window.setInterval(refreshDirectoryAvailability,10000);
render().then(()=>{
  const url=new URL(location.href);
  const action=url.searchParams.get("new");
  if(!["asset","group","import"].includes(action))return;
  const returnOnCancel=url.searchParams.get("returnOnCancel")==="1";
  url.searchParams.delete("returnOnCancel");
  url.searchParams.delete("new");
  history.replaceState(null,"",url);
  if(action==="import"&&info?.can_manage)main.querySelector('[data-act="scene-import"]')?.click();
  else if(action==="group"&&info?.can_group)groupForm(info,route().params.get("folder"),afterFolder);
  else if(action==="asset"&&info && (info.can_manage || info.can_create)){
    const params=route().params;
    const same=!params.has("source") || directorySummaries.some(d=>d.current && d.key===params.get("source"));
    let created=false;
    assetForm(info,same?params.get("folder"):null,null,a=>{
      created=true;
      return afterAsset(a);
    });
    if(returnOnCancel && info.local_directories && localCollection()){
      $("#editor").addEventListener("close",()=>{
        if(!created && location.href===url.href)history.back();
      },{once:true});
    }
  }
});
