import {api, atDirectory, date, enc, escape as h, folderPath, newRequestKey, notify} from "./common.js";
import {decision, trashedGroupsForm} from "./forms.js";

async function readBin(dir, search) {
  const params=new URLSearchParams({trash:"1",limit:"100",q:search});
  const read=path=>api(atDirectory(path,dir));
  const [groups,page]=await Promise.all([read("/trash/folders"),read("/assets?"+params)]);
  const rows=new Map(page.items.map(item=>[item.id,item]));
  for(let i=page.limit;i<page.total;i+=page.limit){
    params.set("offset",i);
    const next=await read("/assets?"+params);
    for(const item of next.items)rows.set(item.id,item);
  }
  return {groups:groups.items,assets:[...rows.values()]};
}

function assetMarkup(dir,item,i,types){
  const href=dir.current?"#/a/"+enc(item.id):"#/from/"+enc(dir.source)+"/"+enc(item.id);
  const path=folderPath(dir,item.folder);
  return `<div class="bin-row">
    <label><input type="checkbox" data-bin-index="${i}" aria-label="${h(item.name)}"></label>
    <a href="${h(href)}" class="bin-open"><h2 translate="no">${h(item.name)}</h2>
    <span>${h(types[item.kind])} · ${path?'<span translate="no">'+h(path)+'</span>':"未分组"}</span></a>
    <time datetime="${h(item.deleted)}">${h(date(item.deleted))}</time>
    <div class="bin-actions"><button data-restore="${i}" class="secondary small">恢复</button>
    <button data-purge="${i}" class="quiet small danger">彻底删除</button></div></div>`;
}

function confirmPurge(source,target,description,action){
  const t=window.LanCoveI18n.t;
  decision("彻底删除",source+" · "+target+"\n"+t(description),"彻底删除",action);
  const dialog=document.querySelector("#editor");
  dialog.classList.add("trash-confirm");
  dialog.querySelector(".form-target").setAttribute("translate","no");
  dialog.querySelector(".dialog-actions .secondary").focus();
}

// All operations are bound to the directory and revision shown at selection time.
export async function renderBin(host,info,directories,search,active,refresh){
  const sources=directories.length>1?directories.map(d=>({...d,source:d.key})):
    [{current:true,name:info.library_name||"当前存储库",folders:info.folders}];
  const results=await Promise.allSettled(sources.map(async d=>{
    if(!d.current&&!d.source)throw new Error("目录暂时不可用");
    return readBin(d,search);
  }));
  if(!active())return;
  host.innerHTML=`<header class="bin-title"><h1>回收站</h1>
    <p>恢复后资产会回到原目录。彻底删除会移除所有版本，无法撤销。</p></header>`;
  let empty=true;
  results.forEach((result,index)=>{
    const dir=sources[index];
    const section=document.createElement("section");
    section.className="bin-source";
    if(result.status==="rejected"){
      empty=false;
      section.innerHTML=`<h2 translate="no">${h(dir.name)}</h2><p role="alert">${h(result.reason.message)}</p>`;
      host.append(section);
      return;
    }
    const {assets,groups}=result.value;
    if(!assets.length&&!groups.length)return;
    empty=false;
    section.innerHTML=`<div class="bin-heading"><h2 translate="no">${h(dir.name)}</h2>
      <span>${assets.length} 项资产</span>
      ${groups.length?'<button class="secondary small" data-archives>恢复资产组</button>':""}</div>
      ${groups.length?'<p class="bin-archives">'+groups.map((g,i)=>
        '<span class="bin-archive"><span translate="no">'+h(g.name)+'</span>'+
        (g.can_forget?'<button class="danger quiet small" data-forget="'+i+'">彻底删除空组</button>':'')+
        '</span>').join("")+'</p>':""}
      ${assets.length?'<div class="bin-tools"><label><input type="checkbox" data-all> 全选</label><span>移入日期</span><button type="button" class="danger quiet small" data-batch disabled>彻底删除所选</button></div>':""}
      ${assets.map((a,i)=>assetMarkup(dir,a,i,info.types)).join("")}`;
    host.append(section);
    const post=(path,body)=>api(atDirectory(path,dir),"POST",body,newRequestKey());
    const checks=Array.from(section.querySelectorAll("[data-bin-index]"));
    const selected=()=>checks.filter(box=>box.checked).map(box=>assets[Number(box.dataset.binIndex)]);
    const all=section.querySelector("[data-all]");
    const batch=section.querySelector("[data-batch]");
    section.onchange=e=>{
      if(e.target===all)for(const box of checks)box.checked=all.checked;
      const count=selected().length;
      all.checked=count===checks.length;
      all.indeterminate=count>0&&!all.checked;
      batch.disabled=!count;
      batch.textContent="彻底删除所选"+(count?" ("+count+")":"");
    };
    section.onclick=async e=>{
      const button=e.target.closest("button");
      if(!button)return;
      const {restore,purge,archives,forget}=button.dataset;
      if(forget!==undefined){
        const group=groups[forget];
        confirmPurge(dir.name,group.name,"将永久删除这个空组和下属空组，无法恢复。",async()=>{
          await post("/trash/purge",{archive:group.id,confirm:true});
          await refresh();
          notify("已彻底删除");
        });
      }else if(archives!==undefined){
        trashedGroupsForm(groups,async id=>{
          const row=await post("/trash/folders/"+enc(id)+"/restore",{});
          const query=new URLSearchParams({folder:row.id});
          if(sources.length>1)query.set("source",dir.source);
          await refresh((sources.length>1?"#/local-assets?":"#/?scope=directory&")+query);
          notify("资产组已恢复");
        });
      }else if(restore!==undefined){
        const item=assets[restore];
        button.disabled=true;
        try{
          await post("/assets/"+enc(item.id)+"/restore",{rev:item.rev});
          await refresh();
          notify("资产已恢复");
        }catch(err){notify(err.message);button.disabled=false;}
      }else if(purge!==undefined||button===batch){
        const items=purge!==undefined?[assets[purge]]:selected();
        if(items.length>500){notify("一次最多彻底删除 500 项资产");return;}
        const target=items.length===1?"「"+items[0].name+"」":window.LanCoveI18n.t(items.length+" 项资产");
        confirmPurge(dir.name,target,"将删除所有版本，无法恢复。库外原文件不受影响。",async()=>{
          await post("/trash/purge",{items:items.map(({id,rev})=>({id,rev})),confirm:true});
          await refresh();
          notify("已彻底删除");
        });
      }
    };
  });
  if(empty)host.insertAdjacentHTML("beforeend",'<div class="empty"><h2>'+(search?"没有匹配的结果":"回收站是空的")+'</h2></div>');
}
