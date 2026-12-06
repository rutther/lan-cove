const $=id=>document.getElementById(id);
let pending,job,interval,instanceId;
let scanGeneration=0;
const fmt=n=>new Intl.NumberFormat("zh-CN",{maximumFractionDigits:1}).format(n/1024/1024)+" MiB";
async function api(path,data,method) {
  const response=await fetch("/api/v2"+path,{method:method || (data===undefined?"GET":"POST"),
    headers:{...(instanceId?{"X-Library-Instance":instanceId}:{}),"Content-Type":"application/json","X-Library-Request":"1"},body:data===undefined?undefined:JSON.stringify(data)});
  const r=await response.json();if(!response.ok)throw Error(r.message||r.error);
  if(path==="/info") instanceId ??= r.instance_id;
  return r;
}
function guarded(fn){return async e=>{e?.preventDefault();try{await fn(e);}catch(err){$("msg").textContent=err.message;}};}
const pause=document.createElement("button"),cancel=document.createElement("button");
pause.textContent="暂停作业";cancel.textContent="取消作业";pause.hidden=cancel.hidden=true;
$("resume").after(pause,cancel);
pause.onclick=guarded(()=>begin("pause"));cancel.onclick=guarded(()=>begin("cancel"));
$("source-note").onsubmit=guarded(async e=>{
  const data=Object.fromEntries(new FormData(e.target));
  const entry=await api("/imports",{...data,kind:"other",source_mode:"source_only",files:[]});
  await api("/imports/"+entry.id+"/commit",{});e.target.reset();
  $("msg").textContent="已登记出处，可在素材库中按名称或出处查找。";
});
async function refresh(info){
  info ??= await api("/info");
  const [r,u]=await Promise.all([api("/roots"),api("/storage/usage")]);
  $("identity").textContent=info.name+" · "+r.library_root+" · 可用 "+fmt(r.free);
  $("usage").textContent="托管原件 "+fmt(u.managed_bytes)+"　作品引用 "+fmt(u.work_logical)+"　回收站引用 "+fmt(u.trash_logical)+"　备份 "+fmt(u.backup_bytes)+"　缓存 "+fmt(u.cache_bytes);
  $("roots").replaceChildren();$("sources").replaceChildren();
  const names={managed:"新增原件",external:"外部原件",cache:"缓存",backup:"备份",workspace:"工作副本"};
  for(const row of r.items){
    const p=document.createElement("p");p.className="path";
    p.textContent=[row.name,names[row.purpose],row.location||"位置待重连",row.online?"在线":"离线"].join(" · ");$("roots").append(p);
    if(row.purpose==="external"&&row.online)$("sources").add(new Option(row.name,row.id));
    if(!row.online){const b=document.createElement("button");b.textContent="重新定位";b.onclick=guarded(async()=>{
      const path=prompt("原目录目前的完整路径");if(path){await api("/roots/"+row.id+"/relink",{path});await refresh();}
    });p.append(" ",b);}
  }
}
$("root").onsubmit=guarded(async e=>{await api("/roots",Object.fromEntries(new FormData(e.target)));e.target.reset();await refresh();});
function invalidateScan(){
  scanGeneration++;
  pending=undefined;
  $("commit").hidden=true;
  $("estimate").textContent="";
}
$("ingest").addEventListener("input",invalidateScan);
$("ingest").addEventListener("change",invalidateScan);
$("ingest").onsubmit=guarded(async e=>{
  invalidateScan();
  const generation=scanGeneration;
  const data=Object.fromEntries(new FormData(e.target));$("msg").textContent="正在检查原文件…";
  const scan=await api("/roots/"+data.root_id+"/inventory",{relative:data.relative});
  if(generation!==scanGeneration)return;
  pending={...data,files:scan.files};$("estimate").textContent=scan.files.length+" 个文件 · "+fmt(scan.bytes);
  $("commit").hidden=!scan.files.length;$("msg").textContent="";
});
$("commit").onclick=guarded(async()=>{if(!pending)return;$("commit").disabled=true;
  try{const j=await api("/imports",pending);const r=await api("/imports/"+j.id+"/commit",{});
    pending=undefined;
    $("estimate").textContent="已保存 "+r.files.length+" 个文件";$("commit").hidden=true;await refresh();}
  finally{$("commit").disabled=false;}
});
$("type").onchange=()=>{$("archive").hidden=$("type").value!=="restore";};
$("operation").onsubmit=guarded(async e=>{job=await api("/operations",Object.fromEntries(new FormData(e.target)));
  $("plan").textContent=(job.options.target||"本库")+"　"+(job.kind==="cleanup"?"可释放 "+fmt(job.options.reclaimable):job.options.estimated_peak_bytes?"预计峰值 "+fmt(job.options.estimated_peak_bytes):"逐项核验");
  $("execute").hidden=false;$("resume").hidden=true;
});
async function monitor(){
  if(!job)return;job=await api("/operations/"+job.id);
  const states={running:"执行中",preflight:"已预检",committed:"已完成",pausing:"正在暂停",paused:"已暂停",failed_recoverable:"可恢复的错误",cancelled:"已取消"};
  const stages={prepared:"准备",copying:"复制",copied:"已复制",restored:"已恢复",switching:"切换中",done:"完成",active:"当前实例"};
  $("progress").textContent=[states[job.state]||job.state,stages[job.stage]||job.stage,
    job.result.message||job.result.active_root||job.result.archive||(job.result.bytes_processed?fmt(job.result.bytes_processed):"")].filter(Boolean).join(" · ");
  pause.hidden=!(job.state==="running"&&["backup","migrate"].includes(job.kind)&&["prepared","copying"].includes(job.stage));
  cancel.hidden=!(["paused","failed_recoverable"].includes(job.state)&&job.stage!=="switching");
  $("resume").hidden=!["paused","failed_recoverable"].includes(job.state);
  if(["committed","cancelled","failed_recoverable","paused"].includes(job.state)){clearInterval(interval);await refresh();}
}
async function begin(action){await api("/operations/"+job.id+"/actions",{action});sessionStorage.setItem("storage-job",job.id);
  $("execute").hidden=true;$("resume").hidden=true;clearInterval(interval);interval=setInterval(guarded(monitor),1000);await monitor();}
$("execute").onclick=guarded(()=>begin("execute"));$("resume").onclick=guarded(()=>begin("resume"));
await guarded(async()=>{
  const info=await api("/info");
  $("library-name").textContent=info.name;
  if (!info.local) {
    document.querySelector(".storage-tabs").hidden=true;
    for (const panel of document.querySelectorAll("[data-section]"))
      panel.hidden=!panel.contains($("source-note"));
    $("msg").textContent="当前通过团队模式访问。目录、备份与迁移请在服务电脑的本机模式中管理。";
    return;
  }
  await refresh(info);
  const id=sessionStorage.getItem("storage-job");
  if(id){job={id};await monitor();if(job.state==="running")interval=setInterval(guarded(monitor),1000);}
})();

