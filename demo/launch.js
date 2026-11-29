import {legacyAssets} from "./library-data.js";
const target="http://"+(location.hostname==="localhost"?"localhost":"127.0.0.1")+":8786";
const message=document.querySelector("#state");
const open=document.querySelector("#open");
open.href=target+"/";
const response=req=>new Promise((ok,fail)=>{req.onsuccess=()=>ok(req.result);req.onerror=()=>fail(req.error);});
const seeds=new Set(["mechanics/roller","mechanics/actuator","mechanics/sensor","water/buffer","water/gate-photo","water/gate-film"]);
async function oldData(){
  const old=legacyAssets();
  const previousDefaults=legacyAssets(window.initialState());
  let groups=[],assets=[],db;
  if(!indexedDB.databases || (await indexedDB.databases()).some(x=>x.name==="asset-team.library")) {
    const req=indexedDB.open("asset-team.library");
    req.onupgradeneeded=()=>req.transaction.abort();
    try{db=await response(req);}catch(err){if(err?.name!=="AbortError")throw err;}
  }
  if(db){
    const tx=db.transaction(["groups","assets"]);
    [groups,assets]=await Promise.all([response(tx.objectStore("groups").getAll()),response(tx.objectStore("assets").getAll())]);
    assets=assets.filter(a=>!seeds.has(a.groupId+"/"+a.id)||a.changed||a.files.some(f=>f.blobKey));
  }
  for(const item of old){
    const stock=previousDefaults.find(x=>x.group.id===item.group.id && x.group.name===item.group.name);
    if(!groups.some(g=>g.id===item.group.id))groups.push(item.group);
    for(const a of item.assets){
      if(stock?.assets.some(s=>JSON.stringify(s)===JSON.stringify(a)))continue;
      if(!assets.some(x=>x.id===a.id&&x.groupId===a.groupId))assets.push(a);
    }
  }
  groups=groups.filter(g=>!["mechanics","water"].includes(g.id)||assets.some(a=>a.groupId===g.id));
  return {groups,assets,db};
}
async function prepare(a,db){
  const files=[],missing=[],seen=new Set();
  for(const f of a.files||[]){
    let blob;
    if(f.blobKey && db)blob=await response(db.transaction("blobs").objectStore("blobs").get(f.blobKey));
    else if(f.src){
      const url=new URL(f.src,location.href);
      if(url.origin===location.origin && (url.pathname.includes("/demo/media/")||url.pathname.includes("/assetlibrary/demo/"))){
        const res=await fetch(url);
        if(res.ok)blob=await res.blob();
      }
    }
    if(!blob){if(!f.node)missing.push(f.name);continue;}
    let name=f.name, n=1;
    while(seen.has(name.toLowerCase()))name=(++n)+"/"+f.name;
    seen.add(name.toLowerCase());
    files.push(new File([blob],name,{type:blob.type}));
  }
  if(a.posterKey && db){
    const poster=await response(db.transaction("blobs").objectStore("blobs").get(a.posterKey));
    if(poster&&!seen.has("预览图.png"))files.push(new File([poster],"预览图.png",{type:poster.type}));
  }
  const referenced=(a.files||[]).filter(f=>f.legacy);
  if(referenced.length){
    let name="旧登记清单.json";
    while(seen.has(name.toLowerCase()))name="_"+name;
    const entries=referenced.map(f=>({名称:f.name,用途:f.label,类型:f.node?"模型内节点":f.kind,
      字节数:f.bytes,SHA256:f.sha256,所属模型:f.model}));
    files.push(new File([JSON.stringify(entries,null,2)],name,{type:"application/json"}));
  }
  return {id:a.id,groupId:a.groupId,name:a.name,description:a.description||"",files,missing};
}
async function start(){
  const {groups,assets,db}=await oldData();
  if(!groups.length && !assets.length){
    const ping=new Image();ping.onload=()=>location.replace(target+"/");ping.onerror=()=>message.textContent="本机素材库服务尚未启动。打开桌面启动器后可进入素材库。";ping.src=target+"/static/icon.png";
    return;
  }
  message.textContent="正在把此浏览器中已有的素材复制到本机文件库…";
  const frame=document.createElement("iframe");frame.hidden=true;
  let resolve, reject;
  const listen=e=>{
    if(e.origin!==target||e.source!==frame.contentWindow||e.data?.catalogMigration!==1)return;
    if(e.data.error)reject?.(new Error(e.data.error));else resolve?.(e.data);
  };
  window.addEventListener("message",listen);
  function wait(send){
    return new Promise((ok,fail)=>{
      const timer=setTimeout(()=>fail(new Error("本机素材库未响应。旧资料仍保存在此浏览器中。")),30000);
      resolve=v=>{clearTimeout(timer);ok(v);};reject=e=>{clearTimeout(timer);fail(e);};
      send();
    });
  }
  try{
    await wait(()=>{frame.src=target+"/library-ui/migrate.html";document.body.append(frame);});
    const post=payload=>wait(()=>frame.contentWindow.postMessage({catalogMigration:1,...payload},target));
    await post({groups});
    for(const a of assets)await post({asset:await prepare(a,db)});
    location.replace(target+"/");
  }finally{db?.close();window.removeEventListener("message",listen);frame.remove();}
}
start().catch(err=>{message.textContent="旧素材迁移未完成。"+err.message;});
