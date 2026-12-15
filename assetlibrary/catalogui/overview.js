import {tagStrip} from "./tags.js";
import {api, enc, escape as h, fmt} from "./common.js";
import {groupColors} from "./groups.js";

const padding = 28;
const rankWidth = 192;
const rowGap = 13;
const defaultColor = "#6984aa";

export function overviewMarkup(pageItems, total) {
  return '<section class="asset-graph-shell" aria-label="资产关系图">'+
    '<div class="graph-tools"><div class="graph-modes" role="group" aria-label="树状全览视图" hidden>'+
    '<button type="button" data-tree-mode="groups" aria-pressed="true">分组归属</button>'+
    '<button type="button" data-tree-mode="works" aria-pressed="false">作品依赖</button></div><div class="graph-key">'+
    '<span><i class="graph-key-folder"></i>资产组</span><span><i class="graph-key-asset"></i>资产</span>'+
    '<span><i class="graph-key-file"></i>版本与文件</span>'+
    (total>pageItems?'<small>本页 '+pageItems+' / '+total+' 件</small>':"")+'</div>'+
    '<div class="graph-zoom"><button type="button" data-graph-zoom="out" aria-label="缩小">−</button>'+
    '<output aria-label="缩放比例"></output><button type="button" data-graph-zoom="in" aria-label="放大">＋</button>'+
    '<button type="button" data-graph-zoom="fit">适合窗口</button><button type="button" data-enlarge aria-pressed="false">铺满画布</button></div></div>'+
    '<div class="graph-viewport" tabindex="0" aria-label="关系画布，滚轮缩放，拖动空白处平移，方向键平移"><div class="graph-space"><div class="graph-plane"></div></div></div>'+
    '<p class="graph-status" role="status" aria-live="polite"></p></section>';
}

function graphData(info, items, scope, label, showEmptyGroups) {
  const colors = groupColors(info);
  const folders = new Map(info.folders.map(group => [group.id,{
    ...group,key:"group-"+group.id,type:"group",color:colors.get(group.id) || defaultColor,children:[]
  }]));
  const top = [];
  const unassigned = {key:"unassigned",type:"group",name:"未分组",color:defaultColor,children:[]};
  for (const group of folders.values()) {
    (folders.get(group.parent)?.children || top).push(group);
  }
  for (const item of items) {
    const parent = folders.get(item.folder) || unassigned;
    parent.children.push({
      key:"asset-"+item.id,type:"asset",id:item.id,href:item.href,name:item.name,tags:item.tags,color:parent.color,children:[],
      note:info.types[item.kind]+(item.number?" · V"+item.number:" · 待上传")+" · "+fmt(item.bytes)
    });
  }

  function prepare(group) {
    if (group.type==="asset") return true;
    group.children=group.children.filter(prepare);
    group.count=group.children.reduce((count,child)=>count+(child.type==="asset"?1:child.count),0);
    group.note=group.count+" 项资产";
    return showEmptyGroups || group.count>0;
  }
  const scopedGroup=folders.get(scope) || (scope==="unassigned"?unassigned:null);
  if (scopedGroup) {
    prepare(scopedGroup);
    return {...scopedGroup,key:"root",type:"root"};
  }
  const children=[...top,unassigned].filter(group=>group===unassigned&&!group.children.length?false:prepare(group));
  return {key:"root",type:"root",name:label,note:items.length+" 项资产",color:defaultColor,children};
}

function workTree(rows, items, info) {
  const assets=new Map(items.map(item=>[item.id,item]));
  const palette=groupColors(info);
  const root={type:"root",key:"work-root",name:"作品依赖",children:[],color:defaultColor};
  const nodes=new Map();
  const referenced=new Set();
  function branch(parent,key,name,color,href) {
    if(!nodes.has(key)) {
      const node={type:"group",key,name,color,href,children:[]};
      nodes.set(key,node);
      parent.children.push(node);
    }
    return nodes.get(key);
  }
  for(const row of rows) {
    const asset=assets.get(row.asset);
    if(!asset)continue;
    referenced.add(asset.id);
    const color=palette.get(asset.folder)||defaultColor;
    const origin=row.origin||"", prefix=row.source?row.source+"/":"";
    const work=branch(root,"work-"+prefix+row.work_id,row.work_name,defaultColor,origin+"/works/#"+enc(row.work_id));
    const snap=branch(work,"snap-"+prefix+row.snapshot_id,"V"+String(row.seq).padStart(3,"0"),work.color,work.href+"/"+enc(row.snapshot_id));
    snap.seq=row.seq;
    const version=branch(snap,snap.key+"-"+row.version_id,asset.name,color,(origin?origin+"/":"")+"#/a/"+enc(asset.assetId||asset.id)+"?v="+enc(row.version_id));
    version.assetId=asset.id;
    version.tags=asset.tags;
    version.note="资产 V"+row.num;
    const fileUrl=origin+(row.external_part?"/api/v2/content/"+enc(row.version_id)+"/"+row.external_part.split("/").map(enc).join("/"):"/api/v1/versions/"+enc(row.version_id)+"/files/"+row.ordinal);
    version.children.push({type:"file",key:version.key+"-"+row.mount,name:row.mount.split("/").at(-1),title:row.mount,
      download:fileUrl, note:row.external_part?"外部原件":"引用文件",color,href:row.external_part?fileUrl:version.href+"&f="+row.ordinal,children:[]});
  }
  root.children.sort((a,b)=>a.name.localeCompare(b.name,"zh-CN"));
  root.note=root.children.length+" 部作品";
  for(const work of root.children) {
    work.note=work.children.length+" 个作品版本";
    work.children.sort((a,b)=>b.seq-a.seq);
    for(const snapshot of work.children)snapshot.note=snapshot.children.length+" 个资产版本";
  }
  if(referenced.size<assets.size){
    const remaining=items.filter(item=>!referenced.has(item.id));
    root.children.push({type:"group",key:"without-work",name:"暂无作品引用",note:remaining.length+" 项资产",
      color:defaultColor,children:remaining.map(item=>({type:"file",key:"unlinked-"+item.id,assetId:item.id,name:item.name,tags:item.tags,
        note:info.types[item.kind],color:palette.get(item.folder)||defaultColor,href:item.href||"#/a/"+enc(item.id),children:[]}))});
  }
  return root;
}

function arrange(root, collapsed, selected, asset, versionId) {
  const points=[];
  const edges=[];
  let width=0;

  function place(node, rank, parent) {
    const x=padding+rank*rankWidth;
    const w=node.href||node.type==="asset"||node.type==="file"?178:137;
    const point={...node,x,w,branches:[]};
    points.push(point);
    width=Math.max(width,x+w+padding);
    if (parent) edges.push([parent,point]);
    let children=collapsed.has(node.key)?[]:node.children;
    if(node.type==="asset" && node.id===selected && asset) {
      children=asset.versions.map(version=>({
        type:"version",key:"version-"+version.id,id:version.id,owner:node.id,
        name:"V"+version.num,note:version.files.length+" 个文件",color:node.color,
        title:version.note,canExpand:version.files.length>0,
        children:version.id===versionId?version.files.map(file=>({
          download:(asset.baseUrl||"")+"/api/v1/versions/"+enc(version.id)+"/files/"+file.ordinal,
          type:"file",key:"file-"+version.id+"-"+file.ordinal,name:file.name,note:fmt(file.size),
          href:(asset.baseUrl?asset.baseUrl+"/":"")+"#/a/"+enc(asset.id||node.id)+"?v="+enc(version.id)+"&f="+file.ordinal,color:node.color,children:[]
        })):[]
      }));
    }
    point.branches=children.map(child=>place(child,rank+1,point));
    return point;
  }
  place(root,0,null);
  return {points,edges,width};
}

function positionRows(graph, elements) {
  // Read the actual wrapped heights before writing positions at the current zoom.
  graph.points.forEach((point,i)=>{ point.height=elements[i].offsetHeight; });
  for(let i=graph.points.length-1;i>=0;i--){
    const point=graph.points[i];
    let span=0;
    for(const child of point.branches){
      if(span)span+=rowGap+(child.type==="group"?9:0);
      child.offset=span;
      span+=child.span;
    }
    point.span=Math.max(point.height,span);
    point.childInset=(point.span-span)/2;
  }
  graph.points[0].top=padding;
  graph.points.forEach((point,i)=>{
    point.y=point.top+point.span/2;
    elements[i].style.top=(point.y-point.height/2)+"px";
    for(const child of point.branches)child.top=point.top+point.childInset+child.offset;
  });
  graph.height=2*padding+graph.points[0].span;
}

function graphTags(tags){
  if(!tags?.length)return "";
  const ordered=[...tags.filter(t=>t.length<=10),...tags.filter(t=>t.length>10)];
  return '<span class="graph-tags" title="'+h(tags.join(" · "))+'">'+tagStrip(ordered,2)+
    '<span class="graph-all-tags">'+tagStrip(tags)+'</span></span>';
}

function nodeMarkup(node, collapsed, selected, versionId, loading, selectable, canDownload) {
  const style='style="left:'+node.x+'px;width:'+node.w+'px;--branch:'+h(node.color)+'"';
  const userTitle=node.id || node.href || node.key.startsWith('group-') || node.type==='file';
  const label='<span class="graph-node-text"><strong'+(userTitle?' translate="no"':'')+'>'+h(node.name)+'</strong><small>'+h(node.note)+'</small>'+graphTags(node.tags)+'</span>';
  const classes='graph-node graph-node-'+node.type;
  const assetNode=node.type==="asset";
  const expandable=assetNode || node.canExpand || (node.type==="group" && node.children.length>0);
  const expanded=assetNode ? node.id===selected : node.type==="version" ? node.id===versionId : !collapsed.has(node.key);
  if(selectable){
    const check='<label class="graph-choice"><input type="checkbox" data-graph-pick="'+h(node.key)+'" aria-label="选择 '+h(node.name)+'">'+label+'</label>';
    const toggle=expandable?'<button type="button" class="graph-expander" data-graph-node="'+h(node.key)+'" aria-expanded="'+expanded+'" aria-label="'+(expanded?"收起":"展开")+" "+h(node.name)+'">'+(expanded?"−":"＋")+'</button>':"";
    return '<div class="'+classes+' graph-selectable" '+style+'>'+check+toggle+'</div>';
  }
  if(node.download&&!canDownload&&node.download===node.href)return '<div class="'+classes+'" '+style+'>'+label+'</div>';
  if(node.download&&canDownload)return '<div class="'+classes+' graph-downloadable" '+style+'><a class="graph-file-open" href="'+h(node.href)+'" data-user-title title="'+h(node.title||node.name)+'">'+label+'</a>'+
    '<a class="graph-download" href="'+h(node.download)+'" download aria-label="下载 '+h(node.name)+'" title="下载文件">↓</a></div>';
  if (node.type==="file") return '<a class="'+classes+'" '+style+' href="'+h(node.href)+'" data-user-title title="'+h(node.title||node.name)+'">'+label+'</a>';
  if (!expandable) return '<div class="'+classes+'" '+style+'>'+label+'</div>';
  const verb=assetNode?"版本":node.type==="version"?"文件":"分支";
  return '<div class="'+classes+'" '+style+'><button type="button" class="graph-node-control" data-graph-node="'+h(node.key)+
    '" aria-expanded="'+expanded+'" aria-label="'+(expanded?"收起":"展开")+verb+" "+h(node.name)+'" data-user-title title="'+h(node.title||node.name)+'">'+
    label+'<span class="graph-expander" aria-hidden="true">'+(loading===node.id?"·":expanded?"−":"＋")+'</span></button>'+
    (assetNode||node.href?'<a class="graph-asset-open" href="'+h(node.href||("#/a/"+enc(node.id)))+'" aria-label="查看 '+h(node.name)+'" title="查看详情">↗</a>':"")+'</div>';
}

function drawLinks(canvas, graph) {
  const density=Math.min(window.devicePixelRatio || 1,2,8192/graph.width,8192/graph.height);
  canvas.width=Math.ceil(graph.width*density);
  canvas.height=Math.ceil(graph.height*density);
  const ctx=canvas.getContext("2d");
  if (!ctx) return;
  ctx.scale(density,density);
  ctx.lineWidth=2.2;
  for (const [from,to] of graph.edges) {
    const start=from.x+from.w;
    const curve=start+(to.x-start)*.5;
    ctx.strokeStyle=to.color;
    ctx.globalAlpha=to.type==="group" ? .67 : .47;
    ctx.beginPath();
    ctx.moveTo(start,from.y);
    ctx.bezierCurveTo(curve,from.y,curve,to.y,to.x,to.y);
    ctx.stroke();
  }
}

export function mountOverview(shell, info, items, scope, label, showEmptyGroups, selection) {
  const groupsRoot=graphData(info,items,scope,label,showEmptyGroups);
  let root=groupsRoot, worksRoot=null, mode="groups", disposed=false;
  const viewport=shell.querySelector(".graph-viewport");
  const plane=shell.querySelector(".graph-plane");
  const zoomLabel=shell.querySelector("output");
  const status=shell.querySelector(".graph-status");
  const groupCollapsed=new Set(items.length>24?root.children.filter(node=>node.type==="group").map(node=>node.key):[]);
  const workCollapsed=new Set();
  let collapsed=groupCollapsed;
  let graph, scale=1, selected=null, asset=null, versionId=null, loading=null, requestId=0, manualZoom=false, drag=null;

  let panX=0, panY=0;
  const assetsById=new Map(items.map(item=>[item.id,item]));
  const members=new Map();

  function indexBranch(node){
    const ids=new Set();
    if(node.assetId || node.type==="asset")ids.add(node.assetId || node.id);
    for(const child of node.children){
      for(const id of indexBranch(child))ids.add(id);
    }
    if(ids.size)members.set(node.key,ids);
    return ids;
  }
  indexBranch(groupsRoot);

  function syncChecks(){
    for(const box of plane.querySelectorAll("[data-graph-pick]")){
      const ids=members.get(box.dataset.graphPick);
      let count=0;
      for(const id of ids)if(selection.has(id))count++;
      box.checked=count===ids.size;
      box.indeterminate=count>0 && count<ids.size;
    }
  }
  plane.addEventListener("change",event=>{
    const key=event.target.dataset.graphPick;
    if(!key || !selection.active())return;
    const records=Array.from(members.get(key),id=>assetsById.get(id));
    selection.change(records,event.target.checked);
    syncChecks();
  });

  function position(){
    plane.style.transform="translate("+panX+"px,"+panY+"px) scale("+scale+")";
    zoomLabel.value=Math.round(scale*100)+"%";
  }
  function zoomAt(next,x=viewport.clientWidth/2,y=viewport.clientHeight/2){
    const ratio=Math.max(.18,Math.min(2.2,next))/scale;
    panX=x-(x-panX)*ratio;
    panY=y-(y-panY)*ratio;
    scale*=ratio;
    manualZoom=true;
    position();
  }
  function fit(explicit=false) {
    const fitScale=Math.min(1.1,(viewport.clientWidth-12)/graph.width,(viewport.clientHeight-12)/graph.height);
    const minimum=explicit ? .18 : viewport.clientWidth<480 ? .65 : .42;
    scale=Math.max(minimum,fitScale);
    panX=Math.max(0,(viewport.clientWidth-graph.width*scale)/2);
    panY=Math.max(0,(viewport.clientHeight-graph.height*scale)/2);
    position();
  }

  function repaint(focus, fitView=false) {
    graph=arrange(root,collapsed,selected,asset,versionId);
    plane.style.width=graph.width+"px";
    plane.innerHTML='<canvas class="graph-links" aria-hidden="true"></canvas>'+
      graph.points.map(node=>nodeMarkup(node,collapsed,selected,versionId,loading,selection.active() && members.has(node.key),info.can_download!==false)).join("");
    positionRows(graph,plane.querySelectorAll(".graph-node"));
    plane.style.height=graph.height+"px";
    drawLinks(plane.querySelector("canvas"),graph);
    if(fitView && !manualZoom)fit();
    else position();
    syncChecks();
    if(focus)plane.querySelector('[data-graph-node="'+CSS.escape(focus)+'"]')?.focus({preventScroll:true});
    const opened=selected && asset;
    if(opened && fitView && !manualZoom){
      const point=graph.points.find(node=>node.id===versionId);
      if(point && (point.x+point.w)*scale>viewport.clientWidth){
        panX=viewport.clientWidth/2-point.x*scale;
        position();
      }
    }
  }

  const modes=shell.querySelector(".graph-modes");
  const legend=shell.querySelector(".graph-key");
  const groupLegend=legend.innerHTML;
  let workRequest=null;
  async function changeMode(next) {
    mode=next;
    for(const b of modes.querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.treeMode===mode));
    legend.innerHTML=mode==="works"?"作品 › 作品版本 › 资产版本 › 文件":groupLegend;
    if(next==="works" && !worksRoot){
      shell.classList.add("waiting-for-tree");
      viewport.setAttribute("aria-busy","true");
      status.textContent="正在读取作品依赖…";
      try {
        workRequest ??= loadWorks().finally(()=>{workRequest=null;});
        await workRequest;
      } catch(error){
        if(!disposed && mode==="works"){
          viewport.removeAttribute("aria-busy");
          status.textContent=error.message+" 可点击「作品依赖」重试。";
        }
        return;
      }
      if(disposed || mode!==next)return;
    }
    shell.classList.remove("waiting-for-tree");
    viewport.removeAttribute("aria-busy");
    root=mode==="works"?worksRoot:groupsRoot;
    collapsed=mode==="works"?workCollapsed:groupCollapsed;
    status.textContent=mode==="works"&&!root.children.length?"当前资产没有已冻结的作品引用记录。":"";
    manualZoom=false;
    repaint(null,true);
  }

  shell.addEventListener("click",async event=>{
    const button=event.target.closest("button");
    if(!button)return;
    if(button.hasAttribute("data-enlarge")){
      const large=shell.classList.toggle("expanded-graph");
      button.setAttribute("aria-pressed",String(large));
      button.textContent=large?"退出大图":"铺满画布";
      return;
    }
    if(button.dataset.treeMode){
      if(mode!==button.dataset.treeMode || (mode==="works" && !worksRoot && !workRequest))changeMode(button.dataset.treeMode);
      return;
    }
    const zoom=button.dataset.graphZoom;
    if(zoom){
      manualZoom=zoom!=="fit";
      if(manualZoom)zoomAt(scale*(zoom==="in"?1.25:.8));
      else fit(true);
      return;
    }
    const key=button.dataset.graphNode;
    if(!key)return;
    const point=graph.points.find(item=>item.key===key);
    if(!point)return;
    if(point.type==="group"){
      if(collapsed.has(key))collapsed.delete(key);
      else collapsed.add(key);
      repaint(key,true);
      return;
    }
    if(point.type==="version"){
      versionId=point.id===versionId?null:point.id;
      repaint(key,true);
      return;
    }
    const req=++requestId;
    if(point.id===selected || point.id===loading){
      selected=null;asset=null;versionId=null;loading=null;
      status.textContent="";
      repaint(key,true);
      return;
    }
    loading=point.id;
    status.textContent="正在读取「"+point.name+"」的版本…";
    repaint(key);
    try {
      const record=selection.loadAsset?await selection.loadAsset(point.id):await api("/assets/"+enc(point.id));
      if(req!==requestId || !shell.isConnected)return;
      selected=point.id;asset=record;versionId=record.versions[0]?.id||null;loading=null;
      status.textContent=record.versions.length?"":"「"+record.name+"」尚未上传版本。";
      repaint(key,true);
    }catch(error){
      if(req!==requestId || !shell.isConnected)return;
      loading=null;
      status.textContent=error.message;
      repaint(key);
    }
  });

  viewport.addEventListener("wheel",event=>{
    if(!event.deltaY)return;
    event.preventDefault();
    const rect=viewport.getBoundingClientRect();
    const unit=event.deltaMode===1?16:event.deltaMode===2?viewport.clientHeight:1;
    const delta=Math.max(-600,Math.min(600,event.deltaY*unit));
    zoomAt(scale*Math.exp(-delta*.002),event.clientX-rect.left,event.clientY-rect.top);
  },{passive:false});
  viewport.addEventListener("pointerdown",event=>{
    if(!event.isPrimary || event.button!==0 || event.target.closest(".graph-node"))return;
    drag={id:event.pointerId,x:event.clientX,y:event.clientY,left:panX,top:panY};
    viewport.setPointerCapture(event.pointerId);
    viewport.classList.add("is-dragging");
  });
  viewport.addEventListener("pointermove",event=>{
    if(drag?.id!==event.pointerId)return;
    manualZoom=true;
    panX=drag.left+event.clientX-drag.x;
    panY=drag.top+event.clientY-drag.y;
    position();
  });
  viewport.addEventListener("lostpointercapture",()=>{
    drag=null;
    viewport.classList.remove("is-dragging");
  });
  viewport.addEventListener("keydown",event=>{
    if(event.target!==viewport)return;
    const step=40;
    const delta={ArrowLeft:[step,0],ArrowRight:[-step,0],ArrowUp:[0,step],ArrowDown:[0,-step]}[event.key];
    if(!delta)return;
    event.preventDefault();
    manualZoom=true;panX+=delta[0];panY+=delta[1];position();
  });
  // Keep keyboard navigation usable when tabbing into an off-screen branch.
  plane.addEventListener("focusin",event=>{
    if(!event.target.matches(":focus-visible"))return;
    const el=event.target.getBoundingClientRect(), area=viewport.getBoundingClientRect();
    const dx=Math.max(0,area.left+4-el.left)+Math.min(0,area.right-4-el.right);
    const dy=Math.max(0,area.top+4-el.top)+Math.min(0,area.bottom-4-el.bottom);
    if(dx||dy){panX+=dx;panY+=dy;position();}
  });
  repaint(null,true);
  modes.hidden=!info.features?.includes("dependency_tree");
  async function loadWorks(){
      let rows;
      if(selection.loadWorks){
        rows=await selection.loadWorks();
      }else{
        rows=[];
        let cursor=null;
        do{
          const params=cursor?new URLSearchParams({snapshot:cursor[0],mount:cursor[1]}):"";
          const response=await fetch("/api/v2/dependency-tree?"+params,{cache:"no-store"});
          if(disposed)return;
          if(!response.ok)throw new Error("作品依赖读取失败。");
          const page=await response.json();
          rows.push(...page.items);
          cursor=page.next;
        }while(cursor&&!disposed);
      }
      if(disposed)return;
      worksRoot=workTree(rows,items,info);
      indexBranch(worksRoot);
      for(const work of worksRoot.children){
        if(work.key==="without-work"){workCollapsed.add(work.key);continue;}
        for(const snapshot of work.children.slice(1))workCollapsed.add(snapshot.key);
        for(const snapshot of work.children)for(const member of snapshot.children)workCollapsed.add(member.key);
      }
  }
  const onEscape=event=>{
    if(event.key==="Escape"&&shell.classList.contains("expanded-graph"))shell.querySelector("[data-enlarge]").click();
  };
  document.addEventListener("keydown",onEscape);
  let lastWidth=viewport.clientWidth, lastHeight=viewport.clientHeight;
  const observer=new ResizeObserver(()=>{
    const width=viewport.clientWidth,height=viewport.clientHeight;
    if(disposed || !width || !height || (width===lastWidth && height===lastHeight))return;
    lastWidth=width;lastHeight=height;
    if(manualZoom)position();
    else fit();
  });
  observer.observe(viewport);
  const remeasure=()=>{
    if(disposed||!graph)return;
    positionRows(graph,plane.querySelectorAll(".graph-node"));
    plane.style.height=graph.height+"px";
    drawLinks(plane.querySelector("canvas"),graph);
    if(manualZoom)position();else fit();
  };
  document.fonts?.addEventListener("loadingdone",remeasure);
  document.addEventListener("lancove:languagechange",remeasure);
  return {
    refreshSelection:()=>repaint(null),
    dispose(){disposed=true;hideLabels();document.fonts?.removeEventListener("loadingdone",remeasure);document.removeEventListener("lancove:languagechange",remeasure);observer.disconnect();document.removeEventListener("keydown",onEscape);}
  };
}


// Keep the measured graph boxes unchanged when revealing all labels.
let tagPopup;
function hideLabels(){tagPopup?.remove();tagPopup=null;}
function showLabels(e){
  hideLabels();
  const node=e.target.closest?.(".graph-node");
  const labels=node?.querySelector(".graph-all-tags");
  if(!labels)return;
  const box=node.getBoundingClientRect();
  tagPopup=document.createElement("div");
  tagPopup.className="graph-tag-popup";
  tagPopup.append(labels.firstElementChild.cloneNode(true));
  document.body.append(tagPopup);
  tagPopup.style.left=Math.max(6,Math.min(box.left,innerWidth-tagPopup.offsetWidth-8))+"px";
  tagPopup.style.top=(box.bottom+tagPopup.offsetHeight+6<innerHeight?box.bottom+4:Math.max(4,box.top-tagPopup.offsetHeight-4))+"px";
}
for(const event of ["pointerover","focusin"])document.addEventListener(event,showLabels);
for(const event of ["pointerout","focusout","wheel","click"])document.addEventListener(event,hideLabels);
document.addEventListener("keydown",e=>{if(e.key==="Escape")hideLabels();});
