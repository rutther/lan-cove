import {tagChip} from "./tags.js";
import {bindGroup,chooseGroup} from "./chooser.js";
export {destinationForm} from "./chooser.js";
import {groupColors} from "./groups.js";
import {$,api,escape as h,folderOptions,folderPath,notify,newRequestKey,atDirectory,copy} from "./common.js";
let submitAction;
const field = (label,control) => '<label class="field"><span>'+h(label)+'</span>'+control+'</label>';
const input = (name,value="",more="") => '<input name="'+name+'" value="'+h(value)+'" '+more+'>';
function show(title,contents,button,action) {
  $("#editor").classList.remove("trash-confirm","tag-manager");
  $("#dialog-title").textContent=title;
  $("#fields").innerHTML=contents;
  $("#error").hidden=true;$("#error").textContent="";
  $("#confirm").textContent=button;
  $("#confirm").hidden=!action;
  $(".dialog-actions .secondary").textContent=action?"取消":"关闭";
  submitAction=action;
  if (!$("#editor").open) $("#editor").showModal();
  ($("#fields input:not([type=file],[type=hidden]),#fields select,#fields textarea") || $("#confirm")).focus();
}
$("#form").addEventListener("submit",async ev=>{
  ev.preventDefault();
  if(!submitAction) return;
  const btn=$("#confirm");btn.disabled=true;
  try {await submitAction(new FormData(ev.currentTarget));$("#editor").close();}
  catch(err){$("#error").textContent=err.message;$("#error").hidden=false;}
  finally{btn.disabled=false;}
});
function fileFields(local) {
  return '<label class="upload-zone"><b>选择资产文件</b><input name="files" type="file" multiple></label>'+
    '<label class="field"><span>或导入整个组件目录</span><input type="file" name="directory" webkitdirectory multiple></label><p class="help">目录导入保留相对路径。网页组件可包含 HTML、脚本、样式与图像。含 index.html 的 ZIP 也可预览。</p>'+
    (local?'<details class="field"><summary>从本机路径导入</summary>'+field("每行一个绝对文件路径",'<textarea name="paths" class="path-input" placeholder="F:\\资产\\图纸.svg"></textarea>')+
    '<p class="help">库中保存一份副本，并记录这里提供的来源路径。</p></details>':"");
}
const values = (d,name) => String(d.get(name)||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
function filePayload(data,fd) {
  const out=new FormData();
  out.set("meta",JSON.stringify({...data,paths:values(fd,"paths")}));
  for(const f of fd.getAll("files")) if(f.name) out.append("files",f,f.name);
  for(const f of fd.getAll("directory")) {
    if(f.name && f.webkitRelativePath) out.append("files",f,f.webkitRelativePath.split("/").slice(1).join("/"));
  }
  return out;
}
function tagNames(s) {
  return [...new Set(String(s||"").split(/[,，、;\n]/).map(x=>x.trim()).filter(Boolean))];
}
function groupField(label,name){
  return '<div class="field group-field"><span>'+label+'</span><input type="hidden" name="'+name+'">'+
    '<button class="branchPick" type="button" aria-haspopup="dialog"></button></div>';
}

export function assetForm(info,folder,item,done) {
  const edit=!!item;
  const types=Object.entries(info.types).filter(([k])=>item?.kind==="scene" ? k==="scene" : k!=="scene").map(([k,n])=>'<option value="'+k+'" '+(item?.kind===k?"selected":"")+'>'+h(n)+'</option>').join("");
  const chips=info.tags.map(t=>tagChip(t.name,"apply-tag")).join("");
  show(edit?"编辑资产":"新建资产",
    (!edit && info.local_directories?'<p class="form-target"><span>保存目录</span> · <b translate="no">'+h(info.library_name)+'</b></p>':"")+
    (!edit && info.can_upload!==false?fileFields(info.local):"")+
    field("资产名称",input("name",item?.name,"required maxlength=140 placeholder=\"例如：气动执行器\""))+
    groupField("资产组","folder")+
    field("类型",'<select name="kind">'+(edit?"":'<option value="">从文件识别</option>')+types+'</select>')+
    '<details class="optional-fields"><summary>标签与说明</summary>'+field("自定义标签",input("tags",(item?.tags||[]).join("，"),'placeholder="用逗号隔开，例如：设备，主视图"'))+
    (chips?'<div class="tag-tools">'+chips+'</div>':"")+
    field("说明（选填）",'<textarea name="description" maxlength="1500">'+h(item?.description)+'</textarea>')+'</details>',
    edit?"保存修改":"创建资产",async fd=>{
      const data={name:fd.get("name"),description:fd.get("description"),tags:tagNames(fd.get("tags")),folder:fd.get("folder")||null};
      if(fd.get("kind")) data.kind=fd.get("kind");
      let result;
      if(edit) result=await api("/assets/"+item.id,"PATCH",{...data,rev:item.rev});
      else result=await api("/assets","POST",filePayload(data,fd),requestKey);
      await done(result);
      notify(edit?"资产已更新":"资产已创建");
    });
  const destination=item?item.folder:folder||(info.restricted_folders?info.folders[0]?.id:null);
  bindGroup($("#fields .group-field"),info,destination,"未分组","选择资产组");
  const requestKey=newRequestKey();
  const tags=$('#fields input[name="tags"]');
  const choices=$("#fields").querySelectorAll("[data-apply-tag]");
  const selectedTags=()=>new Set(tagNames(tags.value));
  const syncTags=()=>{
    const selected=selectedTags();
    for(const b of choices)b.setAttribute("aria-pressed",String(selected.has(b.dataset.applyTag)));
  };
  tags.oninput=syncTags;
  for(const b of choices)b.onclick=()=>{
    const selected=selectedTags(), name=b.dataset.applyTag;
    if(!selected.delete(name))selected.add(name);
    tags.value=[...selected].join("，");
    syncTags();
  };
  syncTags();
  const files=$('#fields input[name="files"]');
  const directory=$('#fields input[name="directory"]');
  if(directory) directory.onchange=()=>{
    const name=$('#fields input[name="name"]');
    if(!name.value && directory.files.length) name.value=directory.files[0].webkitRelativePath.split("/")[0];
  };
  if(files) files.onchange=()=>{
    const name=$('#fields input[name="name"]');
    if(!name.value && files.files.length) name.value=files.files[0].name.replace(/\.[^.]+$/,"");
  };
}
export function groupForm(info,parent,done,group=null,fixedParent=false) {
  const key=newRequestKey();
  const excluded=new Set();
  if(group){
    const visit=id=>{excluded.add(id);info.folders.filter(f=>f.parent===id).forEach(f=>visit(f.id));};
    visit(group.id);
  }
  const supportsColor=info.features?.includes("folder_colors");
  const effective=groupColors(info).get(group?.id || parent) || "#1769d5";
  const colorControls=supportsColor?'<fieldset class="group-color-field"><legend>分组颜色</legend>'+
    '<label><input type="checkbox" id="group-custom-color"'+(group?.color?" checked":"")+'>使用自定义色</label>'+
    '<input type="color" aria-label="自定义分组颜色" name="color" value="'+h(group?.color||(/^#[a-f0-9]{6}$/i.test(effective)?effective:"#1769d5"))+'"'+(group?.color?"":" disabled")+'>'+
    '<p class="help">自动区分各组。自定义色会传给下级，下级也可单独选色。</p></fieldset>':"";
  const placement=groupField("上级资产组","parent");
  show(group?"编辑资产组":fixedParent?"新建子组":"新建资产组",placement+
    field("组名称",input("name",group?.name||"","required maxlength=100 placeholder=\"例如：检测设备\""))+colorControls,group?"保存修改":"创建资产组",async fd=>{
    const data={name:fd.get("name"),parent:fixedParent?parent:fd.get("parent")||null};
    if(group)data.previous={name:group.name,parent:group.parent};
    if(supportsColor){
      const color=fd.get("color");
      if(!group || color!==(group.color??null))data.color=color;
      if(group)data.previous.color=group.color??null;
    }
    const f=await api(group?"/folders/"+group.id:"/folders",group?"PATCH":"POST",data,key);
    await done(f);notify(group?"资产组已更新":"资产组已创建");
  });
  bindGroup($("#fields .group-field"),{...info,folders:info.folders.filter(f=>!excluded.has(f.id))},
            parent,"顶层","选择上级资产组",fixedParent);
  if(supportsColor){
    $("#group-custom-color").onchange=e=>{$('#fields input[name="color"]').disabled=!e.target.checked;};
  }
}
export function versionForm(info,item,done) {
  const key=newRequestKey();
  show("上传新版本",'<p class="form-target">'+h(item.name)+' · V'+(item.number+1)+'</p>'+
    '<p class="help">选择新版本的全部文件。旧版本的文件仍可查看和下载。</p>'+fileFields(info.local)+
    field("版本说明（选填）",'<textarea name="note" maxlength="1500" placeholder="这次改动了什么？"></textarea>'),"保存新版本",async fd=>{
    const a=await api("/assets/"+item.id+"/versions","POST",filePayload({rev:item.rev,note:fd.get("note")},fd),key);
    await done(a);notify("已保存 V"+a.number);
  });
}
export function decision(title,message,button,action) {
  show(title,'<p class="form-target">'+h(message)+'</p>',button,action);
}

export function trashForm(plan,group,submit) {
  const affected=[...new Set(plan.items.map(i=>i.name+" V"+i.version))];
  const scope=group
    ? '<strong translate="no">'+h(group)+'</strong><p>含 '+(plan.groups-1)+' 个子组和 '+plan.count+' 项资产</p>'
    : '<strong>已选 '+plan.count+' 项资产</strong>';
  const children=plan.subgroups.map(name=>'<span translate="no">'+h(name)+'</span>');
  const names=plan.names.map(name=>'<span translate="no">'+h(name)+'</span>');
  const warn=message=>'<p class="trash-warning">'+message+'</p>';
  show(group?"删除资产组":"删除所选资产",
    '<div class="trash-scope">'+scope+
    (children.length?'<div class="trash-names"><b>子组</b> '+children.join("、")+'</div>':"")+
    (names.length?'<div class="trash-names trash-list">'+names.join("")+'</div>':"")+
    (plan.scenes?'<p>其中包括 '+plan.scenes+' 个场景</p>':"")+'</div>'+
    '<p class="trash-hint">'+(group?"整个组将移入回收站，可连同子组和资产一起恢复。":"仅将勾选的资产移入回收站，保留原分组。")+'</p>'+
    (plan.grants?warn("直接授予这些组的访问权限将被移除，恢复后需重新授权。"):"")+
    (affected.length?warn("以下场景引用了所选模型，访客可能看不到这些部件。")+
      '<div class="trash-names" translate="no">'+affected.map(h).join(" · ")+'</div>':"")+
    (plan.unreadable?warn("有 "+plan.unreadable+" 个场景版本未能核对。"):""),
    "移入回收站",submit);
  $("#editor").classList.add("trash-confirm");
  $(".dialog-actions .secondary").focus();
}

export function trashedGroupsForm(groups,restore) {
  show("恢复资产组",'<p class="help">恢复分组层级及随组删除的资产。已单独恢复的资产保留当前位置。</p>'+
    groups.map((g,i)=>'<label class="trash-entry"><input type="radio" required name="archive" value="'+h(g.id)+'"'+(!i?" checked":"")+'>'+
      '<span translate="no">'+h(g.name)+'</span><small>'+g.count+' 项资产</small><time>'+h(new Date(g.deleted).toLocaleString(document.documentElement.lang,{dateStyle:"short",timeStyle:"short"}))+'</time></label>').join(""),
    "恢复资产组",fd=>restore(fd.get("archive")));
}
export function moveForm(info,items,done) {
  const key=newRequestKey();
  chooseGroup(info,items,async target=>{
      const folder=target||null;
      const result=await api("/assets/move","POST",{folder,items:items.map(({id,rev})=>({id,rev}))},key);
      await done();
      const where=folder?folderPath(info,folder):"未分组";
      notify(result.moved?"已将 "+result.moved+" 件资产移至「"+where+"」":"所选资产已在「"+where+"」");
    });
}
export function saveFilter(params,done) {
  const p=new URLSearchParams(params);
  p.delete("offset");p.delete("limit");
  const crossGroup=p.has("folder")&&["tag","q","extension","kind"].some(k=>p.has(k));
  const scope=crossGroup?field("查找范围",'<select name="scope"><option value="group">当前资产组范围</option><option value="library">整个存储库</option></select>'):"";
  show("保存常用筛选",field("筛选名称",input("name",p.get("q")||p.getAll("tag").join("、"),"required maxlength=80"))+scope+
    '<p class="help">从侧栏打开后，会列出当时符合条件的资产。新入库的资产也会出现在结果里。</p>',"保存筛选",async fd=>{
    const query=new URLSearchParams(p);
    if(fd.get("scope")==="library"){query.delete("folder");query.delete("include_children");}
    await api("/filters","POST",{name:fd.get("name"),query:query.toString()});
    await done();notify("已保存到常用筛选");
  });
}
export function locationForm(info,directories=[]) {
  if(!info.local)return;
  const current=directories.find(d=>d.current) || {name:info.library_name,root:info.root};
  const entries=[current,...directories.filter(d=>!d.current)];
  const rows=entries.map((dir,i)=>
    '<section class="store-location"><div><strong translate="no">'+h(dir.name)+'</strong>'+
    (!i?'<span>当前存储库</span>':dir.asset_count==null?'<span>离线</span>':'')+'</div>'+
    (dir.root?'<code translate="no">'+h(dir.root)+'</code><button type="button" class="secondary small" '+
      (i?'':'id="copy-root" ')+'data-path-index="'+i+'">复制路径</button>':'<span>需要重新选择文件夹</span>')+
    (!i?'<div class="location-actions"><a href="/library-ui/access.html#keys">管理访问密钥</a>'+
      '<a href="/api/backup">备份此目录（ZIP）</a></div>'+
      '<p>仅备份上述目录的索引和托管文件，不含外部引用的原件及其他目录。</p>':'')+'</section>'
  ).join("");
  show("存储位置",'<div class="directory-info">'+rows+'</div>',"",null);
  for(const button of document.querySelectorAll("#fields [data-path-index]"))
    button.onclick=()=>copy(entries[button.dataset.pathIndex].root);
}
export function manageTags(info,done,target=null) {
  const rows=info.tags.map((t,i)=>'<div class="tag-row" data-row="'+i+'">'+
    tagChip(t.name)+'<span class="tag-usage">'+t.count+' 项资产</span>'+
    '<button type="button" class="secondary" data-rename>改名</button>'+
    '<button type="button" class="secondary danger" data-remove>删除</button></div>').join("");
  show("管理标签",'<p class="form-target"><span translate="no">'+h(info.library_name)+'</span> · <span>新标签可在新建或编辑资产时添加。</span></p>'+
    '<input id="tag-search" type="search" placeholder="搜索标签" aria-label="搜索标签">'+
    '<div class="tag-rows">'+rows+'</div><p class="help" id="no-tags" hidden>没有匹配的结果</p>',"",null);
  $("#editor").classList.add("tag-manager");
  const search=$("#tag-search");
  search.oninput=()=>{
    const q=search.value.trim().toLowerCase();
    let hits=0;
    for(const row of document.querySelectorAll("#fields .tag-row")){
      row.hidden=!info.tags[row.dataset.row].name.toLowerCase().includes(q);
      if(!row.hidden)hits++;
    }
    $("#no-tags").hidden=!!hits;
  };
  search.oninput();
  $("#fields").onclick=e=>{
    const b=e.target.closest("[data-rename],[data-remove]");
    if(!b)return;
    const tag=info.tags[b.closest(".tag-row").dataset.row];
    const path=atDirectory("/tags/"+tag.id,target||{});
    if(b.hasAttribute("data-remove")){
      $("#fields").onclick=null;
      decision("删除标签",info.library_name+" · "+tag.count+" 项资产 · "+tag.name+"。仅移除标签，保留文件。","删除标签",async()=>{
        await api(path,"DELETE");await done();
      });
      return;
    }
    const row=b.closest(".tag-row"),original=row.innerHTML;
    row.innerHTML=input("tag",tag.name,'required maxlength="60" aria-label="标签名称"')+
      '<button type="button" class="primary" data-save>保存</button><button type="button" class="secondary" data-cancel>取消</button>';
    const edit=row.querySelector("input"),save=row.querySelector("[data-save]");
    const cancel=()=>{row.innerHTML=original;row.querySelector("[data-rename]").focus();$("#error").hidden=true;};
    row.querySelector("[data-cancel]").onclick=cancel;
    edit.onkeydown=ev=>{
      if(ev.isComposing)return;
      if(ev.key==="Escape"){ev.preventDefault();cancel();}
      if(ev.key==="Enter"){ev.preventDefault();save.click();}
    };
    save.onclick=async()=>{
      save.disabled=true;
      try{
        const name=edit.value.trim();
        await api(path,"PATCH",{name});
        await done(tag.name,name);
        tag.name=name;
        row.innerHTML=original;
        row.querySelector(".tagchip").outerHTML=tagChip(name);
        row.querySelector("[data-rename]").focus();
        $("#error").hidden=true;
      }catch(error){$("#error").textContent=error.message;$("#error").hidden=false;save.disabled=false;}
    };
    edit.select();
  };
}
$("#editor").addEventListener("close",()=>{$("#fields").onclick=null;submitAction=null;});

export async function directoryBatch(action,items,directories,done){
  const moving=action==="move",plans=new Map();
  for(const item of items){
    const dir=directories.find(d=>d.key===item.source&&d.binding===item.binding);
    if(!dir)throw new Error("目录已更换，请刷新。");
    if(!plans.has(dir.key))plans.set(dir.key,{dir,item,rows:[],key:newRequestKey()});
    plans.get(dir.key).rows.push(item);
  }
  const groups=[...plans.values()];
  const contents=await Promise.all(groups.map(async(plan,i)=>{
    const {dir,item,rows}=plan;
    plan.data={items:rows.map(r=>({id:r.assetId,rev:r.rev,version:r.version}))};
    let control="";
    if(moving){
      control='<select required name="dest'+i+'"><option value="" selected disabled>选择目标组</option>'+
        folderOptions(dir,null).replace('value=""','value="-"')+'</select>';
    }else{
      const impact=await api(atDirectory("/trash/preview",item),"POST",plan.data);
      plan.data.token=impact.token;
      control='<p>关联场景 '+impact.items.length+' · 无法核对 '+impact.unreadable+'</p>';
    }
    return '<section class="batch-target"><strong translate="no">'+h(dir.name)+'</strong><code>'+h(dir.root)+'</code>'+
      '<p translate="no">'+rows.length+' · '+h(rows.map(r=>r.name).join("、"))+'</p>'+control+'</section>';
  }));
  show(moving?"移动到资产组":"移入回收站",contents.join(""),moving?"确认移动":"移入回收站",async fd=>{
    const failed=[],success=[];
    for(const [i,plan] of groups.entries()){
      if(plan.completed)continue;
      const {dir,item,rows,data,key}=plan;
      if(moving)data.folder=fd.get("dest"+i)==="-"?null:fd.get("dest"+i);
      try{
        await api(atDirectory(moving?"/assets/move":"/trash",item),"POST",data,key);
        plan.completed=true;
        success.push(...rows.map(row=>row.id));
        $("#fields").querySelectorAll(".batch-target")[i].hidden=true;
      }catch(error){failed.push(dir.root+" · "+error.message);}
    }
    await done(success);
    if(failed.length){
      $("#confirm").textContent="重试";
      throw new Error("以下目录未完成，请重试。 "+failed.join(" / "));
    }
    notify(moving?"已移动到资产组":"已移入回收站");
  });
}
