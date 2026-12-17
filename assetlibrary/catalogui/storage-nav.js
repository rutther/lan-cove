const $ = id => document.getElementById(id);
export const actions = {
  backup: {title:"备份当前库", desc:"备份分组、历史版本和已复制入库的文件。", label:"备份路径与 ZIP 文件名", name:"存储库备份.zip", tip:"选择父文件夹后，可在路径末尾修改 ZIP 文件名。", button:"创建备份 ZIP"},
  restore: {title:"从 ZIP 打开存储库", desc:"选择收到的整库 ZIP。览库会解包、检查文件，在你的电脑上建一个独立存储库。当前打开的库继续保留。", label:"新存储库的完整路径", name:"收到的存储库", tip:"路径末尾是新文件夹名。览库将创建这个文件夹。", button:"创建独立存储库"},
  migrate: {title:"把当前库搬到其他位置", desc:"把当前库复制到新位置，并逐个检查文件。", label:"新存储库的完整路径", name:"搬迁后的存储库", tip:"选择其他磁盘或当前库以外的文件夹。新库使用一个尚未占用的文件夹名。", button:"开始搬库"},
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
  $("rename-target").hidden=true;
  $("target").readOnly=false;
  $("target-name").disabled=true;
  const impact={backup:"外部原件不在备份内，请另行复制。",migrate:"复制期间暂停保存。完成后旧库只读，请在新位置继续编辑。"};
  $("op-impact").hidden=!impact[key];
  $("op-impact").textContent=impact[key]||"";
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
    $("empty-folder").hidden=true;
    $("use-folder").disabled=true;$("folder-error").textContent="";
    try{
      const r=await api("/storage/folders?path="+encodeURIComponent(where));if(version!==generation)return;
      path=r.path;parent=r.parent;$("folder-path").textContent=path;
      $("drive").replaceChildren(...r.drives.map(d=>new Option(d,d)));
      const current=r.drives.find(d=>path.toLowerCase().startsWith(d.toLowerCase()));if(current)$("drive").value=current;
      $("folders").replaceChildren(...r.folders.map(name=>{
        const b=document.createElement("button");b.textContent=name;b.onclick=()=>list(join(path,name));return b;
      }));
      $("empty-folder").hidden=r.folders.length!==0;
      $("folders").scrollTop=0;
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
      if(field.id==="target"){
        const name=$("target-name");
        $("rename-target").hidden=false;
        name.disabled=false;
        name.required=true;
        name.value=actions[section()].name;
        $("target-tip").textContent="可在名称栏修改文件名或文件夹名，完整路径会同步更新。";
        field.readOnly=true;
        name.oninput=()=>{
          const part=name.value.trim();
          const valid=part && part!=="." && part!==".." && !/[\\/]/.test(part);
          field.value=valid?join(path,part):"";
        };
        name.oninput();
      }else field.value=path;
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
