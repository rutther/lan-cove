import {$,api,newRequestKey} from "./common.js";
import {createView} from "./scene-view.js";

const params=new URLSearchParams(location.search);
const vectors={position:"位置（米）",rotation:"旋转（度）",scale:"缩放（倍率）"};
const instances=new Map();
let sceneAsset, opened, view, chosen, editable=false, busy=false, dirty=false, searchGeneration=0;
let requestKey=newRequestKey();
let pendingPayload;
function status(text,error=false){$("#status").textContent=text;$("#status").classList.toggle("error",error);}
function changed(){dirty=true;pendingPayload=null;requestKey=newRequestKey();buttons();}
function buttons(){
  $("#save").disabled=!editable || busy || !instances.size || !$("#title").value.trim() || !dirty;
  $("#add").disabled=!editable || busy || instances.size>=256;
  $("#duplicate").disabled=busy || instances.size>=256;
}
function lock(value){
  busy=value;
  $("#props").inert=value;$("#canvas").inert=value;$("#parts").inert=value;$("#title").disabled=value||!editable;
  $("#models").inert=value;buttons();
}
function list(){
  $("#count").textContent=instances.size;
  $("#empty").hidden=instances.size>0;
  const nodes=[];
  for(const item of instances.values()){
    const button=document.createElement("button");
    button.textContent=item.name;button.dataset.id=item.id;
    button.setAttribute("aria-pressed",String(item.id===chosen));
    button.onclick=()=>select(item.id);
    nodes.push(button);
  }
  $("#parts").replaceChildren(...nodes);
}
function fillVectors(item){
  for(const key of Object.keys(vectors)){
    item[key].forEach((value,i)=>{$("#"+key+i).value=Number(value.toPrecision(8));});
  }
}
function select(id){
  chosen=id;const item=instances.get(id);
  view.select(editable?id:null);list();
  $("#props").hidden=!item;
  if(!item) return;
  $("#name").value=item.name;
  const link=document.createElement("a");
  link.href="/library/#/a/"+encodeURIComponent(item.asset)+"?v="+encodeURIComponent(item.version)+"&f="+item.ordinal;
  link.textContent="查看引用的模型版本 ↗";
  $("#source").replaceChildren(link);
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
        item[key][i]=value;view.apply(item);changed();
      };
      label.append(box);group.append(label);
    }
    $("#vectors").append(heading,group);
  }
}
async function insert(item){
  lock(true);
  try{
    await view.add(item);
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
    let offset=0;
    const choices=[];
    do{
      const page=await api("/assets?"+new URLSearchParams({extension:"glb",q,limit:"100",offset}));
      if(generation!==searchGeneration)return;
      choices.push(...page.items);offset+=page.items.length;
      if(!page.items.length || offset>=page.total)break;
    }while(true);
    target.replaceChildren();
    for(const a of choices){
      const row=document.createElement("div");row.className="choice";
      const head=document.createElement("div");head.className="row";
      const name=document.createElement("strong");name.textContent=a.name;
      const choose=document.createElement("button");choose.textContent="选择版本";
      head.append(name,choose);row.append(head);target.append(row);
      choose.onclick=async()=>{
        choose.disabled=true;
        try{
          const detail=await api("/assets/"+a.id);
          const files=detail.versions.flatMap(v=>v.files.filter(f=>f.name.toLowerCase().endsWith(".glb")).map(f=>({v,f})));
          if(!files.length)throw Error("没有库内 GLB 原文件。");
          const select=document.createElement("select");select.setAttribute("aria-label","模型版本与文件");
          files.forEach(({v,f},i)=>select.add(new Option("V"+v.num+" · "+f.name,String(i))));
          const add=document.createElement("button");add.textContent="放入场景";
          const bar=document.createElement("div");bar.className="row";bar.append(select,add);row.append(bar);choose.hidden=true;
          add.onclick=()=>{
            const {v,f}=files[Number(select.value)];
            insert({id:newRequestKey(),asset:a.id,version:v.id,ordinal:f.ordinal,name:a.name,
              position:[0,0,0],rotation:[0,0,0],scale:[1,1,1]});
          };
        }catch(e){choose.disabled=false;status(e.message,true);$("#picker").close();}
      };
    }
    if(!choices.length)target.textContent="没有匹配的 GLB 模型。";
  }catch(e){if(generation===searchGeneration)target.textContent=e.message;}
}
$("#query").oninput=loadModels;
$("#close").onclick=()=>$("#picker").close();
$("#add").onclick=()=>{$("#query").value="";$("#picker").showModal();loadModels();};
$("#title").oninput=changed;
$("#name").onchange=()=>{
  const item=instances.get(chosen), name=$("#name").value.trim();
  if(!name){$("#name").value=item.name;return;}
  item.name=name;list();changed();
};
$("#fit").onclick=()=>view?.fit();
for(const button of document.querySelectorAll("[data-mode]"))button.onclick=()=>{
  view.mode(button.dataset.mode);
  for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(b===button));
};
$("#duplicate").onclick=()=>{
  const item=instances.get(chosen);
  insert({...item,id:newRequestKey(),name:item.name.slice(0,135)+" 副本",position:[...item.position],rotation:[...item.rotation],scale:[...item.scale]});
};
$("#remove").onclick=()=>{
  view.remove(chosen);instances.delete(chosen);select(instances.keys().next().value);changed();
};
window.addEventListener("beforeunload", e=>{if(dirty){e.preventDefault();e.returnValue="";}});
$("#save").onclick=async()=>{
  if(busy || !editable)return;
  lock(true);status("正在保存…");
  try{
    if(!pendingPayload) pendingPayload=await preparePayload();
    const asset=await api(sceneAsset?"/assets/"+sceneAsset.id+"/versions":"/assets","POST",pendingPayload,requestKey);
    dirty=false;location.assign("/library/#/a/"+asset.id+"?v="+asset.versions[0].id+"&f=0");
  }catch(e){status(e.message,true);lock(false);}
};
async function preparePayload(){
    const payload=new FormData();
    const meta=sceneAsset?{rev:sceneAsset.rev,note:"基于 V"+opened.num+" 的编排"}:
      {kind:"scene",name:$("#title").value.trim(),folder:params.get("folder")||null};
    payload.append("meta",JSON.stringify(meta));
    const manifest={format:"asset-team.scene/1",instances:[...instances.values()]};
    payload.append("files",new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"}),"scene.json");
    const cover=await view.cover();
    if(cover)payload.append("files",cover,"cover.png");
    return payload;
}
async function open(){
  const info=await api("/info");
  if(params.has("asset")){
    sceneAsset=await api("/assets/"+encodeURIComponent(params.get("asset")));
    if(sceneAsset.kind!=="scene")throw Error("此素材不是三维场景。");
    opened=params.has("version")?sceneAsset.versions.find(v=>v.id===params.get("version")):sceneAsset.versions[0];
    if(!opened)throw Error("找不到此场景版本。");
    $("#back").href="/library/#/a/"+sceneAsset.id+"?v="+opened.id;$("#back").textContent="← 素材详情";
    $("#version").textContent="V"+opened.num;$("#title").value=sceneAsset.name;
    $("#title").readOnly=true;$("#save").textContent="保存新版本";
  }
  editable=info.can_manage&&!sceneAsset?.deleted;
  if(!editable && !sceneAsset)throw Error("新建场景需要资料库管理权限。");
  for(const el of document.querySelectorAll("#save,#add,.edits,[data-mode]"))el.hidden=!editable;
  $("#name").readOnly=!editable;
  makeFields();
  view=createView($("#canvas"),select,(id,transform)=>{
    const item=instances.get(id);
    if(!item || !editable)return;
    Object.assign(item,transform);fillVectors(item);changed();
  });
  lock(true);
  if(opened){
    const response=await fetch("/api/v1/versions/"+opened.id+"/files/0");
    if(!response.ok)throw Error("无权读取或无法加载此场景清单。");
    const data=await response.json();
    if(data.format!=="asset-team.scene/1")throw Error("无法识别场景清单格式。");
    for(const item of data.instances){
      try{await view.add(item);}catch(e){throw Error(item.name+" 加载失败："+e.message);}
      instances.set(item.id,item);
    }
    view.fit();select(instances.keys().next().value);
  }
  status(editable?"": "只读预览");lock(false);
}
open().catch(e=>{editable=false;lock(true);$("#empty").hidden=true;status("无法打开场景："+e.message,true);});
