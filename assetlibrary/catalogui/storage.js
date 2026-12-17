import {storageName,newRequestKey} from "./common.js";
import {actions, section, showPage, bindFolders} from "./storage-nav.js";
const $=id=>document.getElementById(id);
let job,interval,instanceId;
// Only filter tools the server permits in this mode. Never reveal a disabled section.
const searchTools=$("tool-search");
function filterTools() {
  const term=searchTools.value.trim().toLocaleLowerCase();
  let count=0;
  for(const section of document.querySelectorAll(".storage-tasks .transfer-tools,#library-tools section")){
    let matches=0;
    for(const link of section.querySelectorAll("a")){
      link.classList.toggle("filtered-out",!link.textContent.toLocaleLowerCase().includes(term));
      if(!link.classList.contains("filtered-out"))matches++;
    }
    section.classList.toggle("filtered-out",matches===0);
    if(!section.closest("#library-tools") || !$("library-tools").hidden)count+=matches;
  }
  $("transfer-title").hidden=!!term;
  $("tool-miss").hidden=count>0;
}
searchTools.addEventListener("input",filterTools);
searchTools.addEventListener("keydown",e=>{if(e.key==="Enter"){
  const visible=[...document.querySelectorAll(".storage-tasks a")].filter(a=>a.getClientRects().length);
  if(visible.length===1)visible[0].click();
}});
function updateSteps(){
  const state=$("progress").textContent.trim();
  const step=state?2:$("execute").hidden?0:1;
  document.querySelectorAll(".task-steps li").forEach((el,i)=>{
    el.classList.toggle("done",i<step || (state && $("progress").dataset.state==="committed"));
    if(i===step)el.setAttribute("aria-current","step");
    else el.removeAttribute("aria-current");
  });
}
const observeSteps=new MutationObserver(updateSteps);
observeSteps.observe($("execute"),{attributes:true,attributeFilter:["hidden"]});
observeSteps.observe($("progress"),{childList:true,subtree:true});
function fmt(bytes){
  const units=["B","KiB","MiB","GiB","TiB"];
  let index=0,value=bytes;
  while(value>=1024 && index<units.length-1){value/=1024;index++;}
  return new Intl.NumberFormat(window.LanCoveI18n.language,{maximumFractionDigits:1}).format(value)+" "+units[index];
}
async function api(path,data,method,requestKey) {
  const response=await fetch("/api/v2"+path,{method:method || (data===undefined?"GET":"POST"),
    headers:{...(requestKey?{"Idempotency-Key":requestKey}:{}),...(instanceId?{"X-Library-Instance":instanceId}:{}),"Content-Type":"application/json","X-Library-Request":"1"},body:data===undefined?undefined:JSON.stringify(data)});
  const r=await response.json();if(!response.ok)throw Error(r.message||r.error);
  if(path==="/info") instanceId ??= r.instance_id;
  return r;
}
function guarded(fn){return async e=>{e?.preventDefault();try{await fn(e);}catch(err){$("msg").textContent=err.message;}};}
const pause=document.createElement("button"),cancel=document.createElement("button");
pause.textContent="暂停";cancel.textContent="取消本次操作";pause.hidden=cancel.hidden=true;
$("resume").after(pause,cancel);
pause.onclick=guarded(()=>begin("pause"));cancel.onclick=guarded(()=>begin("cancel"));
const ingest=$("ingest"), mode=ingest.elements.source_mode;
let requestId=null,currentCatalog,assetRequestKey=newRequestKey(),noteRequestKey=newRequestKey();
$("source-note").addEventListener("input",()=>{noteRequestKey=newRequestKey();});
const btnNote=$("source-note").querySelector("button");
function savedAsset(id){
  $("saved-asset").href="/library/#/a/"+encodeURIComponent(id);
  $("saved-asset").hidden=false;
}
$("source-note").onsubmit=guarded(async e=>{
  if(btnNote.disabled)return;
  btnNote.disabled=true;
  try{
    const data=Object.fromEntries(new FormData(e.target));
    const entry=await api("/imports",{...data,description:data.source,kind:"other",source_mode:"source_only",files:[]},"POST",noteRequestKey);
    const saved=await api("/imports/"+entry.id+"/commit",{});
    e.target.reset();noteRequestKey=newRequestKey();savedAsset(saved.asset_id);
    $("msg").textContent="已保存出处。取得文件后，可在资产详情里上传新版本。";
  }finally{btnNote.disabled=false;}
});
function fact(list,label,value){
  const dt=document.createElement("dt"),dd=document.createElement("dd");
  dt.textContent=label;dd.textContent=value;list.append(dt,dd);
}
async function refresh(info){
  info ??= await api("/info");
  const [r,u]=await Promise.all([api("/roots"),api("/storage/usage")]);
  const name=storageName(info.name,r.library_root);
  $("identity").textContent=$("receive-target").textContent=name;$("library-path").textContent=r.library_root;
  $("op-name").textContent=name;$("op-path").textContent=r.library_root;
  const total=u.managed_bytes+u.cache_bytes;
  $("stored-total").textContent=fmt(total);
  const measured=r.total>0 && r.free>=0 && r.free<=r.total;
  document.querySelector(".volume-bar").hidden=!measured;
  $("disk-used").parentElement.hidden=!measured;
  if(measured){
    $("disk-total").textContent=fmt(r.total);
    $("disk-used").textContent=fmt(r.total-r.free);
    document.querySelector(".volume-bar i").style.width=(100*(1-r.free/r.total))+"%";
  }
  $("cache-size").textContent=fmt(u.cache_bytes);
  $("disk-free").textContent=fmt(r.free);$("usage").textContent=fmt(u.managed_bytes);
  $("usage-breakdown").replaceChildren();
  for(const [label,value] of [["作品引用的文件（逻辑大小）",u.work_logical],
    ["回收站引用的文件（逻辑大小）",u.trash_logical],["登记位置中的备份",u.backup_bytes],
    ["工作副本",u.workspace_bytes],["暂存文件",u.staged_bytes]])fact($("usage-breakdown"),label,fmt(value));
  const previous=ingest.elements.root_id.value;
  $("roots").replaceChildren();$("sources").replaceChildren();
  const names={managed:"新入库文件",external:"原文件位置",cache:"缓存",backup:"备份",workspace:"工作副本"};
  for(const row of r.items){
    const block=document.createElement("div");block.className="root-item";
    for(const [value,user] of [[row.name,true],[names[row.purpose],false],[row.location||"需要重新选择文件夹",!!row.location],[row.online?"在线":"离线",false]]){
      const span=document.createElement("span");span.textContent=value;if(user)span.translate=false;block.append(span);
    }
    $("roots").append(block);
    if(row.purpose==="external"&&row.online){const option=new Option(row.name,row.id);option.translate=false;$("sources").add(option);}
    if(!row.online){
      const b=document.createElement("button");b.type="button";b.textContent="重新选择位置";
      b.onclick=()=>pickFolder(async path=>{await api("/roots/"+row.id+"/relink",{path});await refresh();});block.append(b);
    }
  }
  if(!r.items.length){$("roots").textContent="尚未添加其他文件夹。";$("root-details").open=true;}
  if([...$("sources").options].some(o=>o.value===previous))$("sources").value=previous;
  if(!$("sources").length)$("sources").add(new Option("请先添加存放原件的文件夹",""));
  updateTips();
}
$("root").onsubmit=guarded(async e=>{
  const added=await api("/roots",Object.fromEntries(new FormData(e.target)));
  e.target.reset();await refresh();$("sources").value=added.id;updateTips();
  $("msg").textContent="文件夹已登记。";
  if($("asset-files").files.length)location.hash="storage/import";
});
$("copy-path").onclick=guarded(async()=>{
  await navigator.clipboard.writeText($("library-path").textContent);
  const label=$("copy-path").querySelector("span");
  label.textContent="已复制";setTimeout(()=>{label.textContent="复制路径";},1800);
});
const filesInput=$("asset-files");
let autoName="";
function replaceFiles(files){
  const data=new DataTransfer();
  for(const file of files)data.items.add(file);
  filesInput.files=data.files;
  filesInput.dispatchEvent(new Event("input",{bubbles:true}));
  filesInput.dispatchEvent(new Event("change",{bubbles:true}));
}
filesInput.onchange=()=>{
  const files=[...filesInput.files];$("chosen-files").replaceChildren(...files.map((file,index)=>{
    const li=document.createElement("li"),name=document.createElement("span"),remove=document.createElement("button");
    name.textContent=file.name+" · "+fmt(file.size);remove.type="button";remove.textContent="×";
    remove.setAttribute("aria-label","移除文件 "+file.name);
    remove.onclick=()=>replaceFiles(files.filter((_,i)=>i!==index));
    li.append(name,remove);return li;
  }));
  $("file-options").hidden=!files.length;
  $("notes-card").hidden=!!files.length;
  $("ingest-drop").classList.toggle("has-files",!!files.length);
  const field=ingest.elements.name;
  if(!field.value||field.value===autoName)field.value=autoName=files.length?(files[0].name.replace(/\.[^.]+$/u,"")||files[0].name):"";
  updateTips();
};
function resetTransfer(){
  assetRequestKey=newRequestKey();
  if(requestId){api("/imports/"+requestId,undefined,"DELETE").catch(()=>{});requestId=null;}
  $("estimate").textContent="";$("saved-asset").hidden=true;
}
ingest.oninput=resetTransfer;
ingest.onchange=updateTips;
const chunkSize=4*1024*1024;
async function digest(file){
  await import("./vendor/js-sha256-0.11.1.js");
  const hash=window.sha256.create();
  for(let offset=0;offset<file.size;offset+=chunkSize)hash.update(await file.slice(offset,offset+chunkSize).arrayBuffer());
  return hash.hex();
}
async function addFiles(){
  const data=Object.fromEntries(new FormData(ingest));
  const files=[...filesInput.files];
  const external=data.source_mode==="referenced";
  if(!files.length || (external&&!data.root_id))throw Error("请选择文件及其原位置。");
  $("ingest-fields").disabled=true;$("msg").textContent="";
  try{
    let job=requestId?await api("/imports/"+requestId):null;
    if(!job){
      const items=[],dir=external?data.relative.trim().replaceAll("\\","/").replace(/\/+$/u,""):"";
      for(const file of files){
        $("estimate").textContent="正在核对所选文件…";
        items.push({name:dir?dir+"/"+file.name:file.name,size:file.size,sha256:await digest(file)});
      }
      job=await api("/imports",{name:data.name,folder:data.folder||null,root_id:external?data.root_id:null,source_mode:data.source_mode,files:items},"POST",assetRequestKey);
      requestId=job.id;
    }
    if(!external && job.state!=="committed"){
      for(const part of job.files){
        const file=files[part.idx];
        for(let offset=part.offset;offset<file.size;){
          const slice=file.slice(offset,offset+chunkSize);
          const response=await fetch("/api/v2/imports/"+job.id+"/files/"+part.idx+"/chunks/"+offset,{
            method:"PUT",headers:{"X-Library-Request":"1","X-Library-Instance":instanceId,"X-Chunk-SHA256":await digest(slice)},body:slice});
          const result=await response.json();if(!response.ok)throw Error(result.message||result.error);
          offset=result.offset;$("estimate").textContent="正在保存文件 · "+Math.round(offset/file.size*100)+"%";
        }
      }
    }
    const result=await api("/imports/"+job.id+"/commit",{});
    requestId=null;assetRequestKey=newRequestKey();ingest.reset();filesInput.onchange();savedAsset(result.asset_id);
    $("estimate").textContent=external?"资产已保存。原文件保留在登记位置。":"资产已保存。原文件已复制到存储库。";
    if(localPage)await refresh();
  }finally{$("ingest-fields").disabled=false;}
}
ingest.onsubmit=guarded(addFiles);
const receive=$("receive-zip"), filePicker=$("package-file");
receive.disabled=true;
receive.onclick=()=>filePicker.click();
const previewPackage=async files=>{
  if(!files.length||receive.disabled)return;
  if(files.length!==1||!/[.]zip$/i.test(files[0].name)){$("msg").textContent="请拖入一个 ZIP 文件。";return;}
  $("msg").textContent="";
  receive.disabled=true;
  try{
    const {openSceneImport}=await import("./scene-import.js");
    currentCatalog=await (await import("./common.js")).api("/info");
    if(section()==="receive"&&location.hash.startsWith("#storage"))
      openSceneImport({...currentCatalog,destinationName:$("identity").textContent},receive,()=>{if(localPage)guarded(()=>refresh())();},files[0],"/library/");
  }catch(err){$("msg").textContent=err.message;}
  finally{receive.disabled=!currentCatalog.can_manage;}
};
filePicker.onchange=()=>{previewPackage([...filePicker.files]);filePicker.value="";};
function acceptFiles(surface,accept){
  surface.ondragover=e=>{e.preventDefault();surface.classList.add("drag");};
  surface.ondragleave=e=>{if(!surface.contains(e.relatedTarget))surface.classList.remove("drag");};
  surface.ondrop=e=>{
    e.preventDefault();surface.classList.remove("drag");
    if(e.dataTransfer.files.length)accept([...e.dataTransfer.files]);
  };
}
acceptFiles($("receive-drop"),previewPackage);
acceptFiles($("ingest-drop"),files=>{if(!$("ingest-fields").disabled)replaceFiles(files);});
const pickFolder=bindFolders(api);
let selectedZip=null, preparedFile=null, locked=false, activePage="", localPage=true;
const zipPath=$("manual").querySelector("input");
function checkDestination(){
  $("prepare").disabled=!!actions[activePage]?.name&&(!$("target").value.trim()||
    (activePage==="restore"&&!selectedZip&&!zipPath.value.trim()));
}
function forgetPlan(){
  checkDestination();
  delete $("progress").dataset.state;
  preparedFile=null;$("plan").textContent="";$("execute").hidden=true;
  if(!locked)$("progress").textContent="";
}
function setFile(file){
  forgetPlan();selectedZip=file||null;$("file-label").textContent=file?.name||"选择 ZIP 文件";
  if(file){zipPath.value="";$("manual").open=false;}
  checkDestination();
}
$("zip-file").onchange=e=>setFile(e.target.files[0]);
zipPath.oninput=()=>{selectedZip=null;$("zip-file").value="";$("file-label").textContent="选择 ZIP 文件";forgetPlan();};
$("operation").oninput=forgetPlan;
const drop=$("drop-zone");
drop.ondragover=e=>{e.preventDefault();if(!locked)drop.classList.add("drag");};
drop.ondragleave=()=>drop.classList.remove("drag");
drop.ondrop=e=>{e.preventDefault();drop.classList.remove("drag");if(locked)return;
  const files=e.dataTransfer.files;
  if(files.length!==1 || !/\.zip$/i.test(files[0].name)){setFile(null);$("msg").textContent="请拖入一个 ZIP 文件。";return;}
  $("msg").textContent="";$("zip-file").value="";setFile(files[0]);
};
function updateTips(){
  const external=mode.value==="referenced";
  $("mode-tip").textContent=external?"库中记录原件的位置和内容校验值。整库备份不含外部原件。":"复制入库，原位置继续保留。整库备份包含这份副本。";
  $("ref-fields").hidden=!external;$("sources").required=external;
  $("commit").disabled=external && !$("sources").value;
  const tips={external:"需要写入权限。览库会在原件文件夹中写入位置标记。",managed:"选择库外空文件夹，今后托管的原件将写入此处。已有原件保留在原位置。",
    cache:"选择库外空文件夹，用于保存可重建的缓存。",backup:"选择库外空文件夹，用于归集备份文件。创建备份时仍需确认 ZIP 的保存位置。",
    workspace:"选择库外空文件夹，用于存放工作副本。更改工作副本不会改写已保存版本。"};
  $("root-tip").textContent=tips[$("root").elements.purpose.value];
}
$("root").onchange=updateTips;updateTips();
$("add-source").onclick=()=>{$("root-details").open=true;$("root").elements.purpose.value="external";updateTips();};
function lock(value){
  locked=value;$("op-fields").disabled=value;$("execute").disabled=value;
}
function navigate(){
  if(!location.hash.startsWith("#storage"))return;
  if(locked && activePage && section()!==activePage){location.replace("#storage/"+activePage);return;}
  if(!localPage && !["locations","import","receive","send"].includes(section())){location.replace("#storage");return;}
  if(activePage===section())return;
  activePage=section();showPage(activePage);
  if(activePage==="locations"){searchTools.disabled=false;searchTools.value="";filterTools();}
  window.scrollTo(0,0);$("msg").textContent="";
  $("target").value="";forgetPlan();$("resume").hidden=pause.hidden=cancel.hidden=true;
  if(job?.kind===activePage)monitor().catch(e=>$("msg").textContent=e.message);
}
window.addEventListener("hashchange",navigate);navigate();
$("operation").onsubmit=guarded(async e=>{
  if(locked)return;
  forgetPlan();$("msg").textContent="";
  const kind=activePage, target=$("target").value.trim().replace(/^"|"$/g,"");
  if(kind==="restore" && selectedZip){
    preparedFile={file:selectedZip,target};
    $("plan").textContent="将读取 "+selectedZip.name+"（"+fmt(selectedZip.size)+"），检查后创建 "+target;
    $("execute").hidden=false;return;
  }
  const data={type:kind,target};
  if(kind==="restore"){
    data.archive=zipPath.value.trim().replace(/^"|"$/g,"");
    if(!data.archive)throw Error("请选择或拖入整库 ZIP，也可以填写文件路径。");
  }
  lock(true);
  try{
    job=await api("/operations",data);
    $("plan").textContent=kind==="cleanup"?"可释放 "+fmt(job.options.reclaimable):kind==="verify"?"将检查当前存储库的记录和文件。":target+" · 预计需要 "+fmt(job.options.estimated_peak_bytes)+" 可用空间";
    $("execute").hidden=false;
  }finally{lock(false);}
});
async function sendZip({file,target}){
  $("progress").textContent="正在检查保存位置…";
  const input=await api("/storage/zip-input",{target,size:file.size});
  try{
    for(let offset=0;offset<file.size;){
      const response=await fetch("/api/v2/storage/zip-input/"+input.id+"/"+offset,{method:"PUT",headers:{"X-Library-Request":"1","X-Library-Instance":instanceId},body:file.slice(offset,offset+input.chunk)});
      const r=await response.json();if(!response.ok)throw Error(r.message||r.error||"读取 ZIP 失败");
      offset=r.offset;$("progress").textContent="正在读取 ZIP · "+Math.round(offset/file.size*100)+"%";
    }
    $("progress").textContent="正在检查库记录、解包并校验每个文件…";
    const r=await api("/storage/zip-input/"+input.id+"/restore",{target,size:file.size});
    $("progress").textContent=restored(r.target);
  }catch(e){
    await api("/storage/zip-input/"+input.id,undefined,"DELETE").catch(()=>{});
    $("progress").textContent="";throw e;
  }
}
const restored=path=>"已创建独立存储库："+path+"。要使用它，请在览库桌面设置中点「选择已有库…」，选择这个文件夹，再点「应用」。";
async function monitor(){
  if(!job?.id)return;
  const current=await api("/operations/"+job.id);
  if(current.id!==job.id)return;
  job=current;if(job.kind!==activePage)return;
  const running=["running","pausing"].includes(job.state);
  lock(running);const r=job.result;
  const messages={running:"正在处理…",pausing:"正在暂停…",paused:"已暂停",failed_recoverable:"操作未完成",cancelled:"已取消",committed:"已完成",preflight:""};
  let message=messages[job.state]||"";
  if(job.state==="committed"){
    if(job.kind==="restore")message=restored(job.options.target);
    if(job.kind==="verify")message="检查完成，"+r.objects_verified+" 个库内文件均与入库记录一致。";
    if(job.kind==="backup")message="ZIP 已保存到 "+r.archive;
    if(job.kind==="migrate")message="新库在 "+r.active_root+"。旧库只读。请在桌面设置点「选择已有库…」，选择新位置并点「应用」。";
    if(job.kind==="cleanup")message="已释放 "+fmt(r.freed||0);
  }else if(r.message)message+=" · "+r.message;
  else if(r.bytes_processed)message+=" "+fmt(r.bytes_processed);
  if(job.state!=="preflight")$("plan").textContent="";
  $("progress").dataset.state=job.state;
  $("progress").textContent=message;
  pause.hidden=!(job.state==="running"&&["backup","migrate"].includes(job.kind)&&["prepared","copying"].includes(job.stage));
  cancel.hidden=!(["paused","failed_recoverable"].includes(job.state)&&job.stage!=="switching");
  $("resume").hidden=!["paused","failed_recoverable"].includes(job.state);
  if(!running){clearInterval(interval);if(job.state==="committed")sessionStorage.removeItem("storage-job");}
}
async function begin(action){
  if(!job?.id)return;
  await api("/operations/"+job.id+"/actions",{action});sessionStorage.setItem("storage-job",job.id);
  $("execute").hidden=$("resume").hidden=true;clearInterval(interval);interval=setInterval(guarded(monitor),1000);await monitor();
}
$("execute").onclick=guarded(async()=>{
  if(locked)return;
  if(!preparedFile){await begin("execute");return;}
  const input=preparedFile;preparedFile=null;$("plan").textContent="";lock(true);$("execute").hidden=true;
  try{await sendZip(input);}finally{lock(false);}
});
$("resume").onclick=guarded(()=>begin("resume"));
await guarded(async()=>{
  const info=await api("/info");
  const {api:catalogApi,folderOptions}=await import("./common.js");
  currentCatalog=await catalogApi("/info");
  $("asset-folder").innerHTML=folderOptions(currentCatalog,null);
  $("receive-target").textContent=storageName(info.name);receive.disabled=!currentCatalog.can_manage;
  if(!info.local){
    localPage=false;$("identity").textContent=storageName(info.name);
    document.querySelector(".volume").hidden=true;
    for(const id of ["library-path","copy-path","space-stats","usage-details","library-tools"])$(id).hidden=true;
    document.querySelector(".restore-link").hidden=true;
    mode.querySelector("[value=referenced]").disabled=true;
    $("shared-note").hidden=false;navigate();return;
  }
  await refresh(info);
  const id=sessionStorage.getItem("storage-job");
  if(id){
    job=await api("/operations/"+id);
    if(["running","pausing","paused","failed_recoverable"].includes(job.state)){
      if(location.hash.startsWith("#storage")){history.replaceState(null,"","#storage/"+job.kind);navigate();}await monitor();
      if(locked)interval=setInterval(guarded(monitor),1000);
    }
  }
})();

