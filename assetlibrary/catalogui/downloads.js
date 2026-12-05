import {api, enc} from "./common.js";
import {downloadZip} from "./vendor/client-zip-2.5.1.js";

function archiveFolder(item, version, used) {
  const name=item.name.replace(/[<>:"/\\|?*\u0000-\u001f]/g,"_").replace(/[. ]+$/,"").slice(0,120);
  const base=(name || "素材")+" V"+version.num;
  let folder=base;
  let n=1;
  while(used.has(folder.toLowerCase()))folder=base+" ("+(++n)+")";
  used.add(folder.toLowerCase());
  return folder;
}

export async function downloadSelection(items, progress) {
  if(items.length===1 && items[0].kind==="scene" && items[0].version){
    const path="/versions/"+enc(items[0].version)+"/scene-package";
    progress("正在核对场景模型");
    await api(path+"?check=1");
    location.assign("/api/v1"+path);
    return 0;
  }
  const folders=new Set();
  let empty=0;
  async function* files(){
    for(const [index,item] of items.entries()){
      progress("正在打包 "+(index+1)+" / "+items.length);
      if(!item.version){empty++;continue;}
      const asset=await api("/assets/"+enc(item.id));
      const version=asset.versions.find(v=>v.id===item.version);
      if(!version)throw new Error("无法读取所选版本："+item.name);
      if(!version.files.length){empty++;continue;}
      const dir=archiveFolder(item,version,folders);
      if(asset.kind==="scene"){
        const url="/api/v1/versions/"+enc(version.id)+"/scene-package";
        await api("/versions/"+enc(version.id)+"/scene-package?check=1");
        const response=await fetch(url);
        if(!response.ok)throw new Error("无法下载完整场景："+item.name);
        yield {name:dir+"/完整场景.zip",input:response,lastModified:new Date(version.created)};
        continue;
      }
      for(const file of version.files){
        const parts=file.name.split("/");
        if(parts.some(part=>!part || part==="." || part===".." || /[\\:\u0000-\u001f]/.test(part))){
          throw new Error("文件路径无法打包："+file.name);
        }
        const res=await fetch("/api/v1/versions/"+enc(version.id)+"/files/"+file.ordinal);
        if(!res.ok)throw new Error("下载失败："+item.name+" / "+file.name+"（"+res.status+"）");
        yield {name:dir+"/"+file.name,input:res,lastModified:new Date(version.created)};
      }
    }
    if(empty===items.length)throw new Error("所选素材还没有可下载的文件。");
  }
  const blob=await downloadZip(files()).blob();
  const link=document.createElement("a");
  link.href=URL.createObjectURL(blob);
  link.download="览库素材-"+(items.length-empty)+"件.zip";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),60000);
  return empty;
}
