import {escape as escapeText,newRequestKey} from "./common.js";
import {openPlacePicker} from "./scene-import-picker.js";
import {zipDirectory,readSceneSelection,previewState,placementTree,fileSize,uniqueBytes} from "./scene-import-preview.js";

export function openSceneImport(info, opener, onImported, file, libraryPath="") {
if(!info?.can_manage || document.querySelector("#scene-import-dialog[open]"))return;
const base={info};
const libraryLabel=info.destinationName?' <b translate="no">'+escapeText(info.destinationName)+'</b>':"";
const listeners = new AbortController();
let originalFile, matchMap={}, requestKey, lastPlan;

const dlg=document.createElement("dialog");
dlg.id="scene-import-dialog";dlg.setAttribute("aria-labelledby","import-heading");
document.body.append(dlg);
const upload=document.createElement("input");upload.type="file";upload.accept=".zip";upload.hidden=true;dlg.append(upload);
const shell=document.createElement("section");shell.className="imp-shell";dlg.append(shell);
const icon=(path,size=18)=>'<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>';
const tray=icon("M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",26);
let draft,run=0,step,modelMap,requires,selected,places,result,openButton;
function btn(action,title,primary=false,disabled=false){return '<button type="button" data-cmd="'+action+'" class="'+(primary?"primary":"secondary")+'" '+(disabled?"disabled":"")+'>'+title+'</button>';}
function reset(){
 step="pick";draft=null;modelMap=new Map();upload.value="";
 places={scenes:null,assets:null};originalFile=null;matchMap={};lastPlan=null;requestKey=null;
}
function frame(sub,body,footer){
 shell.innerHTML='<header class="imp-head"><div><h2 id="import-heading">导入场景</h2><p>'+sub+'</p></div><button type="button" class="imp-x" '+(step==="committing"?"disabled":"")+' aria-label="关闭" data-cmd="close">×</button></header>'+body+'<footer class="imp-foot">'+footer+'</footer>';
}
function pick(message=""){
 reset();
 frame("选择从览库首页下载的 ZIP。",'<div class="imp-body">'+(message?'<p role="alert" class="imp-error">'+escapeText(message)+'</p>':'')+'<div class="imp-drop">'+tray+'<strong>把 ZIP 拖到这里</strong><span>支持场景、独立资产或两者的组合</span>'+btn("choose","选择 ZIP 文件",true)+'</div></div>','<small>确认导入前，ZIP 保留在本机</small>'+btn("close","取消"));
}
function start(button){openButton=button;pick();dlg.showModal();shell.querySelector('[data-cmd=choose]').focus();}
async function load(scenes,file,current){
 const name=file.name,bytes=file.size;
 const models=new Map((scenes.assets||[]).map(asset=>[asset.key,{...asset,uses:[]}]));
 if(!scenes.length&&!models.size)throw Error("这个压缩包没有可导入的场景或资产。");
 for(const [i,s] of scenes.entries())for(const m of s.models){
   const [asset,version]=JSON.parse(m.key);
   const complete=models.get(JSON.stringify([asset,version,"asset"]));
   if(complete){
     m.ownerKey=complete.key;
     if(!complete.uses.includes(i))complete.uses.push(i);
     continue;
   }
   const seen=models.get(m.key);
   if(seen&&(seen.hash!==m.hash||seen.size!==m.size))throw Error("同一模型版本出现不同的文件记录，无法确定应使用哪一份。");
   if(seen&&m.groupPath!==undefined&&seen.groupPath!==undefined&&JSON.stringify(m.groupPath)!==JSON.stringify(seen.groupPath))throw Error("同一资产记录了两个原分组，请核对资料包。");
   if(!seen)models.set(m.key,{...m,uses:[i]});
   else {seen.uses.push(i);if(m.groupPath!==undefined)seen.groupPath=m.groupPath;}
 }
 const response=await fetch("/api/v1/scene-import/matches",{
   method:"POST",headers:requestHeaders({"Content-Type":"application/json"}),
   body:JSON.stringify({models:[...models.values()].map(({key,hash,size,files,originKey})=>({key,hash,size,files,originKey}))}),
   signal:listeners.signal
 });
 const data=await response.json();
 if(!response.ok)throw Error(data.error||"无法核对本库中已有的模型。");
 if(current!==run||!dlg.open)return;
 modelMap=models;matchMap=data.matches;originalFile=file;draft=previewState(scenes,name,bytes);step="inspect";
 inspect();
}
async function read(file){
 const current=++run;step="reading";
 frame(escapeText(file.name),'<div class="imp-body"><p role="status">正在读取场景清单…</p><progress aria-label="正在读取文件目录"></progress></div>','<small>在本机解析</small>'+btn("close","取消"));
 try{
   if(file.size>1024**3)throw Error("场景 ZIP 最大支持 1 GiB。");
   const dir=await zipDirectory(file);
   if(dir.has("manifest.json")&&dir.has("library.sqlite3"))throw Error("这是整库备份。导入场景需要从资产首页下载的场景 ZIP。");
   const scenes=await readSceneSelection(file,dir);
   if(!scenes)throw Error("没有找到场景清单，请选择从览库下载的场景 ZIP。");
   if(current===run&&dlg.open)await load(scenes,file,current);
 }catch(e){if(current===run&&dlg.open)pick(e instanceof SyntaxError?"场景清单无法读取。":e.message);}
}
function compute(){
 requires=new Set();
 for(const i of draft.chosen)draft.scenes[i].models.forEach(m=>requires.add(m.ownerKey||m.key));
 selected=[...modelMap.values()].filter(m=>requires.has(m.key)||draft.extra.has(m.key));
}
function stepNav(active){
 return '<nav class="imp-steps" aria-label="导入步骤">'+["选择内容","存放位置"].map((label,i)=>'<span '+(active===i?'aria-current="step"':'')+'><b>'+(i+1)+'</b>'+label+'</span>').join('<i aria-hidden="true">›</i>')+'</nav>';
}
function inspect(){
 compute();const scenesTab=draft.tab==="scenes";
 const rows=scenesTab?draft.scenes.map((s,i)=>'<div class="imp-row"><input type="checkbox" data-s="'+i+'" aria-label="选择 '+escapeText(s.name)+'" '+(draft.chosen.has(i)?"checked":"")+'><details><summary translate="no">'+escapeText(s.name)+'</summary>'+placementTree(s.items,s.models)+'</details><span>'+fileSize(uniqueBytes([...s.sourceFiles,...s.models]))+'</span></div>'):
 [...modelMap.values()].map((m,i)=>'<div class="imp-row"><input type="checkbox" data-m="'+i+'" aria-label="选择 '+escapeText(m.label)+'" '+(requires.has(m.key)?"checked disabled":draft.extra.has(m.key)?"checked":"")+'><details><summary translate="no">'+escapeText(m.label)+'</summary>'+(m.uses.length?'<small>用于以下场景</small><ul>'+m.uses.map(i=>'<li translate="no">'+escapeText(draft.scenes[i].name)+'</li>').join("")+'</ul>':'<small>独立资产</small>')+(m.files?'<ul>'+m.files.map(f=>'<li><span translate="no">'+escapeText(f.name)+'</span> · '+fileSize(f.size)+'</li>').join("")+'</ul>':'')+'</details><span>'+fileSize(m.size)+'</span></div>');
 const all=draft.chosen.size===draft.scenes.length;
 const files=[...selected,...[...draft.chosen].flatMap(i=>draft.scenes[i].sourceFiles)];
 frame('<span translate="no">'+escapeText(draft.file)+'</span> · ZIP '+fileSize(draft.archiveBytes),
 stepNav(0)+'<div class="imp-tabs">'+['scenes','assets'].map((key,i)=>'<button data-cmd="'+key+'" aria-pressed="'+(key===draft.tab)+'">'+(i?'资产':'场景')+' <b>'+(i?modelMap.size:draft.scenes.length)+'</b></button>').join("")+'</div>'+
 '<div class="imp-colhead">'+(scenesTab?'<label><input type="checkbox" data-all '+(all?"checked":"")+'> 全选场景</label>':'<span>场景需要的资产已自动勾选</span>')+'<span>'+(scenesTab?'大小（含引用资产）':'文件大小')+'</span></div><div class="imp-list">'+rows.join("")+'</div>',
 '<div aria-live="polite"><strong>已选 '+draft.chosen.size+' 个场景 · '+selected.length+' 项资产</strong><small>所选文件解包后 '+fileSize(uniqueBytes(files))+'，共用文件只算一次</small></div><div class="imp-actions">'+btn("replace","重选文件")+btn("locations","下一步：存放位置",true,!draft.chosen.size&&!selected.length)+'</div>');
 const box=shell.querySelector('[data-all]');if(box)box.indeterminate=!all&&draft.chosen.size>0;
}
const byId=id=>base.info.folders.find(f=>f.id===id);
const titleFor=key=>key==="scenes"?"场景组":"资产组";
function planned(key){
 const items=key==="scenes"?[...draft.chosen].map(i=>draft.scenes[i]):selected;
 return items.map(item=>{
   const match=key==="assets"?matchMap[item.key]:undefined;
   if(match)return {item,path:byId(match.folder)?.path||[],why:match.extend?"补全本库版本":"本库已有",local:true};
   if(places[key]!==null)return {item,path:places[key],why:"手动指定"};
   if(item.groupPath!==undefined)return {item,path:item.groupPath||[],why:"原分组"};
   return {item,path:[],why:"包内未记录"};
 });
}
function buckets(rows){
 const groups=new Map();
 for(const r of rows){
   const key=JSON.stringify([r.why,r.path]);
   if(!groups.has(key))groups.set(key,{...r,n:0});
   groups.get(key).n++;
 }
 return [...groups.values()];
}
const pathLabel=path=>path.length?path.join(" / "):"未分组";
function groupRow(key){
 const rows=planned(key);
 if(!rows.length)return "";
 const label=titleFor(key),groups=buckets(rows);
 const reused=rows.filter(r=>r.local).length;
 const readonly=reused===rows.length;
 const title=groups.length===1?pathLabel(groups[0].path):readonly?"保留本库的 "+groups.length+" 个分组":"分别放入 "+new Set(rows.map(r=>JSON.stringify(r.path))).size+" 个位置";
 const detail=readonly?"已匹配的资产保留现有位置。":places[key]!==null?"已为新增内容指定位置。":groups.every(g=>g.why==="包内未记录")?"包内未记录这些"+(key==="scenes"?"场景":"资产")+"的分组。":groups.every(g=>g.why==="原分组")?"沿用资料包记录的分组。":"按每项记录确定去向，缺少分组记录的新增项放入未分组。";
 const values=groups.map(g=>'<li><span'+(g.path.length?' translate="no"':'')+'>'+escapeText(pathLabel(g.path))+'</span><small>'+g.n+' · '+g.why+'</small></li>').join("");
 return '<section class="imp-route"><header><h4>'+label+'</h4><span>'+rows.length+(key==="scenes"?" 个场景":" 项资产")+'</span></header><div class="imp-route-line"><div class="imp-route-path"><b'+(groups.length===1&&groups[0].path.length?' translate="no"':'')+'>'+escapeText(title)+'</b><small>'+detail+'</small></div>'+
 (readonly?"":'<div class="imp-route-buttons"><button type="button" class="secondary" data-edit="'+key+'" data-mode="choose">选择分组</button><button type="button" class="secondary" data-edit="'+key+'" data-mode="create"><span aria-hidden="true">＋</span> 新建'+label+'</button></div>')+'</div>'+
 (groups.length>1?'<details class="imp-breakdown"><summary>查看分组明细</summary><ul>'+values+'</ul></details>':'')+(places[key]!==null?'<button class="imp-reset" data-reset="'+key+'">恢复默认去向</button>':'')+'</section>';
}
function locations(errorMessage=""){
 step="locations";
 frame(escapeText(draft.file)+' · '+(draft.archiveBytes?fileSize(draft.archiveBytes):'0 B'),stepNav(1)+'<div class="imp-body imp-locations"><h3>导入后放在哪里？</h3>'+(errorMessage?'<p role="alert" class="imp-error">'+escapeText(errorMessage)+'</p>':'')+groupRow("scenes")+groupRow("assets")+'</div>',
 '<small>确认后添加到当前存储库'+libraryLabel+'</small><div class="imp-actions">'+btn("back","上一步")+btn("commit","确认导入",true)+'</div>');
}
function requestHeaders(extra) {
  return {"X-Library-Request":"1","X-Library-Instance":info.instance_id,...extra};
}
function destination(key) {
  const path=places[key];
  if(path===null) return {mode:"original"};
  if(path.length===0) return {mode:"folder",id:null};
  const samePath=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const existing=info.folders.find(f=>samePath(f.path,path));
  if(existing)return {mode:"folder",id:existing.id};
  const parent=info.folders.find(f=>samePath(f.path,path.slice(0,-1)));
  if(path.length>1&&!parent)throw Error("上级组已改变，请重新选择。");
  return {mode:"new",parent:parent?.id??null,name:path.at(-1)};
}
function transfer(form,progress,status) {
  return new Promise((resolve,reject)=>{
    const xhr=new XMLHttpRequest();
    xhr.open("POST","/api/v1/scene-import");
    for(const [key,value] of Object.entries(requestHeaders({"Idempotency-Key":requestKey})))xhr.setRequestHeader(key,value);
    xhr.responseType="json";
    xhr.upload.onprogress=e=>{
      if(e.lengthComputable){progress.max=e.total;progress.value=e.loaded;status.textContent="正在发送 ZIP · "+Math.floor(100*e.loaded/e.total)+"%";}
    };
    xhr.upload.onload=()=>{progress.removeAttribute("value");status.textContent="正在校验模型并保存场景…";};
    xhr.onload=()=>{
      if(xhr.status>=200&&xhr.status<300&&Array.isArray(xhr.response?.scenes))resolve(xhr.response);
      else reject(Object.assign(new Error(xhr.response?.error||"未收到有效的导入结果。"),{uncertain:xhr.status>=500||!xhr.response}));
    };
    xhr.onerror=()=>reject(Object.assign(new Error("连接中断，尚未收到结果。可以按原选项重试。"),{uncertain:true}));
    xhr.send(form);
  });
}
function showReceipt(data) {
  step="done";
  const reusedScenes=data.reusedScenes||[];
  const sceneList=[...data.scenes,...reusedScenes].sort((a,b)=>a.sourceIndex-b.sourceIndex);
  const assets=[...data.assets,...data.reused];
  const resultLink=(kind,rows)=>{
    if(rows.length===1)return "#/a/"+encodeURIComponent(rows[0].id);
    const folders=new Set(rows.map(r=>r.folder));
    return "#/?kind="+kind+(folders.size===1?"&folder="+encodeURIComponent(rows[0].folder||"unassigned"):"");
  };
 result={scenes:resultLink("scene",sceneList),assets:resultLink("",assets)};
  const ordered=[...draft.chosen].sort((a,b)=>a-b);
  const links=sceneList.map((r,i)=>'<a translate="no" href="'+libraryPath+'#/a/'+encodeURIComponent(r.id)+'">'+escapeText(draft.scenes[r.sourceIndex??ordered[i]].name)+'</a>').join("");
  frame(escapeText(draft.file),'<div class="imp-body imp-result"><h3>导入完成</h3><p>新增 '+data.scenes.length+' 个场景、'+data.assets.length+' 项资产。'+
    ((reusedScenes.length||data.reused.length)?'库中已有 '+reusedScenes.length+' 个场景、'+data.reused.length+' 项资产。':'')+'</p>'+
    (data.completedAssets?.length?'<p>补全已有资产的版本 · '+data.completedAssets.length+'</p>':'')+
    '<p>新增原件占用 '+fileSize(data.newFileBytes||0)+'</p><small>相同文件只保存一份，已有文件不重复占用空间。</small>'+(links?'<details class="imp-receipt"><summary>查看本次导入的场景</summary>'+links+'</details>':'')+'</div>',
    '<small>已保存到当前存储库'+libraryLabel+'</small><div class="imp-actions">'+(assets.length?btn("view-assets","查看资产",!sceneList.length):"")+(sceneList.length?btn("view-scenes","查看场景",true):"")+'</div>');
  for(const link of shell.querySelectorAll(".imp-receipt a"))link.onclick=()=>dlg.close();
}
async function commit(){
  if(step!=="locations"&&step!=="retry")return;
  let plan;
  try{
    plan=JSON.stringify({sceneIndices:[...draft.chosen].sort((a,b)=>a-b),extraModelKeys:[...draft.extra].sort(),
      sceneDestination:destination("scenes"),assetDestination:destination("assets")});
  }catch(e){locations(e.message);return;}
  if(plan!==lastPlan){lastPlan=plan;requestKey=newRequestKey();}
  const form=new FormData();
  form.append("plan",plan);form.append("file",originalFile,originalFile.name);
  step="committing";
  frame(escapeText(draft.file),'<div class="imp-body imp-commit-status"><p role="status">正在发送 ZIP…</p><progress aria-label="导入进度"></progress></div>','<small>完成前请保持此页打开</small>');
  let data;
  try{data=await transfer(form,shell.querySelector("progress"),shell.querySelector("[role=status]"));}
  catch(e){
    if(e.uncertain){
      step="retry";frame(escapeText(draft.file),'<div class="imp-body"><p role="alert">'+escapeText(e.message)+'</p></div>','<small>重试沿用本次请求</small>'+btn("commit","按原选项重试",true));
    }else locations(e.message);
    return;
  }
  showReceipt(data);
  onImported?.();
}
dlg.addEventListener("click",e=>{

 const edit=e.target.closest("#scene-import-dialog [data-edit]");
 if(edit){
   const key=edit.dataset.edit, paths=planned(key).filter(r=>!r.local);
   openPlacePicker({kind:key,mode:edit.dataset.mode,folders:base.info.folders,currentPath:places[key]||(buckets(paths).length===1?paths[0].path:[]),opener:edit,onApply(path){places[key]=path;locations();shell.querySelector('[data-edit="'+key+'"]')?.focus();}});
   return;
 }
 const resetChoice=e.target.closest("#scene-import-dialog [data-reset]");
 if(resetChoice){const key=resetChoice.dataset.reset;places[key]=null;locations();shell.querySelector('[data-edit="'+key+'"]')?.focus();return;}
 const b=e.target.closest("#scene-import-dialog [data-cmd]");if(!b)return;
 switch(b.dataset.cmd){
 case "close":if(step!=="committing")dlg.close();break;
 case "choose":upload.click();break;
 case "replace":pick();break;
 case "locations":locations();(shell.querySelector("[data-edit]")||shell.querySelector("[data-cmd=commit]")).focus();break;
 case "back":step="inspect";inspect();shell.querySelector('[data-cmd=locations]').focus();break;
 case "scenes":case "assets":draft.tab=b.dataset.cmd;inspect();shell.querySelector('[data-cmd="'+draft.tab+'"]').focus();break;
 case "commit":commit();break;
 case "view-scenes":case "view-assets":dlg.close();location.assign(libraryPath+result[b.dataset.cmd.slice(5)]);break;
 }
});
upload.onchange=()=>{if(upload.files[0])read(upload.files[0]);};
dlg.oncancel=e=>{if(step==="committing")e.preventDefault();};
dlg.onclose=()=>{++run;listeners.abort();draft=null;dlg.remove();if(openButton?.isConnected)openButton.focus();};
dlg.addEventListener("change",e=>{
 const t=e.target;if(step!=="inspect")return;
 if(t.hasAttribute("data-all"))draft.chosen=t.checked?new Set(draft.scenes.map((_,i)=>i)):new Set();
 else if(t.hasAttribute("data-s")){const i=Number(t.dataset.s);if(t.checked)draft.chosen.add(i);else draft.chosen.delete(i);}
 else if(t.hasAttribute("data-m")){const key=[...modelMap.keys()][Number(t.dataset.m)];if(t.checked)draft.extra.add(key);else draft.extra.delete(key);}
 else return;
 const y=shell.querySelector(".imp-list").scrollTop;
 const att=t.hasAttribute("data-all")?"data-all":t.hasAttribute("data-m")?"data-m":"data-s";
 inspect();shell.querySelector(".imp-list").scrollTop=y;shell.querySelector("["+att+'="'+t.getAttribute(att)+'"]')?.focus({preventScroll:true});
});
for(const type of ["dragover","drop"])window.addEventListener(type,e=>{
 if(!dlg.open||!e.dataTransfer?.types.includes("Files"))return;
 e.preventDefault();
 if(!dlg.open||step!=="pick")return;
 if(type==="dragover"){e.dataTransfer.dropEffect="copy";shell.querySelector(".imp-drop")?.classList.add("over");}
 else if(e.dataTransfer.files.length===1)read(e.dataTransfer.files[0]);else pick("请一次选择一个场景 ZIP。");
},{signal:listeners.signal});
dlg.addEventListener("dragleave",e=>{if(!dlg.contains(e.relatedTarget))shell.querySelector(".imp-drop")?.classList.remove("over");});
start(opener);
if(file)read(file);
}
