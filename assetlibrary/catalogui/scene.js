import {$,api,newRequestKey,folderTrail,folderPath} from "./common.js";
import {defaultBackend,backends} from "./scene-preference.js";
import {openRaster} from "./scene-renderer.js";
import {connectTour,renderLocation,showRenderLocation} from "./scene-tour.js";
import {createSceneView} from "./scene-viewport.js";

import {previewLights,lampPosition} from "./scene-lights.js";
import {lightHandles} from "./scene-light-handles.js";
import {connectLightPanel} from "./scene-light-panel.js";
import {panelProgress} from "./scene-progress.js";

let lightPanel,restoreLightPanel=false;
const lampProgress=panelProgress($("#lamp-progress"),$("#lightSheet"),$("#viewport-progress"));
const rasterProgress=panelProgress($("#raster-progress"),$("#sheet"),$("#viewport-progress"));
const workbench={previewLights,lampPosition,lightHandles,
  refresh:()=>lightPanel?.refresh(),placed:ok=>lightPanel?.placed(ok)};
function suspendLights(on){
  if(on){restoreLightPanel=!!lightPanel?.open;if(restoreLightPanel)lightPanel.show(false);}
  else if(restoreLightPanel){lightPanel.show(true);restoreLightPanel=false;}
}
const params=new URLSearchParams(location.search);
// Scene manifests keep the original IDs. Resolve their references within the same shared folder.
const sourcePrefix=params.get("asset")?.match(/^[a-f0-9]{64}~/)?.[0]||"";
const sourceFile=item=>"/api/v1/versions/"+encodeURIComponent(sourcePrefix+item.version)+"/files/"+item.ordinal+"?inline=1";
const vectors={position:"位置（米）",rotation:"旋转（度）",scale:"缩放（倍率）"};
const instances=new Map();
const unavailable = new Set();
const omittedFiles = new Set();
const hidden=new Set(), folded=new Set(), history=[];
const surfaceDefault="lancove-surfaces.json";
const isSurfaceName=name=>typeof name==="string" && /^lancove-surfaces(?:-[a-zA-Z0-9_-]{1,80})?\.json$/.test(name);
let ground={mode:"original",width:4}, pendingDecal=false;
let lastState, libraryInfo, pickerKind="model", measuring=false;
const imageIds=new Map(),historyImages=[];
function snapshot(){
  return JSON.stringify({items:[...instances.values()],ground,title:$("#title").value,omit:[...omittedFiles]},(key,value)=>{
    if(key!=="image" || typeof value!=="string")return value;
    if(!imageIds.has(value)){imageIds.set(value,historyImages.length);historyImages.push(value);}
    return imageIds.get(value);
  });
}
function checkbox(name,checked,partial,fn){
  const box=document.createElement("input");box.type="checkbox";box.checked=checked;box.indeterminate=partial;
  box.setAttribute("aria-label",name);box.onchange=()=>fn(box.checked);return box;
}
function visibility(items,visible){
  const before=[...hidden];
  for(const item of items){if(visible)hidden.delete(item.id);else hidden.add(item.id);view.show(item.id,visible);}
  if(editable && !busy && (before.length!==hidden.size)){
    history.push({visibility:before});if(history.length>80)history.shift();buttons();
  }
  select(chosen);
}
let originalManifest = {}, capacity=256;
let sceneAsset, opened, view, chosen, editable=false, busy=false, dirty=false, searchGeneration=0;
let requestKey=newRequestKey();
let pendingPayload;
function status(text,error=false){$("#status").textContent=text;$("#status").classList.toggle("error",error);}
function changed(){const next=snapshot();if(lastState && next!==lastState){history.push(lastState);if(history.length>80)history.shift();}lastState=next;dirty=lastState!==initialState;pendingPayload=null;requestKey=newRequestKey();buttons();}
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
  $("#props").inert=value;$("#canvas").inert=value;$("#parts").inert=value;$("#title").disabled=value||!editable;
  $("#models").inert=value;$("#version").disabled=value;$("#attachments").inert=value;buttons();
}
function list(){
  $("#count").textContent=instances.size;
  $("#empty").hidden=instances.size>0;
  const paths=new Set();
  for(const item of instances.values()){
    const path=item.systemPath||[];
    for(let i=1;i<=path.length;i++)paths.add(path.slice(0,i).join(" / "));
  }
  $("#systems").replaceChildren(...[...paths].sort().map(path=>new Option(path,path)));
  const root={groups:new Map(),items:[],all:[]};
  for(const item of instances.values()){
    let node=root;
    for(const name of Array.isArray(item.systemPath)?item.systemPath:[]){
      if(!node.groups.has(name))node.groups.set(name,{groups:new Map(),items:[],all:[]});
      node=node.groups.get(name);node.all.push(item);
    }
    node.items.push(item);
  }
  function branch(node,parent,path){
    for(const [name,group] of node.groups){
      const key=JSON.stringify([...path,name]), visible=group.all.filter(i=>!hidden.has(i.id)).length;
      const details=document.createElement("details"),summary=document.createElement("summary");
      details.open=!folded.has(key);
      details.ontoggle=()=>{if(details.isConnected){if(details.open)folded.delete(key);else folded.add(key);}};
      const box=checkbox("显示系统 "+name,visible===group.all.length,visible>0&&visible<group.all.length,on=>visibility(group.all,on));
      box.onclick=e=>e.stopPropagation();
      const caption=document.createElement("span");caption.translate=false;caption.textContent=name+" · "+group.all.length;
      summary.append(box,caption);details.append(summary);parent.append(details);
      branch(group,details,[...path,name]);
    }
    for(const item of node.items){
    const button=document.createElement("button");
    const caption=document.createElement("span");caption.translate=false;caption.textContent=item.name;button.append(caption);
    if(unavailable.has(item.id)){const state=document.createElement("span");state.textContent="未加载";button.append(" · ",state);}
    button.dataset.id=item.id;
    button.setAttribute("aria-pressed",String(item.id===chosen));
    button.onclick=()=>select(chosen===item.id?null:item.id,button);
    const row=document.createElement("div");row.className="part-row";
    row.append(checkbox("显示 "+item.name,!hidden.has(item.id),false,on=>visibility([item],on)),button);
    parent.append(row);
    }
  }
  const fragment=document.createDocumentFragment();branch(root,fragment,[]);$("#parts").replaceChildren(fragment);
}
function fillVectors(item){
  for(const key of Object.keys(vectors)){
    item[key].forEach((value,i)=>{$("#"+key+i).value=Number(value.toPrecision(8));});
  }
}
function select(id,clickedButton){
  chosen=id;const item=instances.get(id);
  view.select(id,editable&&!item?.locked?id:null);
  if(clickedButton){
    $("#parts button[aria-pressed=true]")?.setAttribute("aria-pressed","false");
    clickedButton.setAttribute("aria-pressed",String(!!item));
  }else list();
  $("#focus-selected").disabled=!item||hidden.has(id)||unavailable.has(id);
  $("#props").hidden=!item;
  cancelDecal();
  if(!item) return;
  $("#placement-tools").hidden=!editable;$("#placement-tools").inert=!!item.locked;$("#land").disabled=unavailable.has(id);showDecals(item);
  $("#fixed").checked=!!item.locked;$("#fixed").disabled=!editable;
  document.querySelectorAll("#vectors input").forEach(box=>box.readOnly=!editable||!!item.locked);
  $("#system-path").value=(item.systemPath||[]).join(" / ");
  $("#system-path").readOnly=!editable;
  $("#name").value=item.name;
  const link=document.createElement("a");
  link.href="/library/#/a/"+encodeURIComponent(sourcePrefix+item.asset)+"?v="+encodeURIComponent(sourcePrefix+item.version)+"&f="+item.ordinal;
  link.textContent="查看引用的模型版本 ↗";
  $("#source").replaceChildren(link);
  if(item.sourceScene?.asset && item.sourceScene.version){
    const system=document.createElement("a");system.href="/library/#/a/"+encodeURIComponent(sourcePrefix+item.sourceScene.asset)+"?v="+encodeURIComponent(sourcePrefix+item.sourceScene.version);
    system.textContent="查看系统来源版本 ↗";$("#source").append(document.createElement("br"),system);
  }
  fillVectors(item);
}
function makeFields(){
  for(const [key,title] of Object.entries(vectors)){
    const heading=document.createElement("span");heading.className="group-label";heading.textContent=title;
    const group=document.createElement("div");group.className="vector";
    for(const [i,axis] of ["X","Y","Z"].entries()){
      const label=document.createElement("label");label.textContent=axis;
      const box=document.createElement("input");box.type="number";box.step="any";box.id=key+i;
      box.readOnly=!editable;box.setAttribute("aria-label",title+" "+axis);
      box.onchange=()=>{
        const item=instances.get(chosen),value=box.valueAsNumber;
        if(!Number.isFinite(value)||Math.abs(value)>1e9||(key==="scale"&&value<=0)){
          status("请输入有效数值，缩放必须大于零。",true);fillVectors(item);return;
        }
        if(key==="scale" && $("#scale-mode").value==="uniform"){
          const next=item.scale.map(n=>n*value/item.scale[i]);
          if(next.some(n=>!Number.isFinite(n)||n<=0||n>1e9)){fillVectors(item);return;}
          item.scale=next;fillVectors(item);
        }else item[key][i]=value;view.apply(item);changed();
      };
      label.append(box);group.append(label);
    }
    $("#vectors").append(heading,group);
  }
}
async function insert(item,land=false){
  lock(true);
  try{
    await view.add(item);
    if(land){item.position[1]+=view.floorOffset(item.id)??0;view.apply(item);}
    instances.set(item.id,item);select(item.id);view.fit();changed();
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
          label.translate=false;label.textContent=group.name;node.open=!!q||!!folder;node.append(label);parent.append(node);groups.set(group.id,node);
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
          const add=document.createElement("button");add.textContent=scenes?"作为系统加入":"放入场景";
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
    const base=asset.name.slice(0,118)+" V"+version.num,used=new Set([...instances.values()].map(i=>i.systemPath?.[0]));
    let title=base;for(let n=2;used.has(title);n++)title=base+" ("+n+")";
    for(const part of data.instances){
      const path=[title,...(part.systemPath||[])];
      if(path.length>16)throw Error("系统最多可嵌套 16 层");
      const item={...part,id:newRequestKey(),systemPath:path,sourceScene:{asset:asset.id,version:version.id}};
      await view.add(item);staged.push(item);
    }
    staged.forEach(i=>instances.set(i.id,i));select(staged[0].id);changed();view.fit();
    status("已加入系统 "+title+"，共 "+staged.length+" 个部件");$("#picker").close();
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
  $("#photo span").textContent=on?"退出照片模式":"照片模式";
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
});
$("#grid").onchange=e=>view?.showGrid(e.target.checked);
const groupMembers=()=>[...document.querySelectorAll("#group-members input")];
function groupSelection(){
  const boxes=groupMembers(),count=boxes.filter(b=>b.checked).length;
  $("#apply-group").disabled=!count;$("#group-all").checked=count===boxes.length;
  $("#group-all").indeterminate=count>0 && count<boxes.length;
}
$("#organize").onclick=()=>{
  const fragment=document.createDocumentFragment();
  for(const item of instances.values()){
    const label=document.createElement("label"),box=checkbox(item.name,item.id===chosen,false,groupSelection);
    box.value=item.id;label.append(box,document.createTextNode(item.name));fragment.append(label);
  }
  $("#group-members").replaceChildren(fragment);
  $("#group-path").value=(instances.get(chosen)?.systemPath||[]).join(" / ");
  groupSelection();$("#organizer").showModal();
};
$("#group-all").onchange=e=>{for(const box of groupMembers())box.checked=e.target.checked;groupSelection();};
$("#cancel-group").onclick=()=>$("#organizer").close();
$("#group-path").oninput=e=>e.target.setCustomValidity("");
$("#group-form").onsubmit=e=>{
  e.preventDefault();const input=$("#group-path"),path=input.value.split("/").map(s=>s.trim()).filter(Boolean);
  if(!path.length || path.length>16 || path.some(s=>s.length>140)){
    input.setCustomValidity("请填写系统名称，最多 16 层，每层最多 140 字。");input.reportValidity();return;
  }
  for(const box of groupMembers())if(box.checked)instances.get(box.value).systemPath=[...path];
  select(chosen);changed();$("#organizer").close();
};
$("#system-path").onchange=()=>{
  const path=$("#system-path").value.split("/").map(s=>s.trim()).filter(Boolean);
  if(path.length>16||path.some(s=>s.length>140)){status("最多 16 层，每层最多 140 字。",true);select(chosen);return;}
  instances.get(chosen).systemPath=path;select(chosen);changed();
};
$("#show-all").onclick=()=>visibility(instances.values(),true);
$("#hide-all").onclick=()=>visibility(instances.values(),false);
$("#scale-mode").onchange=e=>view.uniform(e.target.value==="uniform");
$("#panel").onclick=e=>{
  const collapsed=document.querySelector("main").classList.toggle("panel-hidden");
  e.currentTarget.setAttribute("aria-expanded",String(!collapsed));
  $("#panel span").textContent=collapsed?"打开场景面板":"收起场景面板";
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
let transformMode="translate";
function measureMode(on){
  if(!view)return;
  measuring=on;$("#measure").setAttribute("aria-pressed",String(measuring));
  const caption=document.querySelector(".caption");
  caption.classList.toggle("measuring",measuring);
  for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(!measuring && b.dataset.mode===transformMode));
  $("#scale-mode").hidden=measuring || transformMode!=="scale";
  caption.textContent=measuring?"依次点击两个模型表面":"拖动空白处环绕 · 滚轮缩放";
  view.measure(measuring?text=>caption.textContent=text:null);select(chosen);
}
$("#measure").onclick=()=>measureMode(!measuring);
$("#undo").onclick=async()=>{
  if(busy||!history.length)return;
  const previous=history.pop();
  if(previous.visibility){
    hidden.clear();for(const id of previous.visibility)if(instances.has(id))hidden.add(id);
    for(const id of instances.keys())view.show(id,!hidden.has(id));
    select(chosen);buttons();return;
  }
  const state=JSON.parse(previous,(key,value)=>key==="image" && Number.isInteger(value)?historyImages[value]:value);lock(true);
  try{
    const keep=new Set(state.items.map(i=>i.id));
    for(const id of instances.keys())if(!keep.has(id)){view.remove(id);unavailable.delete(id);hidden.delete(id);}
    for(const item of state.items){
      if(!instances.has(item.id)){try{await view.add(item);}catch{unavailable.add(item.id);}}
      else view.apply(item);
    }
    instances.clear();for(const item of state.items)instances.set(item.id,item);
    omittedFiles.clear();state.omit.forEach(i=>omittedFiles.add(i));
    document.querySelectorAll("#attachment-list input").forEach(box=>box.checked=!omittedFiles.has(Number(box.dataset.ordinal)));
    ground=state.ground||{mode:"original",width:4};await view.setFloor(ground);groundControls();
    $("#title").value=state.title;$("#scene-name").translate=!state.title;$("#scene-name").textContent=state.title||"新建场景";lastState=previous;dirty=lastState!==initialState;pendingPayload=null;requestKey=newRequestKey();
    select(instances.has(chosen)?chosen:instances.keys().next().value);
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
$("#snap").onchange=e=>view.snap(Number(e.target.value));
$("#land").onclick=()=>{
  const item=instances.get(chosen),offset=view.floorOffset(chosen);
  if(!item || item.locked || offset==null)return;
  item.position[1]+=offset;view.apply(item);fillVectors(item);changed();
};
function cancelDecal(){
  if(!pendingDecal)return;
  view.pickDecal(null,null);pendingDecal=false;$("#cancel-decal").hidden=true;$("#canvas").classList.remove("placing");status("");
}
function showDecals(item){
  const list=$("#decal-list");list.replaceChildren();
  for(const [index,mark] of (item.decals||[]).entries()){
    const row=document.createElement("div"),name=document.createElement("span"),remove=document.createElement("button");
    row.className="row";name.translate=false;name.textContent=mark.name;remove.textContent="移除";remove.setAttribute("aria-label","移除 "+mark.name);
    remove.onclick=()=>{item.decals=item.decals.filter((_,i)=>i!==index);view.apply(item);showDecals(item);changed();};
    row.append(name,remove);list.append(row);
  }
}
function placeMark(item,source,name){
  if(!item||item.id!==chosen||item.locked||busy||!editable)return;
  const width=$("#decal-width");if(!width.reportValidity()||!width.valueAsNumber)return;
  pendingDecal=true;$("#cancel-decal").hidden=false;$("#canvas").classList.add("placing");
  status("点击所选部件的平面放置贴花，Esc 取消");
  view.pickDecal(item.id,{...source,name,width:width.valueAsNumber},mark=>{
    cancelDecal();item.decals=[...(item.decals||[]),mark];view.apply(item);select(item.id);changed();
  });
}
$("#place-text").onclick=()=>{
  const text=$("#decal-text").value.trim();if(!text){$("#decal-text").focus();return;}
  const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
  ctx.font="bold 60px sans-serif";canvas.width=Math.ceil(ctx.measureText(text).width)+24;canvas.height=88;
  ctx.font="bold 60px sans-serif";ctx.textBaseline="middle";ctx.fillStyle="white";ctx.fillRect(0,0,canvas.width,88);ctx.fillStyle="#14171c";ctx.fillText(text,12,44);
  placeMark(instances.get(chosen),{image:canvas.toDataURL("image/png"),aspect:canvas.width/88},text);
};
$("#decal-file").onchange=async e=>{
  const item=instances.get(chosen),file=e.target.files[0];e.target.value="";if(!file)return;
  try{placeMark(item,await imageSurface(file,1024),file.name);}catch(error){status(error.message,true);}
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
  const item=instances.get(chosen), name=$("#name").value.trim();
  if(!name){$("#name").value=item.name;return;}
  item.name=name;list();changed();
};
$("#fit").onclick=()=>view?.fit();
for(const button of document.querySelectorAll("[data-mode]"))button.onclick=()=>{
  if(!view)return;
  transformMode=button.dataset.mode;if(measuring)measureMode(false);
  view.mode(transformMode);$("#scale-mode").hidden=button.dataset.mode!=="scale";
  for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(b===button));
};
$("#duplicate").onclick=()=>{
  const item=instances.get(chosen);
  insert({...item,id:newRequestKey(),name:item.name.slice(0,135)+" 副本",position:[...item.position],rotation:[...item.rotation],scale:[...item.scale]});
};
$("#remove").onclick=()=>{
  view.remove(chosen);unavailable.delete(chosen);instances.delete(chosen);$("#missing").hidden=!unavailable.size;$("#missing").textContent=unavailable.size+" 个部件未加载。保存时保留原引用。";select(instances.keys().next().value);changed();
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
    if(hasSurfaces)manifest.surfaceFile=surfaceName;else delete manifest.surfaceFile;
    if(!hasSurfaces && originalManifest.surfaceFile===surfaceName){
      const prior=opened.files.find(f=>f.name===surfaceName);
      if(prior){meta.omit_files=[...new Set([...meta.omit_files,prior.ordinal])];payload.set("meta",JSON.stringify(meta));}
    }
    payload.append("files",new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"}),"scene.json");
    const cover=unavailable.size && opened ? null : await view.cover();
    if(cover)payload.append("files",cover,"cover.png");
    if(hasSurfaces)payload.append("files",new Blob([JSON.stringify({ground,marks})],{type:"application/json"}),surfaceName);
    return payload;
}
function updateRasterLabel(pipeline){
  if(pipeline.renderer)showRenderLocation($("#compute-location"),renderLocation(pipeline.renderer,pipeline.kind==="gpu"));
  $("#active-raster").textContent=pipeline.notice||("当前使用 "+backends[pipeline.kind]);
}
function transformChanged(id,transform){
  const item=instances.get(id);
  if(!item||!editable)return;
  if(Object.keys(transform).every(k=>transform[k].every((n,i)=>Math.abs(item[k][i]-n)<1e-9)))return;
  Object.assign(item,transform);fillVectors(item);changed();
}
async function createLayer(preference,deferFirstFrame=false){
  const pipeline=await openRaster(preference==="default"?defaultBackend():preference);
  const layer=document.createElement("div");layer.className="scene-layer";layer.style.visibility="hidden";$("#canvas").append(layer);
  try{return {pipeline,layer,next:createSceneView(layer,id=>{
    const path=instances.get(id)?.systemPath||[];
    for(let i=1;i<=path.length;i++)folded.delete(JSON.stringify(path.slice(0,i)));
    select(id);
    if(!document.querySelector("main").classList.contains("panel-hidden"))
      document.querySelector('#parts button[aria-pressed="true"]')?.scrollIntoView({block:"nearest"});
  },transformChanged,sourceFile,{...pipeline,workbench,deferFirstFrame,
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
      for(const id of hidden)prepared.next.show(id,false);
      prepared.next.mode(transformMode);prepared.next.uniform($("#scale-mode").value==="uniform");
      prepared.next.previewSize(Number($("#preview-size").value));prepared.next.snap(Number($("#snap").value));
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
  if(!editable && !sceneAsset)throw Error("新建场景需要资料库管理权限。");
  for(const el of document.querySelectorAll("#save,#add,#undo,.edit-divider,.edits,[data-mode]"))el.hidden=!editable;
  $("#name").readOnly=!editable;
  makeFields();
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
    $("#shadows").checked=instances.size<150;view.shadows($("#shadows").checked);
    view.fit();select(null);
  }
  lightPanel=connectLightPanel(()=>view,()=>{
    if(innerWidth<1180 && $("#panel").getAttribute("aria-expanded")==="true")$("#panel").click();
    if(measuring)measureMode(false);cancelDecal();
  },()=>{photoMode(true);$("#take-photo").click();});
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
  initialState=lastState=snapshot();
  status(editable?"": "只读预览");lock(false);
}
open().catch(e=>{editable=false;lock(true);$("#empty").hidden=true;status("无法打开场景："+e.message,true);})
  .finally(()=>rasterProgress(null));
