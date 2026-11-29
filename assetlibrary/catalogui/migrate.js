import {api} from "./common.js";
const sources=["http://127.0.0.1:8765","http://localhost:8765"];
const origin=document.referrer && new URL(document.referrer).origin;
if(sources.includes(origin) && window.parent!==window){
  const send=payload=>parent.postMessage({catalogMigration:1,...payload},origin);
  const ids=new Map();
  const prefix="browser-v1/"+origin+"/";
  window.addEventListener("message",async event=>{
    if(event.origin!==origin||event.source!==parent||event.data?.catalogMigration!==1)return;
    try{
      if(event.data.groups){
        const info=await api("/info");
        for(const g of event.data.groups){
          const found=info.folders.find(f=>f.name===g.name && f.parent===null);
          const result=found||await api("/folders","POST",{name:g.name,parent:null},prefix+"folder/"+g.id);
          ids.set(g.id,result.id);
        }
      }else if(event.data.asset){
        const a=event.data.asset;
        if(!ids.has(a.groupId))throw new Error("旧资产组无法识别");
        const fd=new FormData();
        const desc=[a.description,a.missing.length?"原登记文件（需补原件）："+a.missing.join("、"):""].filter(Boolean).join("\n");
        fd.append("meta",JSON.stringify({name:a.name,description:desc.slice(0,1500),folder:ids.get(a.groupId),note:"从浏览器原有资料迁入"}));
        for(const f of a.files)fd.append("files",f,f.name);
        await api("/assets","POST",fd,prefix+"asset/"+a.groupId+"/"+a.id);
      }
      send({ok:true});
    }catch(err){send({error:err.message});}
  });
  send({ready:true});
}
