import {api, enc, atDirectory} from "./common.js";
import {downloadZip} from "./vendor/client-zip-2.5.1.js";

function archiveFolder(item, version, used) {
  const name=item.name.replace(/[<>:"/\\|?*\u0000-\u001f]/g,"_").replace(/[. ]+$/,"").slice(0,120);
  const base=(name || "资产")+" V"+version.num;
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
    await api(atDirectory(path+"?check=1",items[0]));
    location.assign("/api/v1"+atDirectory(path,items[0]));
    return 0;
  }
  const folders=new Set();
  const inventory={format:"lancove.selection/1",scenes:[],assets:[]};
  const indexes=new Map();
  let empty=0;
  async function* files(){
    for(const [index,item] of items.entries()){
      progress("正在打包 "+(index+1)+" / "+items.length);
      if(!item.version){empty++;continue;}
      const source=item.source||"";
      if(!item.groupTrail&&!indexes.has(source)){
        const info=await api(atDirectory("/info",item));
        indexes.set(source,new Map(info.folders.map(group=>[group.id,group])));
      }
      const groups=indexes.get(source);
      const asset=await api(atDirectory("/assets/"+enc(item.assetId||item.id),item));
      const version=asset.versions.find(v=>v.id===item.version);
      if(!version)throw new Error("无法读取所选版本："+item.name);
      const originals=version.transfer_files??version.files;
      if(!originals.length){empty++;continue;}
      const dir=archiveFolder(item,version,folders);
      if(asset.kind==="scene"){
        const url="/api/v1/versions/"+enc(version.id)+"/scene-package";
        await api(atDirectory("/versions/"+enc(version.id)+"/scene-package?check=1",item));
        const response=await fetch(atDirectory(url,item));
        if(!response.ok)throw new Error("无法下载完整场景："+item.name);
        const path=dir+"/完整场景.zip";
        inventory.scenes.push({path,name:asset.name,source,version:version.id});
        yield {name:path,input:response,lastModified:new Date(version.created)};
        continue;
      }
      const branch=item.groupTrail||[];
      if(!item.groupTrail){
        const seen=new Set();
        for(let group=groups.get(asset.folder);group&&!seen.has(group.id);group=groups.get(group.parent)){
          seen.add(group.id);branch.unshift(group);
        }
      }
      let inherited=false;
      const colors=branch.map(group=>{
        const color=group.color || (inherited?null:group.automatic_color) || null;
        inherited ||= Boolean(group.color);
        return color;
      });
      inventory.assets.push({source,asset:asset.id,version:version.id,kind:asset.kind,name:asset.name,dir,
        originKey:version.transfer_origin,
        groupPath:branch.length?branch.map(group=>group.name):null,colors,
        files:originals.map(f=>({name:f.name,hash:f.digest,size:f.size}))});
      for(const file of originals){
        const parts=file.name.split("/");
        if(parts.some(part=>!part || part==="." || part===".." || /[\\:\u0000-\u001f]/.test(part))){
          throw new Error("文件路径无法打包："+file.name);
        }
        const res=await fetch(atDirectory("/api/v1/versions/"+enc(version.id)+"/files/"+file.ordinal+(version.transfer_files?"?original=1":""),item));
        if(!res.ok){
          const issue=await res.json().catch(()=>({}));
          throw new Error(item.name+" / "+file.name+" · "+(issue.error||"HTTP "+res.status));
        }
        yield {name:dir+"/"+file.name,input:res,lastModified:new Date(version.created)};
      }
    }
    if(empty===items.length)throw new Error("所选资产还没有可下载的文件。");
    yield {name:"selection-package.json",input:JSON.stringify(inventory)};
  }
  const blob=await downloadZip(files()).blob();
  const link=document.createElement("a");
  link.href=URL.createObjectURL(blob);
  link.download="览库资产-"+(items.length-empty)+"件.zip";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),60000);
  return empty;
}
