import {$,api,newRequestKey,folderTrail,folderPath} from "./common.js";
import {defaultBackend,backends} from "./scene-preference.js";
import {openRaster} from "./scene-renderer.js";
import {connectTour,renderLocation,showRenderLocation} from "./scene-tour.js";
import {sceneStructure} from "./scene-structure.js";
import {assemblyTree} from "./scene-assemblies.js";
import {createSceneView} from "./scene-viewport.js";

import {previewLights,lampPosition,readLightFile} from "./scene-lights.js";
import {lightHandles} from "./scene-light-handles.js";
import {connectLightPanel} from "./scene-light-panel.js";
import {panelProgress} from "./scene-progress.js";

let lightPanel,restoreLightPanel=false;
const lampProgress=panelProgress($("#lamp-progress"),$("#lightSheet"),$("#viewport-progress"));
const rasterProgress=panelProgress($("#raster-progress"),$("#sheet"),$("#viewport-progress"));
const workbench={enterHit:id=>selectHit(id,true),previewLights,lampPosition,lightHandles,
  refresh:()=>lightPanel?.refresh(),placed:ok=>lightPanel?.placed(ok)};
function suspendLights(on){
  if(on){restoreLightPanel=!!lightPanel?.open;if(restoreLightPanel)lightPanel.show(false);}
  else if(restoreLightPanel){lightPanel.show(true);restoreLightPanel=false;}
}
const params=new URLSearchParams(location.search);
// Scene manifests keep the original IDs. Resolve their references within the same shared folder.
const sourcePrefix=params.get("asset")?.match(/^[a-f0-9]{64}~/)?.[0]||"";
const sourceFile=item=>"/api/v1/versions/"+encodeURIComponent(sourcePrefix+item.version)+"/files/"+item.ordinal+"?inline=1";
const vectors={
  position:["位置","m","位置（米）"],
  rotation:["旋转","°","旋转（度）"],
  scale:["缩放","×","缩放（倍率）"]
};
const instances=new Map(),tree=assemblyTree(instances),groups=tree.groups;
let scope=null;
const unavailable = new Set();
const omittedFiles = new Set();
const hidden=new Set(), folded=new Set(), history=[];
const surfaceDefault="lancove-surfaces.json";
const isSurfaceName=name=>typeof name==="string" && /^lancove-surfaces(?:-[a-zA-Z0-9_-]{1,80})?\.json$/.test(name);
let ground={mode:"original",width:4}, pendingDecal=false;
let lastState, libraryInfo, pickerKind="model", measuring=false;
const imageIds=new Map(),historyImages=[];
function snapshot(){
  return JSON.stringify({items:[...instances.values()],assemblies:[...groups.values()],ground,title:$("#title").value,omit:[...omittedFiles]},(key,value)=>{
    if(key!=="image" || typeof value!=="string")return value;
    if(!imageIds.has(value)){imageIds.set(value,historyImages.length);historyImages.push(value);}
    return imageIds.get(value);
  });
}
function checkbox(name,checked,partial,fn){
  const box=document.createElement("input");box.type="checkbox";box.checked=checked;box.indeterminate=partial;
  box.setAttribute("aria-label",name);box.onchange=()=>fn(box.checked);return box;
}
function isHidden(id){return hidden.has(id)||tree.ancestors(id).some(uid=>hidden.has(uid));}
function syncVisibility(){
  for(const id of instances.keys())view.show(id,!isHidden(id));
}
// Unmask an individual item without unintentionally revealing all its siblings.
function revealItem(id){
  for(const parent of tree.ancestors(id)){
    if(hidden.delete(parent)){
      for(const member of tree.children(parent))hidden.add(member.id);
    }
  }
  hidden.delete(id);
  // A group with every child hidden must be recoverable with one click.
  if(groups.has(id)&&tree.leaves(id).every(i=>isHidden(i.id)||unavailable.has(i.id))){
    for(const child of tree.descendants(id))hidden.delete(child.id);
  }
}
function visibility(items,visible,all=false){
  if(busy||!view)return;
  const before=[...hidden];
  if(all)hidden.clear();
  for(const item of items){
    if(visible)revealItem(item.id);else hidden.add(item.id);
  }
  syncVisibility();
  if(editable && !busy && (before.length!==hidden.size||before.some(id=>!hidden.has(id)))){
    refreshDirty();history.push({visibility:before});if(history.length>80)history.shift();buttons();
  }
  select(chosen);
}
function openScope(id){
  if(!groups.has(id)||busy)return;
  scope=id;folded.delete("group:"+id);select(null);
}
function leaveScope(){
  if(!scope||busy)return;
  const id=scope;scope=tree.parent.get(id);select(id);
}
$("#enter-group").onclick=()=>openScope(chosen);
$("#exit-scope").onclick=leaveScope;
$("#scene-root").onclick=()=>{scope=null;select(null);};
const pathBar=$("#assembly-path");
function revealLevel(){pathBar.scrollLeft=pathBar.scrollWidth;}
new ResizeObserver(revealLevel).observe(pathBar);
function showScope(){
  $("#scope-bar").hidden=!scope;
  $("#organize span").textContent=scope?"创建子组合":"创建组合";
  $("#add span").textContent=scope?"添加到组合":"添加到场景";
  const ids=scope?[...tree.ancestors(scope),scope]:[];
  pathBar.replaceChildren(...ids.map(id=>{
    const current=id===scope,crumb=document.createElement(current?"span":"button");
    crumb.title=groups.get(id).name;
    crumb.setAttribute("data-user-title","");
    if(current){
      crumb.setAttribute("aria-current","location");
      crumb.textContent=crumb.title;
    }else{
      const label=document.createElement("span");
      label.textContent=crumb.title;crumb.append(label);
      crumb.onclick=()=>openScope(id);
    }
    return crumb;
  }));
  revealLevel();
}
// Only explicit picks toggle selection. Refreshes after edits must keep the target.
function pickTarget(id){
  select(id===chosen?null:id);
}
function selectHit(id,enter=false){
  if(busy)return;
  if(id==null){if(chosen)select(null);return;}
  if(!instances.has(id))return;
  if(scope&&!tree.ancestors(id).includes(scope))scope=null;
  let target=tree.pick(id,scope);
  if(enter&&groups.has(target)){
    scope=target;target=tree.pick(id,scope);
  }
  const path=instances.get(id).systemPath||[];
  for(let i=1;i<=path.length;i++)folded.delete(JSON.stringify(path.slice(0,i)));
  for(const uid of tree.ancestors(target))folded.delete("group:"+uid);
  structure.reveal(target);
  if(enter)select(target);else pickTarget(target);
  if(!document.querySelector("main").classList.contains("panel-hidden"))
    $('#parts button[aria-current="true"]')?.scrollIntoView({block:"nearest"});
}
let originalManifest = {}, capacity=256;
let sceneAsset, opened, view, chosen, editable=false, busy=false, dirty=false, searchGeneration=0;
let requestKey=newRequestKey();
let pendingPayload;
function status(text,error=false){$("#status").textContent=text;$("#status").classList.toggle("error",error);}
function undoContext(){return {chosen,scope,hidden:[...hidden]};}
let initialLights,lightsChanged=false, initialHidden="[]";
const savedHidden=()=>[...hidden].filter(id=>tree.get(id)).sort();
function lightingSettings(){
  return {environment:$("#environment").value,strength:Number($("#envStrength").value),
    preset:document.querySelector("[name=light]:checked").value,background:$("#background").value,
    mainShadow:$("#shadows").checked};
}
function applyEnvironment(settings){
  $("#environment").value=settings.environment;
  $("#envStrength").value=settings.strength;
  $("#background").value=settings.background;
  for(const radio of document.querySelectorAll("[name=light]"))radio.checked=radio.value===settings.preset;
  changeEnvironment();
  view.background(settings.background);
  view.lighting(settings.preset);
  $("#shadows").checked=settings.mainShadow;
  view.shadows(settings.mainShadow);
}
const environmentSettings={get:lightingSettings,set:applyEnvironment};
$("#transfer-light").onclick=()=>{
  if(!view.lamps.entries.length){$("#light-file").click();return;}
  const data={format:"lancove.lighting/1",lancoveLights:view.lamps.entries,lancoveEnvironment:lightingSettings()};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  const link=document.createElement("a");
  link.href=url;link.download=($("#title").value.trim()||"场景")+".lighting.json";link.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
};
$("#light-file").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";
  if(!file||busy)return;
  try{
    if(file.size>128*1024)throw Error();
    const data=readLightFile(await file.text());
    if(busy)return;
    view.lamps.importRig(data.lancoveLights,data.lancoveEnvironment,environmentSettings);
    lightPanel.refresh();
  }catch{
    $("#light-error").textContent="无法载入。请选择览库导出的布光 JSON 文件。";
    $("#light-error").hidden=false;
  }
};
function lightSnapshot(entries){return JSON.stringify([entries,lightingSettings()]);}
function refreshDirty(){
  dirty=lastState!==initialState||lightsChanged||JSON.stringify(savedHidden())!==initialHidden;
  pendingPayload=null;requestKey=newRequestKey();
}
function updateLights(entries){
  if(!editable||!initialLights)return;
  lightsChanged=lightSnapshot(entries)!==initialLights;
  $("#light-state").textContent=lightsChanged?"布光未保存":"灯光随场景版本保存";
  refreshDirty();buttons();
}
function changed(before=undoContext()){const next=snapshot();if(lastState && next!==lastState){history.push({snapshot:lastState,...before});if(history.length>80)history.shift();}lastState=next;refreshDirty();buttons();}
function buttons(){
  $("#organize").hidden=!editable;$("#organize").disabled=busy||!instances.size;
  $("#undo").disabled=busy||!editable||!history.length;
  $("#save").disabled=!editable || busy || !instances.size || !$("#title").value.trim() || !dirty;
  $("#add").disabled=!editable || busy || instances.size>=capacity;
  $("#duplicate").disabled=busy || instances.size>=capacity;
}
function lock(value){
  $("#lightSheet").inert=value;$("#lighting").disabled=value||!lightPanel;$("#tour").inert=value;
  busy=value;$("#raster").disabled=value;$("#photo").disabled=value;
  $("#structure").inert=value;$("#assembly-tools").inert=value;$("#scope-bar").inert=value;
  $("#props").inert=value;$("#canvas").inert=value;$("#parts").inert=value;$("#title").disabled=value||!editable;
  $("#models").inert=value;$("#version").disabled=value;$("#attachments").inert=value;buttons();
}
const structure=sceneStructure({tree,instances,folded,unavailable,isHidden,visibility,
  choose:id=>{scope=tree.parent.get(id);pickTarget(id);}
});
for(const btn of document.querySelectorAll(".tools button, .view-options button.surface")){
  btn.title=btn.querySelector("span")?.textContent||btn.textContent.trim();
}
function list(){
  $("#empty").hidden=instances.size>0;
  const paths=new Set();
  for(const item of instances.values()){
    const path=item.systemPath||[];
    for(let i=1;i<=path.length;i++)paths.add(path.slice(0,i).join(" / "));
  }
  $("#systems").replaceChildren(...[...paths].sort().map(path=>new Option(path,path)));
  structure.render(chosen);
  $("#reveal-scene").hidden=!instances.size||![...instances.keys()].every(isHidden);
}
function fillVectors(item){
  for(const key of Object.keys(vectors)){
    item[key]?.forEach((value,i)=>{
      const field=$("#"+key+i);
      field.value=Math.abs(value)<1e-12 ? 0 : Number(value.toPrecision(8));
      field.title=field.value;
    });
  }
}
// Tabs keep the selected item in view. Only the property area scrolls.
const propTabs=Array.from(document.querySelectorAll(".prop-tabs [role=tab]"));
function showPropertyTab(active){
  if(pendingDecal){
    cancelDecal();
    select(chosen);
  }
  for(const tab of propTabs){
    const current=active===tab;
    tab.setAttribute("aria-selected",String(current));
    tab.tabIndex=current?0:-1;
    document.getElementById(tab.getAttribute("aria-controls")).hidden=!current;
  }
  $("#source").hidden=!groups.has(chosen)&&active!==$("#tab-info");
  $("#property-scroll").scrollTop=0;
}
for(const tab of propTabs){
  tab.onclick=()=>showPropertyTab(tab);
  tab.onkeydown=e=>{
    const tabs=propTabs.filter(t=>!t.hidden);
    const index=tabs.indexOf(tab);
    const next={Home:0,End:tabs.length-1,ArrowLeft:(index+tabs.length-1)%tabs.length,ArrowRight:(index+1)%tabs.length}[e.key];
    if(next==null)return;
    e.preventDefault();tabs[next].focus();showPropertyTab(tabs[next]);
  };
}
function select(id){
  if(!groups.has(scope))scope=null;
  const item=tree.get(id),assembly=groups.get(id);
  const selectionChanged=chosen!==item?.id;
  chosen=item?.id;
  const members=assembly?tree.descendants(id):[];
  const blocked=!!item?.locked||members.some(i=>i.locked||unavailable.has(i.id));
  if(assembly&&transformMode==="scale")setMode("translate");
  $("[data-mode=scale]").disabled=!!assembly;
  view.select(chosen,editable&&!blocked?chosen:null,assembly?{root:item,items:members}:null);
  list();
  showScope();
  $("#assembly-tools").hidden=!assembly;
  $("#assembly-note").hidden=!assembly;
  $("#focus-selected").disabled=!item||!tree.leaves(id).some(i=>!isHidden(i.id)&&!unavailable.has(i.id));
  $("#props").hidden=!item;
  cancelDecal();
  if(!item)return;
  $("#name-label").textContent=assembly?"组合名称":"实例名称";
  $("#tab-decals").hidden=!editable;
  if(selectionChanged||assembly)showPropertyTab($("#tab-pose"));
  $("#props").classList.toggle("assembly-props",!!assembly);
  $("#properties-title").textContent=assembly?"组合属性":"部件属性";
  $("#ungroup").hidden=!editable||!assembly;
  $("#name").value=item.name;
  document.querySelectorAll("#vectors input").forEach(box=>box.readOnly=!editable||blocked);
  fillVectors(item);
  if(assembly){
    $("#assembly-note").textContent=blocked?"包含锁定或未加载的部件，暂不能移动":editable?"移动和旋转会带动整个组合":"进入组合后可查看各个部件";
    $("#source").replaceChildren();
    if(item.sourceScene)showSource(item.sourceScene);
    return;
  }
  $("#placement-tools").hidden=!editable;
  $("#placement-tools").inert=!!item.locked;
  $("#land").disabled=unavailable.has(id);
  const noSurface=item.locked||unavailable.has(id)||isHidden(id);
  $("#decal-editor").inert=!!noSurface;
  $("#decal-hint").hidden=!noSurface;
  $("#decal-hint").textContent=item.locked?"解锁变换后可添加贴花":unavailable.has(id)?"未加载":"显示部件后可添加贴花";
  showDecals(item);
  $("#fixed").checked=!!item.locked;$("#fixed").disabled=!editable;
  $("#system-path").value=(item.systemPath||[]).join(" / ");
  $("#system-path").readOnly=!editable;
  const link=document.createElement("a");
  link.href="/library/#/a/"+encodeURIComponent(sourcePrefix+item.asset)+"?v="+encodeURIComponent(sourcePrefix+item.version)+"&f="+item.ordinal;
  link.textContent="查看引用的模型版本 ↗";
  $("#source").replaceChildren(link);
  if(item.sourceScene)showSource(item.sourceScene);
}
function showSource(source){
  if(!source.asset||!source.version)return;
  const system=document.createElement("a");system.href="/library/#/a/"+encodeURIComponent(sourcePrefix+source.asset)+"?v="+encodeURIComponent(sourcePrefix+source.version);
  system.textContent="查看系统来源版本 ↗";
  $("#source").append(system);
}
function makeFields(){
  for(const [key,[name,unit,title]] of Object.entries(vectors)){
    const heading=document.createElement("div"),caption=document.createElement("span"),suffix=document.createElement("small");
    caption.textContent=name;suffix.textContent=unit;heading.append(caption,suffix);
    const group=document.createElement("div");group.className="vector";
    group.append(heading);
    for(const [i,axis] of ["X","Y","Z"].entries()){
      const box=document.createElement("input");box.type="number";box.step="any";box.id=key+i;
      box.readOnly=!editable;box.setAttribute("aria-label",title+" "+axis);
      box.onchange=()=>{
        const item=tree.get(chosen),value=box.valueAsNumber;
        if(!item||box.readOnly||busy)return;
        if(!Number.isFinite(value)||Math.abs(value)>1e9||(key==="scale"&&value<=0)){
          status("请输入有效数值，缩放必须大于零。",true);fillVectors(item);return;
        }
        box.title=box.value;
        if(groups.has(chosen)){
          const pose={position:[...item.position],rotation:[...item.rotation]};
          pose[key][i]=value;transformChanged(chosen,pose);return;
        }
        if(key==="scale" && $("#scale-mode").value==="uniform"){
          const next=item.scale.map(n=>n*value/item.scale[i]);
          if(next.some(n=>!Number.isFinite(n)||n<=0||n>1e9)){fillVectors(item);return;}
          item.scale=next;fillVectors(item);
        }else item[key][i]=value;view.apply(item);changed();
      };
      group.append(box);
    }
    if(key==="scale")group.classList.add("scale-field");
    $("#vectors").append(group);
  }
}
async function insert(item,land=false){
  lock(true);
  try{
    await view.add(item);
    if(land){item.position[1]+=view.floorOffset(item.id)??0;view.apply(item);}
    instances.set(item.id,item);tree.append(item.id,scope);syncVisibility();structure.reveal(item.id);select(item.id);view.fit();changed();
    $("#picker").close();status("已添加 "+item.name);
  }catch(e){$("#picker").close();status("添加失败："+e.message,true);}
  finally{lock(false);}
}
async function loadModels(){
  const generation=++searchGeneration, target=$("#models");
  const q=$("#query").value.trim();
  target.textContent="正在读取…";
  try{
    const scenes=pickerKind==="scene",folder=$("#picker-folder").value;
    let offset=0;
    const choices=[];
    do{
      const page=await api("/assets?"+new URLSearchParams({...(scenes?{kind:"scene"}:{extension:"glb"}),...(folder?{folder}:{}),q,limit:"100",offset}));
      if(generation!==searchGeneration)return;
      choices.push(...page.items);offset+=page.items.length;
      if(!page.items.length || offset>=page.total)break;
    }while(true);
    target.replaceChildren();
    const groups=new Map();
    function container(id){
      let parent=target;
      for(const group of folderTrail(libraryInfo,id)){
        if(!groups.has(group.id)){
          const node=document.createElement("details"),label=document.createElement("summary");
          label.translate=false;label.textContent=group.name;node.open=!!q||!!folder||choices.length<=30;node.append(label);parent.append(node);groups.set(group.id,node);
        }
        parent=groups.get(group.id);
      }
      return parent;
    }
    for(const a of choices){
      const row=document.createElement("div");row.className="choice";
      const head=document.createElement("div");head.className="row";
      const name=document.createElement("strong");name.translate=false;name.textContent=a.name;
      const choose=document.createElement("button");choose.textContent="选择版本";
      head.append(name,choose);row.append(head);container(a.folder).append(row);
      choose.onclick=async()=>{
        choose.disabled=true;
        try{
          const detail=await api("/assets/"+a.id);
          const files=detail.versions.flatMap(v=>v.files.filter(f=>scenes?f.ordinal===0:f.name.toLowerCase().endsWith(".glb")).map(f=>({v,f})));
          if(!files.length)throw Error("没有库内 GLB 原文件。");
          const select=document.createElement("select");select.setAttribute("aria-label","模型版本与文件");
          files.forEach(({v,f},i)=>{const option=new Option("V"+v.num+" · "+f.name,String(i));option.translate=false;select.add(option);});
          const add=document.createElement("button");add.textContent=scenes?"作为组合加入":"放入场景";
          const bar=document.createElement("div");bar.className="row";bar.append(select,add);row.append(bar);choose.hidden=true;
          add.onclick=()=>{
            const {v,f}=files[Number(select.value)];
            if(scenes){addSystem(a,v);return;}
            insert({id:newRequestKey(),asset:a.id,version:v.id,ordinal:f.ordinal,name:a.name,
              position:[0,0,0],rotation:[0,0,0],scale:[1,1,1]},$("#land-new").checked);
          };
        }catch(e){choose.disabled=false;status(e.message,true);$("#picker").close();}
      };
    }
    if(!choices.length)target.textContent=scenes?"没有匹配的场景。":"没有匹配的 GLB 模型。";
  }catch(e){if(generation===searchGeneration)target.textContent=e.message;}
}
async function addSystem(asset,version){
  if(busy)return;
  lock(true);const staged=[];
  try{
    const response=await fetch("/api/v1/versions/"+version.id+"/files/0");
    if(!response.ok)throw Error("无法读取此版本");
    const data=await response.json();
    await readSurfaces(data,version);
    if(!Array.isArray(data.instances)||!data.instances.length||data.instances.length+instances.size>capacity)
      throw Error("系统为空，或超出场景容量");
    const original=new Map(data.instances.map(i=>[i.id,i]));
    if(original.size!==data.instances.length)throw Error("部件标识重复");
    assemblyTree(original).reset(data.assemblies);
    const remap=new Map([...data.instances,...(data.assemblies||[])].map(i=>[i.id,newRequestKey()]));
    const sourceScene={asset:asset.id,version:version.id};
    const base=asset.name.slice(0,118)+" V"+version.num,used=new Set(tree.children(scope).map(i=>i.name));
    let title=base;for(let n=2;used.has(title);n++)title=base+" ("+n+")";
    const nested=(data.assemblies||[]).map(g=>({...g,id:remap.get(g.id),members:g.members.map(id=>remap.get(id))}));
    const nestedIds=new Set(nested.flatMap(g=>g.members));
    const newItems=data.instances.map(part=>({...part,id:remap.get(part.id),sourceScene:part.sourceScene||sourceScene}));
    const members=[...nested,...newItems].map(i=>i.id).filter(id=>!nestedIds.has(id));
    const root={id:newRequestKey(),name:title,rotation:[0,0,0],members,sourceScene};
    const rows=[...groups.values()].map(g=>g.id===scope?{...g,members:[...g.members,root.id]}:g);
    rows.push(...nested,root);
    root.position=[0,0,0];
    const combined=new Map(instances);
    for(const item of newItems)combined.set(item.id,item);
    assemblyTree(combined).reset(rows);
    for(const item of newItems){await view.add(item);staged.push(item);}
    root.position=view.assemblyCenter(newItems);
    staged.forEach(i=>instances.set(i.id,i));tree.reset(rows);
    for(const id of data.lancoveHidden||[])if(remap.has(id))hidden.add(remap.get(id));
    folded.add("group:"+root.id);syncVisibility();structure.reveal(root.id);select(root.id);changed();view.fit();
    status("已加入组合 "+title+"，共 "+staged.length+" 个部件");$("#picker").close();
  }catch(e){staged.forEach(i=>view.remove(i.id));select(chosen);status("添加失败："+e.message,true);$("#picker").close();}
  finally{lock(false);}
}
for(const tab of document.querySelectorAll("[data-library]"))tab.onclick=()=>{
  pickerKind=tab.dataset.library;for(const other of document.querySelectorAll("[data-library]"))other.setAttribute("aria-pressed",String(other===tab));
  $("#land-new-row").hidden=pickerKind!=="model";
  $("#query").placeholder=pickerKind==="scene"?"搜索场景名称":"搜索模型名称";loadModels();
};
$("#picker-folder").onchange=loadModels;
$("#fixed").onchange=e=>{const item=instances.get(chosen);item.locked=e.target.checked;select(chosen);changed();};
function settings(open){
  $("#sheet").hidden=!open;
  $("#settings").setAttribute("aria-expanded",String(open));
  view?.observe(open?stats=>{
    $("#gpu").textContent=stats.calls+" 次绘制 · "+stats.triangles.toLocaleString()+" 个三角面";
    $("#gpu").dataset.frame=stats.frame;
    $("#preview-pixels").textContent="当前视口 "+stats.width+" × "+stats.height+" px";
  }:null);
}
$("#settings").onclick=()=>settings($("#sheet").hidden);
document.addEventListener("pointerdown",e=>{
  if(!$("#sheet").hidden && !e.target.closest(".anchor,#lc-select-popup,#lightSheet,#lightPreview,#lighting,#placeHint,.lamp-handles"))settings(false);
});
function photoMode(on){
  if(!view)return;
  settings(false);
  suspendLights(on);
  document.body.classList.toggle("photo",on);
  $("#photo").setAttribute("aria-pressed",String(on));
  $("#photo").title=$("#photo span").textContent=on?"退出照片模式":"照片模式";
  $("#take-photo").hidden=!on;
  if(on)cancelDecal();
  view.photo(on);view.showGrid(!on && $("#grid").checked);
  if(!on)select(chosen);
  $("#photo").focus({preventScroll:true});
}
$("#photo").onclick=()=>photoMode(!document.body.classList.contains("photo"));
document.addEventListener("keydown",e=>{
  if(e.key!=="Escape"||document.querySelector("dialog[open]"))return;
  if(document.body.classList.contains("photo"))photoMode(false);
  else if(!$("#sheet").hidden){e.preventDefault();settings(false);$("#settings").focus();}
  else if(!pendingDecal&&!lightPanel?.open&&!document.body.classList.contains("route-mode")){
    if(measuring)measureMode(false);
    else if(scope)leaveScope();
    else if(chosen&&!busy)select(null);
  }
});
$("#grid").onchange=e=>view?.showGrid(e.target.checked);
const groupMembers=()=>[...document.querySelectorAll("#group-members input")];
let rigid=true;
function groupSelection(){
  const boxes=groupMembers(),count=boxes.filter(b=>b.checked).length;
  $("#apply-group").disabled=count<(rigid?2:1);
  $("#group-count").textContent=rigid?"本层 "+boxes.length+" 项，已选 "+count+" 项":"共 "+boxes.length+" 个部件，已选 "+count+" 个";
  $("#group-all").checked=!!count&&count===boxes.length;
  $("#group-all").indeterminate=count>0 && count<boxes.length;
}
function configureGroup(mode){
  rigid=mode;
  $("#rigid-kind").setAttribute("aria-pressed",String(mode));
  $("#path-kind").setAttribute("aria-pressed",String(!mode));
  $("#organizer-title").textContent=mode?"组合部件":"按系统分类";
  $("#group-label").textContent=mode?"组合名称":"系统路径";
  $("#group-help").textContent=mode?"选择同一层的至少两项，一起移动和旋转。已有组合按一项计算。":"用 / 分层整理部件，不改变移动范围。";
  $("#apply-group").textContent=mode?"创建组合":"归入系统";
  const input=$("#group-path");
  input.setCustomValidity("");input.maxLength=mode?140:2300;
  input.placeholder=mode?"例如：灌装旋盖主机":"例如：吹瓶系统 / 回转工位";
  if(mode)input.removeAttribute("list");else input.setAttribute("list","systems");
  input.value=mode?"":(instances.get(chosen)?.systemPath||[]).join(" / ");
  const fragment=document.createDocumentFragment();
  const choices=mode?tree.children(scope):[...instances.values()];
  const repeated=new Map();
  for(const item of choices){
    if(groups.has(item.id))continue;
    const key=JSON.stringify([item.asset,item.version,item.ordinal,item.name]);
    if(!repeated.has(key))repeated.set(key,[]);
    repeated.get(key).push(item);
  }
  const lists=new Map();
  for(const item of choices){
    const label=document.createElement("label"),box=checkbox(item.name,item.id===chosen,false,groupSelection);
    const name=document.createElement("span");name.translate=false;name.textContent=item.name;
    box.value=item.id;label.append(box,name);
    if(groups.has(item.id)){
      const count=document.createElement("small");count.textContent=tree.leaves(item.id).length;
      label.append(count);
    }
    const key=JSON.stringify([item.asset,item.version,item.ordinal,item.name]);
    const batch=repeated.get(key);
    if(batch?.length>2){
      if(!lists.has(key)){
        const details=document.createElement("details"),heading=document.createElement("summary"),count=document.createElement("small");
        heading.translate=false;heading.textContent=item.name;count.textContent="× "+batch.length;
        heading.append(count);details.append(heading);fragment.append(details);lists.set(key,details);
      }
      const section=lists.get(key);
      if(box.checked)section.open=true;
      name.textContent=String(batch.indexOf(item)+1).padStart(2,"0")+"　"+item.name;
      box.setAttribute("aria-label",name.textContent);section.append(label);
    }else fragment.append(label);
  }
  $("#group-members").replaceChildren(fragment);groupSelection();
}
$("#organize").onclick=()=>{configureGroup(true);$("#organizer").showModal();$("#group-path").focus();};
$("#rigid-kind").onclick=()=>{if(!rigid)configureGroup(true);};
$("#path-kind").onclick=()=>{if(rigid)configureGroup(false);};
$("#group-all").onchange=e=>{for(const box of groupMembers())box.checked=e.target.checked;groupSelection();};
$("#group-cancel").onclick=$("#cancel-group").onclick=()=>$("#organizer").close();
$("#group-path").oninput=e=>e.target.setCustomValidity("");
$("#group-form").onsubmit=e=>{
  e.preventDefault();
  if(!editable||busy)return;
  const input=$("#group-path"),name=input.value.trim();
  const members=groupMembers().filter(box=>box.checked).map(box=>box.value);
  try{
    if(rigid){
      if(!name||name.length>140)throw Error("请输入组合名称，最多 140 字");
      if(members.length<2)throw Error("请至少选择两项");
      const group={id:newRequestKey(),name,members,rotation:[0,0,0],
        position:view.assemblyCenter(members.flatMap(id=>tree.leaves(id)))};
      tree.combine(group);
      structure.reveal(group.id);select(group.id);
      $("#parts button[aria-current=true]")?.scrollIntoView({block:"nearest"});
    }else{
      const path=name.split("/").map(s=>s.trim()).filter(Boolean);
      if(!path.length||path.length>16||path.some(s=>s.length>140))throw Error("请填写系统名称，最多 16 层，每层最多 140 字。");
      for(const id of members)instances.get(id).systemPath=[...path];
      select(chosen);
    }
    changed();$("#organizer").close();
  }catch(error){input.setCustomValidity(error.message);input.reportValidity();}
};
$("#ungroup").onclick=()=>{
  if(!editable||busy||!groups.has(chosen))return;
  const group=groups.get(chosen),before=undoContext();
  if(hidden.delete(chosen))for(const id of group.members)hidden.add(id);
  tree.dissolve(chosen);syncVisibility();select(null);changed(before);
};
$("#system-path").onchange=()=>{
  const path=$("#system-path").value.split("/").map(s=>s.trim()).filter(Boolean);
  if(path.length>16||path.some(s=>s.length>140)){status("最多 16 层，每层最多 140 字。",true);select(chosen);return;}
  instances.get(chosen).systemPath=path;select(chosen);changed();
};
$("#scale-mode").onchange=e=>view.uniform(e.target.value==="uniform");
$("#panel").onclick=e=>{
  const button=e.currentTarget,focused=document.activeElement===button;
  const collapsed=document.querySelector("main").classList.toggle("panel-hidden");
  $(collapsed?"#panel-dock":".structure-heading").prepend(button);
  button.setAttribute("aria-expanded",String(!collapsed));
  if(focused)button.focus({preventScroll:true});
  const label=collapsed?"打开场景面板":"收起场景面板";
  button.title=label;button.setAttribute("aria-label",label);
  $("#panel use").setAttribute("href","/library-ui/vendor/scene-icons.svg#panel-right-"+(collapsed?"open":"close"));
};
$("#focus-selected").onclick=()=>view?.focusSelected();
function changeEnvironment(){
  const value=Number($("#envStrength").value),mode=$("#environment").value;
  $("#envReadout").textContent=value+"%";$("#background").disabled=mode!=="original";
  view?.environment(mode,value);
}
$("#environment").onchange=$("#envStrength").oninput=changeEnvironment;
$("#background").oninput=e=>view?.background(e.target.value);
$("#shadows").onchange=e=>view?.shadows(e.target.checked);
for(const preset of document.querySelectorAll("[name=light]"))preset.onchange=()=>view?.lighting(preset.value);
for(const control of document.querySelectorAll("#environment,#envStrength,#background,#shadows,[name=light]")){
  control.addEventListener("input",()=>{if(view)updateLights(view.lamps.entries);});
}
let transformMode="translate";
function measureMode(on){
  if(!view)return;
  measuring=on;$("#measure").setAttribute("aria-pressed",String(measuring));
  const caption=document.querySelector(".caption");
  caption.classList.toggle("measuring",measuring);
  for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(!measuring && b.dataset.mode===transformMode));
  $("#scale-mode").hidden=measuring || transformMode!=="scale";
  caption.textContent=measuring?"依次点击两个模型表面":"指向设备滚轮缩放 · 按住右键 + W/S 前进后退";
  view.measure(measuring?text=>caption.textContent=text:null);select(chosen);
}
$("#measure").onclick=()=>measureMode(!measuring);
$("#undo").onclick=async()=>{
  if(busy||!history.length)return;
  const previous=history.pop();
  if(previous.visibility){
    hidden.clear();for(const id of previous.visibility)if(tree.get(id))hidden.add(id);
    syncVisibility();refreshDirty();
    select(chosen);buttons();return;
  }
  const state=JSON.parse(previous.snapshot,(key,value)=>key==="image" && Number.isInteger(value)?historyImages[value]:value);lock(true);
  try{
    const keep=new Set(state.items.map(i=>i.id));
    for(const id of instances.keys())if(!keep.has(id)){view.remove(id);unavailable.delete(id);hidden.delete(id);}
    for(const item of state.items){
      if(!instances.has(item.id)){try{await view.add(item);}catch{unavailable.add(item.id);}}
      else view.apply(item);
    }
    instances.clear();for(const item of state.items)instances.set(item.id,item);
    tree.reset(state.assemblies);scope=previous.scope;
    hidden.clear();for(const id of previous.hidden)if(tree.get(id))hidden.add(id);
    syncVisibility();
    omittedFiles.clear();state.omit.forEach(i=>omittedFiles.add(i));
    document.querySelectorAll("#attachment-list input").forEach(box=>box.checked=!omittedFiles.has(Number(box.dataset.ordinal)));
    ground=state.ground||{mode:"original",width:4};await view.setFloor(ground);groundControls();
    $("#title").value=state.title;$("#scene-name").translate=!state.title;$("#scene-name").textContent=state.title||"新建场景";lastState=previous.snapshot;refreshDirty();
    select(previous.chosen);
    $("#missing").hidden=!unavailable.size;status("已撤销上一步");
  }finally{lock(false);}
};
let initialState;
async function readSurfaces(data,version){
  if(!isSurfaceName(data.surfaceFile))return;
  const surfaceName=data.surfaceFile;
  const file=version.files.find(f=>f.name===surfaceName);
  if(!file)throw Error("场景的地面与贴花附件缺失");
  const response=await fetch("/api/v1/versions/"+version.id+"/files/"+file.ordinal);
  if(!response.ok)throw Error("无法读取地面与贴花附件");
  const surfaces=await response.json();
  for(const item of data.instances)if(Array.isArray(surfaces.marks?.[item.id]))item.decals=surfaces.marks[item.id];
  return surfaces;
}
function groundControls(){
  const mode=$("#ground-mode");mode.querySelector('[value="image"]').disabled=!ground.image;
  mode.value=ground.mode;$("#ground-scale-row").hidden=ground.mode!=="image";$("#ground-scale").value=ground.width||4;
}
let changeFloorId=0;
async function setGround(next){
  if(!view || busy)return;
  const id=++changeFloorId;await view.setFloor(next);if(id!==changeFloorId)return;
  ground=next;groundControls();if(editable)changed();
}
async function imageSurface(file,longSide){
  if(!file || !["image/jpeg","image/png","image/webp"].includes(file.type))throw Error("请选择 PNG、JPG 或 WebP 图片");
  const bitmap=await createImageBitmap(file);
  try{
    const scale=Math.min(1,longSide/Math.max(bitmap.width,bitmap.height)),canvas=document.createElement("canvas");
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));
    canvas.getContext("2d").drawImage(bitmap,0,0,canvas.width,canvas.height);
    return {image:canvas.toDataURL("image/webp",.88),aspect:canvas.width/canvas.height};
  }finally{bitmap.close();}
}
$("#preview-size").onchange=e=>view?.previewSize(Number(e.target.value));
$("#ground-mode").onchange=e=>setGround({...ground,mode:e.target.value}).catch(e=>status(e.message,true));
$("#ground-scale").onchange=e=>{if(e.target.reportValidity())setGround({...ground,width:Number(e.target.value)||4});};
$("#ground-image").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";if(!file)return;
  try{await setGround({...ground,...await imageSurface(file,2048),mode:"image"});}catch(error){status(error.message,true);}
};
const snapValue=()=>Number($("#snap input:checked").value);
$("#snap").onchange=()=>view.snap(snapValue());
$("#land").onclick=()=>{
  const item=instances.get(chosen),offset=view.floorOffset(chosen);
  if(!item || item.locked || offset==null)return;
  item.position[1]+=offset;view.apply(item);fillVectors(item);changed();
};
$("#text-mode").onchange=$("#image-mode").onchange=()=>{
  const image=$("#image-mode").checked;
  $("#decal-copy").hidden=$("#place-text").hidden=image;
  $("#place-image").hidden=!image;
};
function decalPlacement(active){
  pendingDecal=active;
  $("#decal-editor").hidden=active;
  $("#decal-pending").hidden=!active;
  $("#canvas").classList.toggle("placing",active);
}
function cancelDecal(){
  if(!pendingDecal)return;
  view.pickDecal(null,null);decalPlacement(false);status("");
}
function showDecals(item){
  const list=$("#decal-list");list.replaceChildren();
  for(const [index,mark] of (item.decals||[]).entries()){
    const row=document.createElement("div"),name=document.createElement("span"),remove=document.createElement("button");
    row.className="row";name.translate=false;name.textContent=mark.name;remove.textContent="移除";remove.setAttribute("aria-label","移除 "+mark.name);
    remove.disabled=!!item.locked||!editable;
    remove.onclick=()=>{item.decals=item.decals.filter((_,i)=>i!==index);view.apply(item);showDecals(item);changed();};
    row.append(name,remove);list.append(row);
  }
}
function placeMark(item,source,name){
  if(!item||item!==instances.get(chosen)||item.locked||isHidden(chosen)||busy||!editable||$("#decals").hidden)return;
  const width=$("#decal-width");if(!width.reportValidity())return;
  decalPlacement(true);
  if(innerWidth<=720&&$("#panel").getAttribute("aria-expanded")==="true")$("#panel").click();
  status("点击所选部件的平面放置贴花，Esc 取消");
  view.pickDecal(item.id,{...source,name,width:width.valueAsNumber},mark=>{
    cancelDecal();item.decals=[...(item.decals||[]),mark];view.apply(item);select(item.id);changed();
  });
}
$("#place-text").onclick=()=>{
  const field=$("#decal-text"),text=field.value.trim();
  if(!text){field.value="";field.reportValidity();return;}
  const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
  ctx.font="bold 60px sans-serif";canvas.width=Math.ceil(ctx.measureText(text).width)+24;canvas.height=88;
  ctx.font="bold 60px sans-serif";ctx.textBaseline="middle";ctx.fillStyle="white";ctx.fillRect(0,0,canvas.width,88);ctx.fillStyle="#14171c";ctx.fillText(text,12,44);
  placeMark(instances.get(chosen),{image:canvas.toDataURL("image/png"),aspect:canvas.width/88},text);
};
$("#decal-file").onclick=e=>{if(!$("#decal-width").reportValidity())e.preventDefault();};
$("#decal-file").onchange=async e=>{
  const item=instances.get(chosen),file=e.target.files[0];e.target.value="";if(!file)return;
  try{
    const surface=await imageSurface(file,1024);
    if($("#image-mode").checked)placeMark(item,surface,file.name);
  }catch(error){status(error.message,true);}
};
$("#cancel-decal").onclick=()=>{cancelDecal();select(chosen);};
document.addEventListener("keydown",e=>{if(e.key==="Escape" && pendingDecal){cancelDecal();select(chosen);}});
document.addEventListener("keydown",e=>{if(!lightPanel?.open&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"&&!e.shiftKey&&!e.target.matches("input,textarea")){
  e.preventDefault();$("#undo").click();
}});
let destination;
function navigate(url){
  if(busy)return;
  if(dirty){destination=url;$("#leave").showModal();}
  else location.assign(url);
}
function editorUrl(asset,version){
  const url=new URL(location.pathname,location.origin);
  url.searchParams.set("asset",asset);url.searchParams.set("version",version);
  return url.href;
}
$("#back").onclick=e=>{e.preventDefault();navigate(e.currentTarget.href);};
$("#stay").onclick=()=>$("#leave").close();
$("#discard").onclick=()=>{dirty=false;location.assign(destination);};
$("#close-versions").onclick=()=>$("#versions").close();
$("#version").onclick=()=>{
  if(!sceneAsset || busy)return;
  const rows=sceneAsset.versions.map(version=>{
    const b=document.createElement("button");
    b.textContent="V"+version.num+(version.id===opened.id?" · 正在查看":"")+(version.note?"　"+version.note:"");
    if(version.id===opened.id)b.setAttribute("aria-current","true");
    b.onclick=()=>{
      $("#versions").close();
      if(version.id!==opened.id)navigate(editorUrl(sceneAsset.id,version.id));
    };
    return b;
  });
  $("#version-list").replaceChildren(...rows);$("#versions").showModal();
};
$("#query").oninput=loadModels;
$("#close").onclick=()=>$("#picker").close();
$("#add").onclick=()=>{$("#query").value="";$("#picker-folder").value="";$("#picker").showModal();document.querySelector("[data-library=model]").click();};
$("#title").oninput=()=>{$("#scene-name").translate=!$("#title").value.trim();$("#scene-name").textContent=$("#title").value.trim()||"新建场景";changed();};
$("#name").onchange=()=>{
  const item=tree.get(chosen), name=$("#name").value.trim();
  if(!name){$("#name").value=item.name;return;}
  item.name=name;select(chosen);changed();
};
$("#reveal-scene").onclick=()=>{visibility([],true,true);view.fit();};
$("#fit").onclick=()=>view?.fit();
function setMode(mode){
  if(!view)return;
  transformMode=mode;if(measuring)measureMode(false);
  view.mode(mode);$("#scale-mode").hidden=mode!=="scale";
  for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(b.dataset.mode===mode));
}
for(const button of document.querySelectorAll("[data-mode]"))button.onclick=()=>setMode(button.dataset.mode);
$("#duplicate").onclick=()=>{
  const item=instances.get(chosen);
  insert({...item,id:newRequestKey(),name:item.name.slice(0,135)+" 副本",position:[...item.position],rotation:[...item.rotation],scale:[...item.scale]});
};
$("#remove").onclick=()=>{
  const before=undoContext();
  tree.detach(chosen);hidden.delete(chosen);view.remove(chosen);unavailable.delete(chosen);instances.delete(chosen);$("#missing").hidden=!unavailable.size;$("#missing").textContent=unavailable.size+" 个部件未加载。保存时保留原引用。";select(null);changed(before);
};
window.addEventListener("beforeunload", e=>{if(dirty){e.preventDefault();e.returnValue="";}});
$("#save").onclick=async()=>{
  if(busy || !editable)return;
  lock(true);status("正在保存…");
  try{
    if(!pendingPayload) pendingPayload=await preparePayload();
    const asset=await api(sceneAsset?"/assets/"+sceneAsset.id+"/versions":"/assets","POST",pendingPayload,requestKey);
    dirty=false;location.assign(editorUrl(asset.id,asset.versions[0].id));
  }catch(e){status(e.message,true);lock(false);}
};
async function preparePayload(){
    const payload=new FormData();
    const meta=sceneAsset?{rev:sceneAsset.rev,scene_base:opened.id,omit_files:[...omittedFiles],note:"基于 V"+opened.num+" 的编排"}:
      {kind:"scene",name:$("#title").value.trim(),folder:params.get("folder")||null};
    payload.append("meta",JSON.stringify(meta));
    const marks=Object.fromEntries([...instances.values()].filter(i=>i.decals?.length).map(i=>[i.id,i.decals]));
    let surfaceName=isSurfaceName(originalManifest.surfaceFile)?originalManifest.surfaceFile:surfaceDefault;
    const names=new Set(opened?.files.map(f=>f.name.toLowerCase())||[]);
    if(!isSurfaceName(originalManifest.surfaceFile))while(names.has(surfaceName))surfaceName="lancove-surfaces-"+newRequestKey()+".json";
    const hasSurfaces=ground.mode!=="original" || Object.keys(marks).length>0;
    const manifest={...originalManifest,format:"asset-team.scene/1",instances:[...instances.values()].map(({decals,...item})=>item)};
    const suppressed=savedHidden();
    if(suppressed.length)manifest.lancoveHidden=suppressed;else delete manifest.lancoveHidden;
    manifest.lancoveEnvironment=lightingSettings();
    if(view.lamps.entries.length)manifest.lancoveLights=view.lamps.entries;
    else delete manifest.lancoveLights;
    if(groups.size)manifest.assemblies=[...groups.values()];else delete manifest.assemblies;
    if(hasSurfaces)manifest.surfaceFile=surfaceName;else delete manifest.surfaceFile;
    if(!hasSurfaces && originalManifest.surfaceFile===surfaceName){
      const prior=opened.files.find(f=>f.name===surfaceName);
      if(prior){meta.omit_files=[...new Set([...meta.omit_files,prior.ordinal])];payload.set("meta",JSON.stringify(meta));}
    }
    payload.append("files",new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"}),"scene.json");
    let cover=null;
    if(!unavailable.size || !opened){
      const restore=view.lamps.savedLook();
      try{cover=await view.cover();}finally{restore();}
    }
    if(cover)payload.append("files",cover,"cover.png");
    if(hasSurfaces)payload.append("files",new Blob([JSON.stringify({ground,marks})],{type:"application/json"}),surfaceName);
    return payload;
}
function updateRasterLabel(pipeline){
  if(pipeline.renderer)showRenderLocation($("#compute-location"),renderLocation(pipeline.renderer,pipeline.kind==="gpu"));
  $("#active-raster").textContent=pipeline.notice||("当前使用 "+backends[pipeline.kind]);
}
function transformChanged(id,transform){
  const item=tree.get(id);
  if(!item||!editable||item.locked||busy)return;
  const keys=groups.has(id)?["position","rotation"]:Object.keys(transform);
  if(keys.every(k=>transform[k].every((n,i)=>Math.abs(item[k][i]-n)<1e-9)))return;
  if(groups.has(id)){
    const members=tree.descendants(id);
    if(members.some(i=>i.locked||unavailable.has(i.id)))return;
    view.poseAssembly(item,members,transform);
  }else Object.assign(item,transform);
  fillVectors(item);changed();
}
async function createLayer(preference,deferFirstFrame=false){
  const pipeline=await openRaster(preference==="default"?defaultBackend():preference);
  const layer=document.createElement("div");layer.className="scene-layer";layer.style.visibility="hidden";$("#canvas").append(layer);
  try{return {pipeline,layer,next:createSceneView(layer,id=>selectHit(id),transformChanged,sourceFile,{...pipeline,workbench,deferFirstFrame,
    onLights:entries=>{if(layer===currentLayer)updateLights(entries);},
    lightingProgress:(...args)=>{if(layer===currentLayer)lampProgress(...args);}
  })};}
  catch(error){layer.remove();pipeline.renderer.dispose();throw error;}
}
let currentLayer,override="default";
$("#raster").onchange=async e=>{
  if(busy||!view)return;
  if(e.target.value===view.kind){override=e.target.value;updateRasterLabel({kind:view.kind});return;}
  const value=e.target.value,pose=view.cameraState(),old=view;
  let prepared;
  lock(true);rasterProgress("启动渲染引擎");
  try{
    prepared=await createLayer(value,true);
    if(prepared.pipeline.kind!==old.kind){
      const missing=new Set();
      await prepared.next.populate([...instances.values()],item=>missing.add(item.id),
        (done,total)=>rasterProgress("载入部件",done,total));
      if([...missing].some(id=>!unavailable.has(id)))throw Error("部分已显示的模型加载失败，已保留原视图");
      rasterProgress("恢复场景设置");
      prepared.next.lamps.resume(old.lamps.session());prepared.next.environment($("#environment").value,Number($("#envStrength").value));
      prepared.next.background($("#background").value);prepared.next.lighting(document.querySelector("[name=light]:checked").value);
      prepared.next.shadows($("#shadows").checked);prepared.next.showGrid($("#grid").checked);
      for(const id of instances.keys())if(isHidden(id))prepared.next.show(id,false);
      prepared.next.mode(transformMode);prepared.next.uniform($("#scale-mode").value==="uniform");
      prepared.next.previewSize(Number($("#preview-size").value));prepared.next.snap(snapValue());
      await prepared.next.setFloor(ground);prepared.next.restoreCamera(pose);
      lightPanel?.syncView(prepared.next);
      await prepared.next.presentFirstFrame(rasterProgress);
      lampProgress(null);
      old.observe(null);view=prepared.next;prepared.layer.style.visibility="";old.dispose();currentLayer.remove();currentLayer=prepared.layer;
      if(measuring)measureMode(true);else select(chosen);lightPanel?.rebind();
      unavailable.clear();for(const id of missing)unavailable.add(id);
      $("#missing").hidden=!missing.size;
    }else{prepared.next.dispose();prepared.layer.remove();}
    override=value;settings(!$("#sheet").hidden);updateRasterLabel(prepared.pipeline);
  }catch(error){if(prepared&&view!==prepared.next&&prepared.layer.isConnected){prepared.next.dispose();prepared.layer.remove();}
    e.target.value=override;$("#active-raster").textContent=error.message+" · 当前 "+backends[view.kind];}
  finally{rasterProgress(null);lock(false);}
};

let photoAbort=null,photoURL=null;
const shoot=$("#shoot");
function clearDownload(){
  if(photoURL)URL.revokeObjectURL(photoURL);photoURL=null;
  $("#download-photo").hidden=true;$("#download-photo").removeAttribute("href");
}
function applyPhotoOptions(){
  const advanced=!!navigator.gpu&&isSecureContext;
  for(const radio of shoot.querySelectorAll('[name="quality"]'))radio.disabled=!!photoAbort||(radio.value!=="quick"&&!advanced);
  $("#photo-size-row").hidden=false;
  $("#photo-size").disabled=!!photoAbort;
  $("#photo-note").textContent=advanced?"快速照片保留视口光照。精细和高质量使用柔光摄影棚，保留当前机位和可见部件。":"当前仅可拍快速照片。路径追踪需要 WebGPU，可通过本机或受信任的 HTTPS 访问。";
}
shoot.onchange=()=>{clearDownload();$("#photo-status").textContent="";applyPhotoOptions();};
$("#take-photo").onclick=()=>{applyPhotoOptions();shoot.showModal();};
shoot.addEventListener("close",()=>{photoAbort?.abort();clearDownload();$("#photo-status").textContent="";});
$("#render-photo").onclick=async()=>{
  if(photoAbort){photoAbort.abort();return;}
  clearDownload();
  const controller=photoAbort=new AbortController(),quality=shoot.querySelector('[name="quality"]:checked').value;
  $("#render-photo").textContent="取消生成";applyPhotoOptions();
  const progress=$("#photo-progress");progress.hidden=false;progress.removeAttribute("value");$("#photo-status").textContent="正在准备照片…";
  try{
    let blob;
    await view.readySurfaces();
    if(quality==="quick")blob=await view.quickPhoto(Number($("#photo-size").value));
    else{
      const input=view.photoInput();
      const {tracePhoto}=await import("./scene-photo.js");
      blob=await tracePhoto(input,{samples:quality==="fine"?128:32,longEdge:Number($("#photo-size").value),
        preset:document.querySelector("[name=light]:checked").value,signal:controller.signal,progress:(stage,value)=>{
          if(controller.signal.aborted)return;
          if(value!=null)progress.value=value;else progress.removeAttribute("value");
          $("#photo-status").textContent=stage==="rendering"?"正在采样"+(value==null?"":" · "+Math.round(value*100)+"%"):stage==="compiling"?"正在准备 GPU 程序…":"正在准备模型…";
        }});
    }
    controller.signal.throwIfAborted();photoURL=URL.createObjectURL(blob);
    const link=$("#download-photo");link.href=photoURL;link.download=($("#title").value.trim()||"览库场景")+".png";link.hidden=false;
    $("#photo-status").textContent="照片已生成。";link.focus();
  }catch(error){$("#photo-status").textContent=controller.signal.aborted?"已取消。":error.message;}
  finally{photoAbort=null;progress.hidden=true;$("#render-photo").textContent="生成 PNG";applyPhotoOptions();}
};

async function open(){
  rasterProgress("读取场景");
  $("#empty").hidden=true;
  const info=libraryInfo=await api("/info");
  $(".dev-stamp").textContent=info.revision?info.version+" "+info.revision:"";
  $("#picker-folder").add(new Option("全部目录",""));
  for(const folder of info.folders)$("#picker-folder").add(new Option(folderPath(info,folder.id),folder.id));
  capacity=info.scene_limit||256;
  $("#count").title="最多 "+capacity+" 个部件";
  if(params.has("asset")){
    sceneAsset=await api("/assets/"+encodeURIComponent(params.get("asset")));
    if(sceneAsset.kind!=="scene")throw Error("此资产不是三维场景。");
    opened=params.has("version")?sceneAsset.versions.find(v=>v.id===params.get("version")):sceneAsset.versions[0];
    if(!opened)throw Error("找不到此场景版本。");
    $("#back").href="/library/#/a/"+sceneAsset.id+"?v="+opened.id;$("#back").textContent="← 场景详情";
    $("#scene-name").translate=false;document.querySelector("title").setAttribute("data-user-title","");$("#scene-name").textContent=sceneAsset.name;document.title=sceneAsset.name+" · 览库";
    $("#new-title").hidden=true;$("#version").hidden=false;$("#version").textContent="V"+opened.num+" ▾";$("#title").value=sceneAsset.name;
    $("#title").readOnly=true;$("#save").textContent="保存新版本";
  }
  editable=info.can_manage&&!sceneAsset?.deleted;
  if(!editable && !sceneAsset)throw Error("新建场景需要存储库管理权限。");
  for(const el of document.querySelectorAll("#save,#add,#undo,.edit-divider,.edits,[data-mode]"))el.hidden=!editable;
  $("#name").readOnly=!editable;
  makeFields();
  if(!opened)list();
  rasterProgress("启动渲染引擎");
  const prepared=await createLayer("default",!!opened);
  view=prepared.next;currentLayer=prepared.layer;currentLayer.style.visibility="";updateRasterLabel(prepared.pipeline);
  $("#background").value=view.backgroundColor();
  lock(true);
  if(opened){
    const response=await fetch("/api/v1/versions/"+opened.id+"/files/0");
    if(!response.ok)throw Error("无权读取或无法加载此场景清单。");
    const data=await response.json();
    if(data.format!=="asset-team.scene/1")throw Error("无法识别场景清单格式。");
    const surfaces=await readSurfaces(data,opened);
    ground=surfaces?.ground||ground;await view.setFloor(ground);groundControls();originalManifest=data;
    await view.populate(data.instances,item=>unavailable.add(item.id),
      (done,total)=>rasterProgress("载入部件",done,total));
    for(const item of data.instances) instances.set(item.id,item);
    tree.reset(data.assemblies);
    for(const id of data.lancoveHidden||[])if(tree.get(id))hidden.add(id);
    syncVisibility();
    for(const id of groups.keys())folded.add("group:"+id);
    const attachments=opened.files.filter(f=>f.name!=="scene.json" && f.name!=="cover.png" && f.name!==data.surfaceFile);
    $("#attachments").hidden=!attachments.length;$("#attachments small").textContent=attachments.length+" 个";
    for(const file of attachments){
      const label=document.createElement("label"),box=document.createElement("input");
      box.type="checkbox";box.dataset.ordinal=file.ordinal;box.checked=true;box.disabled=!editable;
      box.onchange=()=>{if(box.checked)omittedFiles.delete(file.ordinal);else omittedFiles.add(file.ordinal);changed();};
      label.append(box,document.createTextNode(file.name));$("#attachment-list").append(label);
    }
    $("#missing").hidden=!unavailable.size;
    $("#missing").textContent=unavailable.size+" 个部件未加载。其他部件仍可查看，保存时会保留原引用。";
    if(data.lancoveEnvironment)applyEnvironment(data.lancoveEnvironment);
    else{
      $("#shadows").checked=instances.size<150;
      view.shadows($("#shadows").checked);
    }
    view.lamps.load(data.lancoveLights);
    view.fit();select(null);
    if(innerWidth<=720&&$("#panel").getAttribute("aria-expanded")==="true")$("#panel").click();
  }
  initialLights=lightSnapshot(view.lamps.entries);
  if(!editable)$("#light-state").textContent="只读 · 调整仅供预览";
  lightPanel=connectLightPanel(()=>view,()=>{
    if(innerWidth<1180 && $("#panel").getAttribute("aria-expanded")==="true")$("#panel").click();
    if(measuring)measureMode(false);cancelDecal();
  },()=>{photoMode(true);$("#take-photo").click();},environmentSettings);
  if(params.get("panel")==="lighting")lightPanel.show(true);
  if(opened){
    $("#lighting").disabled=true;
    await view.presentFirstFrame(rasterProgress);
    const tour=connectTour({button:$("#tour"),viewport:document.querySelector(".viewport"),getView:()=>view,
      storageKey:sceneAsset.id+"/"+opened.id,name:sceneAsset.name,
      mode(on){
        settings(false);cancelDecal();suspendLights(on);
        view.photo(on);view.showGrid(!on&&$("#grid").checked);
        if(!on)select(chosen);
      }});
    if(params.get("panel")==="motion")tour.open();
  }else{$("#tour").hidden=true;$("#empty").hidden=false;}
  initialHidden=JSON.stringify(savedHidden());
  initialState=lastState=snapshot();
  status(editable?"": "只读预览");lock(false);
}
open().catch(e=>{editable=false;lock(true);$("#empty").hidden=true;status("无法打开场景："+e.message,true);})
  .finally(()=>rasterProgress(null));
