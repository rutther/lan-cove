import {escape as esc} from "./common.js";
// Read the directories and scene manifests. Model bytes stay in the selected file.
async function zipDirectory(blob) {
  const tail = new DataView(await blob.slice(Math.max(0, blob.size - 65557)).arrayBuffer());
  let end = tail.byteLength - 22;
  while (end >= 0 && !(tail.getUint32(end, true) === 0x06054b50 &&
    end + 22 + tail.getUint16(end + 20, true) === tail.byteLength)) end--;
  if (end < 0) throw Error("没有找到 ZIP 文件目录。");
  const offset = tail.getUint32(end + 16, true), bytes = tail.getUint32(end + 12, true);
  if (bytes > 8 * 1024 * 1024 || offset + bytes > blob.size) throw Error("这个 ZIP 的目录大小或格式超出预览范围。");
  const data = new DataView(await blob.slice(offset, offset + bytes).arrayBuffer());
  const entries = new Map();
  for (let i = 0; i < bytes;) {
    if (i + 46 > bytes || data.getUint32(i, true) !== 0x02014b50) throw Error("ZIP 目录不完整。");
    const length = data.getUint16(i + 28,true), extra = data.getUint16(i + 30,true), comment = data.getUint16(i + 32,true);
    if (i + 46 + length + extra + comment > bytes) throw Error("ZIP 条目不完整。");
    const name = new TextDecoder().decode(new Uint8Array(data.buffer,i + 46,length));
    if (entries.has(name)) throw Error("包内存在重名条目，无法确定应读取哪一份。");
    entries.set(name,{name,method:data.getUint16(i+10,true),encrypted:!!(data.getUint16(i+8,true)&1),size:data.getUint32(i+24,true),compressed:data.getUint32(i+20,true),offset:data.getUint32(i+42,true)});
    i += 46 + length + extra + comment;
  }
  return entries;
}

async function storedSlice(blob, entry) {
  if (entry.encrypted || entry.method !== 0 || entry.size !== entry.compressed) throw Error("仅支持直接预览览库原样下载的场景 ZIP。");
  const h = new DataView(await blob.slice(entry.offset,entry.offset+30).arrayBuffer());
  if (h.byteLength < 30 || h.getUint32(0,true) !== 0x04034b50) throw Error("文件头不完整。");
  const start = entry.offset + 30 + h.getUint16(26,true) + h.getUint16(28,true);
  if (start + entry.size > blob.size) throw Error("ZIP 文件不完整。");
  return blob.slice(start,start+entry.size);
}

function readGroupPath(path) {
  if (path===null) return null;
  if (!Array.isArray(path) || !path.length || path.length>32 || path.some(name=>
    typeof name!=="string" || !name.trim() || name!==name.trim() || [...name].length>100 ||
    name==="." || name===".." || /[/\\\x00-\x1f\x7f]/.test(name))) {
    throw Error("ZIP 中的分组路径无效，请检查分组名称和层级。");
  }
  return path;
}

function validateGroupColors(path, colors) {
  if (!path || !Array.isArray(colors) || colors.length !== path.length ||
      colors.some(color => color !== null && (typeof color !== "string" || !/^#[a-f0-9]{6}$/i.test(color)))) {
    throw Error("ZIP 中的分组颜色无效或与路径不对应。");
  }
}

async function sourceDigest(part) {
  if(globalThis.crypto?.subtle){
    const bytes=new Uint8Array(await crypto.subtle.digest("SHA-256",await part.arrayBuffer()));
    return [...bytes].map(c=>c.toString(16).padStart(2,"0")).join("");
  }
  // Browsers omit Web Crypto on plain HTTP LAN addresses. Hash legacy attachments in small chunks there.
  if(!globalThis.sha256)await import("./vendor/js-sha256-0.11.1.js");
  const digest=globalThis.sha256.create();
  const reader=part.stream().getReader();
  try{
    for(;;){
      const chunk=await reader.read();
      if(chunk.done)break;
      digest.update(chunk.value);
    }
  }finally{reader.releaseLock();}
  return digest.hex();
}

async function readScene(blob, entries, name) {
  const manifest = entries.get("scene-package.json");
  if (!manifest || manifest.size > 4 * 1024 * 1024) throw Error("找不到可读取的场景清单。");
  const scene = JSON.parse(await (await storedSlice(blob,manifest)).text());
  if (scene?.format !== "asset-team.scene/1" || !Array.isArray(scene.instances) || !scene.instances.length || scene.instances.length>512) throw Error("场景清单需要包含 1 至 512 个部件。");
  const groups=scene.storageGroups;
  const record=value=>value!==null && typeof value==="object" && !Array.isArray(value);
  if(groups!==undefined && (!record(groups) || (groups.assets!==undefined && !record(groups.assets)))) {
    throw Error("ZIP 中的分组清单格式无效。");
  }
  const scenePath=groups?.scene===undefined?undefined:readGroupPath(groups.scene);
  const assetPaths=new Map(Object.entries(groups?.assets??{}).map(([key,path])=>[key,readGroupPath(path)]));
  const colors = groups?.colors;
  if (colors !== undefined) {
    if (!record(colors) || (colors.assets !== undefined && !record(colors.assets))) throw Error("ZIP 中的分组颜色清单无效。");
    if (colors.scene !== undefined) validateGroupColors(scenePath, colors.scene);
    for (const [key, palette] of Object.entries(colors.assets || {})) validateGroupColors(assetPaths.get(key), palette);
  }
  const models = new Map();
  const items = scene.instances.map(i => {
    if (!i || typeof i.name!=="string" || !i.name.trim() || (i.systemPath!==undefined && (!Array.isArray(i.systemPath) || i.systemPath.length>16 || i.systemPath.some(s=>typeof s!=="string" || !s.trim())))) {
      throw Error("场景中有无效的部件名称或层级。");
    }
    const entry = entries.get(i.file);
    if (!entry || !/^models\/[a-f0-9]{64}\.glb$/.test(i.file)) throw Error("场景所需的模型文件缺失。");
    const key = JSON.stringify([i.asset,i.version,i.ordinal]);
    if (!models.has(key)) models.set(key,{key,label:scene.modelAssets?.[key]?.name||i.name,originKey:scene.modelAssets?.[key]?.originKey,
      hash:i.file.slice(7,-4),size:entry.size,groupPath:assetPaths.get(key),groupColors:colors?.assets?.[key]});
    else if(models.get(key).hash!==i.file.slice(7,-4)) throw Error("同一项资产引用了不同的模型文件，请重新下载场景包。");
    return {key,label:i.name,path:Array.isArray(i.systemPath)?i.systemPath.map(String):[]};
  });
  const sourceFiles=[];
  const sourceEntries=[...entries.values()].filter(e=>e.name.startsWith("source/")&&!e.name.endsWith("/"));
  const listed=new Map((scene.sourceFiles||[]).map(f=>[f.name,f]));
  for(const entry of sourceEntries){
    const known=listed.get(entry.name.slice(7));
    let hash=known?.hash;
    if(known && (known.size!==entry.size || !/^[a-f0-9]{64}$/.test(hash)))throw Error("场景附件与文件目录不一致。");
    if(!known){
      hash=await sourceDigest(await storedSlice(blob,entry));
    }
    sourceFiles.push({hash,size:entry.size});
  }
  const source = uniqueBytes(sourceFiles);
  if([...assetPaths.keys()].some(key=>!models.has(key))) throw Error("分组清单中有无法对应到模型的资产。");
  return {name:scene.sceneName||name,source,sourceFiles,models:[...models.values()],items,groupPath:scenePath,groupColors:colors?.scene};
}

async function readSceneSelection(file, entries) {
  if (entries.has("scene-package.json")) return [await readScene(file,entries,file.name.replace(/\.zip$/i,""))];
  const members = [...entries.values()].filter(e => !e.name.endsWith("/"));
  const index = entries.get("selection-package.json");
  if (!index && !members.some(e=>e.name.endsWith("/完整场景.zip"))) return null;
  if (index && index.size>8*1024**2) throw Error("所选条目清单过大。");
  const spec = index ? JSON.parse(await (await storedSlice(file,index)).text()) : {
    format:"lancove.selection/1",assets:[],scenes:members.map(e=>({path:e.name,name:e.name.slice(0,-"/完整场景.zip".length)}))
  };
  if(spec?.format!=="lancove.selection/1" || !Array.isArray(spec.assets) || !Array.isArray(spec.scenes) ||
     spec.assets.length+spec.scenes.length<1 || spec.assets.length+spec.scenes.length>400) throw Error("所选条目清单无效。");
  const scenes=[];
  const used=new Set(index?[index.name]:[]);
  for (const record of spec.scenes) {
    const member=entries.get(record?.path);
    if(!member || used.has(member.name) || !member.name.endsWith("/完整场景.zip") || typeof record.name!=="string" || !record.name.trim()) {
      throw Error("包中缺少可对应的场景或资产清单。请从新版览库重新下载。");
    }
    used.add(member.name);
    const inner=await storedSlice(file,member);
    scenes.push(await readScene(inner,await zipDirectory(inner),record.name));
  }
  const references=new Map();
  for(const scene of scenes)for(const model of scene.models){
    const previous=references.get(model.key);
    if(previous && (previous.hash!==model.hash || previous.size!==model.size)) {
      throw Error("多个场景中同一资产版本的文件信息不一致。");
    }
    if(previous?.groupPath!==undefined && model.groupPath!==undefined &&
       JSON.stringify(previous.groupPath)!==JSON.stringify(model.groupPath)) {
      throw Error("多个场景中同一资产的原分组记录不一致。");
    }
    if(!previous || model.groupPath!==undefined) references.set(model.key,model);
  }
  for(const scene of scenes)for(const model of scene.models)model.groupPath=references.get(model.key).groupPath;
  const complete=new Map();
  for(const a of spec.assets){
    if(!a || ![a.asset,a.version].every(v=>typeof v==="string" && /^[a-zA-Z0-9_-]{1,80}$/.test(v)) ||
       typeof a.name!=="string" || !a.name.trim() || typeof a.dir!=="string" || a.dir.includes("/") ||
       !Array.isArray(a.files) || !a.files.length || a.files.length>128) throw Error("独立资产清单无效。");
    const key=JSON.stringify([a.asset,a.version,"asset"]);
    if(complete.has(key))throw Error("独立资产记录重复。");
    const groupPath=a.groupPath===undefined?undefined:readGroupPath(a.groupPath);
    if(a.colors?.length || (groupPath && a.colors!==undefined))validateGroupColors(groupPath,a.colors);
    for(const [ordinal,f] of a.files.entries()){
      const path=a.dir+"/"+f?.name, entry=entries.get(path);
      if(!entry || used.has(path) || !/^[a-f0-9]{64}$/.test(f.hash) || entry.size!==f.size)throw Error("独立资产与 ZIP 内文件不一致。");
      used.add(path);
      const dependency=references.get(JSON.stringify([a.asset,a.version,ordinal]));
      if(dependency && (dependency.hash!==f.hash || dependency.size!==f.size))throw Error("独立资产与场景引用的文件不一致。");
    }
    complete.set(key,{key,label:a.name,kind:a.kind,groupPath,groupColors:a.colors,originKey:a.originKey,files:a.files,size:uniqueBytes(a.files)});
  }
  if(used.size!==members.length)throw Error("场景包还含未登记的条目。");
  scenes.assets=[...complete.values()];
  return scenes;
}

function previewState(scenes,name,bytes) {
  return {scenes,file:name,archiveBytes:bytes,chosen:new Set(scenes.map((_,i)=>i)),
    extra:new Set((scenes.assets||[]).map(m=>m.key)),tab:scenes.length?"scenes":"assets"};
}

function fileSize(n) {
  if (n<1000) return n+" B";
  const units=["KB","MB","GB","TB"];
  let i=0; n/=1000;
  while(i<units.length-1 && n>=1000){n/=1000;i++;}
  return n.toLocaleString("zh-CN",{maximumFractionDigits:n<10?2:1})+" "+units[i];
}

function uniqueBytes(models) {
  return [...new Map(models.flatMap(m=>m.files||[m]).map(m=>[m.hash,m.size])).values()].reduce((s,n)=>s+n,0);
}

function placementTree(items,models=[]) {
  const indexed=new Map(models.map(m=>[m.key,m]));
  const nodeData=()=>({children:new Map(),labels:new Map(),files:new Map()});
  const root=nodeData();
  for(const item of items){
    let node=root;
    for(const part of item.path){
      if(!node.children.has(part))node.children.set(part,nodeData());
      node=node.children.get(part);
      const m=indexed.get(item.key);
      if(m)node.files.set(m.hash,m.size);
    }
    const identity=JSON.stringify([item.key,item.label]);
    const placement=node.labels.get(identity)||{label:item.label,count:0,model:indexed.get(item.key)};
    placement.count++;
    node.labels.set(identity,placement);
  }
  function branch(node) {
    return '<ul>'+[...node.children].map(([name,sub])=>'<li><details><summary><span translate="no">'+esc(name)+'</span> · '+fileSize([...sub.files.values()].reduce((a,b)=>a+b,0))+'</summary>'+branch(sub)+'</details></li>').join("")+
      [...node.labels.values()].map(({label,count,model})=>'<li><span translate="no">'+esc(label)+'</span>'+
        (count>1?' × '+count:'')+(model?' · '+fileSize(model.size):'')+'</li>').join("")+'</ul>';
  }
  return branch(root);
}


export {zipDirectory,readSceneSelection,previewState,placementTree,fileSize,uniqueBytes};
