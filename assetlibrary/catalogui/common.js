export const $ = s => document.querySelector(s);
export function versionLabel(info){
  return "v"+info.version+(info.revision?" "+info.revision:"")+(info.build_number?" · #"+info.build_number:"")+(info.development_checkout?" · 开发版":"");
}
export const escape = v => String(v ?? "").replace(/[&<>"']/g, x => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[x]);
export const enc = encodeURIComponent;
export function fmt(n) {
  if(n==null)return "—";
  const units=["B","KB","MB","GB","TB"];
  let value=n,index=0;
  while(value>=1000 && index<units.length-1){value/=1000;index++;}
  return (index?value.toFixed(1):value)+" "+units[index];
}
export const date = s => s ? new Date(s).toLocaleDateString(window.LanCoveI18n?.language||"zh-CN") : "";
let instanceId;
export async function api(path, method="GET", payload, key) {
  const headers = {"X-Library-Request":"1"};
  if (instanceId) headers["X-Library-Instance"]=instanceId;
  if (key) headers["Idempotency-Key"]=key;
  let body;
  if (payload instanceof FormData) body=payload;
  else if (payload !== undefined) {headers["Content-Type"]="application/json";body=JSON.stringify(payload);}
  const res=await fetch("/api/v1"+path,{method,body,headers,cache:"no-store"});
  const value=await res.json();
  if (!res.ok) throw Object.assign(new Error(value.error || ("请求失败 "+res.status)),{status:res.status});
  if (path==="/info") instanceId ??= value.instance_id;
  return value;
}
let timeout;
export function notify(msg) {
  $("#notice").textContent=msg;
  clearTimeout(timeout);
  timeout=setTimeout(()=>$("#notice").textContent="",3300);
}
const folderIndexes=new WeakMap();
export function folderTrail(info,id) {
  let index=folderIndexes.get(info.folders);
  if(!index) {
    index=new Map(info.folders.map(f=>[f.id,f]));
    folderIndexes.set(info.folders,index);
  }
  const path=[], seen=new Set();
  while(id && !seen.has(id)) {
    const f=index.get(id);
    if(!f) break;
    seen.add(id);path.unshift(f);id=f.parent;
  }
  return path;
}
export function folderPath(info,id) {
  return folderTrail(info,id).map(f=>f.name).join(" / ");
}
export function folderOptions(info,selected,rootLabel="未分组",showUnassigned=false) {
  const options=info.folders.map(f=>({id:f.id,path:folderPath(info,f.id)}));
  options.sort((a,b)=>a.path.localeCompare(b.path,"zh-CN"));
  const unassigned=showUnassigned?'<option value="unassigned"'+(selected==="unassigned"?" selected":"")+'>未分组</option>':"";
  return '<option value="">'+escape(rootLabel)+'</option>'+unassigned+options.map(f=>
    '<option translate="no" value="'+escape(f.id)+'" '+(selected===f.id?"selected":"")+'>'+escape(f.path)+'</option>').join("");
}
export async function copy(value) {
  try {await navigator.clipboard.writeText(value);notify("已复制文件路径");}
  catch {notify("请选中路径并复制");}
}

export function newRequestKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
}

export function atDirectory(path,item){
  if(!item.source || item.assetId?.includes("~"))return path;
  if(!item.binding)throw new Error("此目录需要先验证身份。");
  return path+(path.includes("?")?"&":"?")+new URLSearchParams({directory:item.source,binding:item.binding});
}

// Old installations used the product name as a placeholder. Keep identities and paths intact.
export function storageName(name,root) {
  const legacy=value=>!value || value==="览库资料库" || value==="览库存储库";
  if(!legacy(name))return name;
  const folder=root?.split(/[\\/]/).filter(Boolean).pop();
  return legacy(folder)?"默认存储库":folder;
}
