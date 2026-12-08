const $ = id => document.getElementById(id);
export const actions = {
  backup: {title:"备份当前库", desc:"把分组、历史版本和已复制入库的文件保存为一个 ZIP。仅记录位置的外部文件需要另外复制。", label:"ZIP 保存在哪里（含文件名）", name:"资料库备份.zip", tip:"选择已有文件夹，再为 ZIP 起一个新名字。", button:"创建备份 ZIP"},
  restore: {title:"从 ZIP 打开资料库", desc:"选择收到的整库 ZIP。览库会解包、检查文件，在你的电脑上建一个独立资料库。当前打开的库继续保留。", label:"新资料库放在哪里", name:"收到的资料库", tip:"选一个已有文件夹，再填写新库的文件夹名。览库会创建这个文件夹。", button:"创建独立资料库"},
  migrate: {title:"把当前库搬到其他位置", desc:"把当前库复制到新位置，并逐个检查文件。复制期间暂停保存。完成后旧库保留在原处，只能读取。要继续编辑，请打开新位置的库。", label:"新资料库放在哪里", name:"搬迁后的资料库", tip:"选择其他磁盘或当前库以外的文件夹。新库使用一个尚未占用的文件夹名。", button:"开始搬库"},
  verify: {title:"检查文件是否完整", desc:"检查库内记录，并逐个读取已复制入库的文件，与入库时的文件指纹比较，找出丢失或内容改变的文件。", button:"开始检查"},
  cleanup: {title:"清理临时缓存", desc:"先计算可释放的空间，再清理览库生成的可重建缓存。只删除登记缓存位置中由览库生成且校验未变的缓存文件，资产原件和其他文件会保留。", button:"清理缓存"}
};
export function section() {
  const hash = location.hash.split("/")[1];
  return Object.hasOwn(actions,hash) || ["import","roots","send","receive"].includes(hash) ? hash : "locations";
}
export function showPage(key){
  $("storage-back").hidden=key==="locations";
  for(const panel of document.querySelectorAll("[data-page]"))panel.hidden=panel.dataset.page!==(actions[key]?"operation":key);
  const op=actions[key];if(!op)return;
  $("op-title").textContent=op.title;$("op-desc").textContent=op.desc;
  $("archive").hidden=key!=="restore";$("destination").hidden=!op.name;
  $("target").disabled=!op.name;$("target").required=!!op.name;
  $("target-label").textContent=op.label||"";$("target-tip").textContent=op.tip||"";
  $("target").placeholder=op.name?"例如 D:\\览库\\"+op.name:"";
  $("prepare").textContent=key==="cleanup"?"查看可释放的空间":key==="verify"?"查看检查范围":key==="restore"?"确认 ZIP 和保存位置":"检查保存位置";
  $("execute").textContent=op.button;
}
export function bindFolders(api){
  let accept, path, parent, generation=0;
  const dialog=$("folder-dialog");
  async function list(where=""){
    const version=++generation;
    $("use-folder").disabled=true;$("folder-error").textContent="";
    try{
      const r=await api("/storage/folders?path="+encodeURIComponent(where));if(version!==generation)return;
      path=r.path;parent=r.parent;$("folder-path").textContent=path;
      $("drive").replaceChildren(...r.drives.map(d=>new Option(d,d)));
      const current=r.drives.find(d=>path.toLowerCase().startsWith(d.toLowerCase()));if(current)$("drive").value=current;
      $("folders").replaceChildren(...r.folders.map(name=>{
        const b=document.createElement("button");b.textContent=name;b.onclick=()=>list(join(path,name));return b;
      }));
      $("up").disabled=parent===path;$("use-folder").disabled=false;
    }catch(err){if(version===generation)$("folder-error").textContent=err.message;}
  }
  const join=(dir,name)=>dir.replace(/[\\/]$/,"")+(dir.includes("\\")?"\\":"/")+name;
  $("up").onclick=()=>list(parent);$("drive").onchange=e=>list(e.target.value);
  function choose(onSelect){
    accept=onSelect;dialog.showModal();list();
  }
  document.querySelectorAll("[data-folder]").forEach(b=>b.onclick=()=>{
    const field=$(b.dataset.folder);
    choose(path=>{
      field.value=field.id==="target"?join(path,actions[section()].name):path;
      field.dispatchEvent(new Event("input",{bubbles:true}));
    });
  });
  $("use-folder").onclick=async()=>{
    $("use-folder").disabled=true;
    try{await accept(path);dialog.close();}
    catch(error){$("folder-error").textContent=error.message;}
    finally{$("use-folder").disabled=false;}
  };
  return choose;
}
