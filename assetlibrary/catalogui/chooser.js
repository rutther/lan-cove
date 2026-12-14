import {escape as h,folderTrail} from "./common.js";
import {groupColors} from "./groups.js";

const glyph=(d,size=18)=>'<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+d+'"/></svg>';
const folderIcon=glyph("M3 6a1.5 1.5 0 0 1 1.5-1.5H10L12.5 7H20a1 1 0 0 1 1 1v10a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18zM3 10h18");
const arrowIcon=glyph("m9 6 6 6-6 6",15), tickIcon=glyph("m5 12 4 4L19 6",17);
const driveIcon=glyph("M3 13l3-8h12l3 8m-18 0h18v6H3zM6 16h1m3 0h1",22);
const escapeName=v=>'<span translate="no">'+h(v)+'</span>';
const sheet=document.createElement("dialog");
sheet.id="chooser";sheet.setAttribute("aria-labelledby","sheetName");document.body.append(sheet);
const inside=q=>sheet.querySelector(q);
function layout(type,title,body,ok,fn,caption=""){
 sheet.oncancel=null;sheet.className="sheet "+type;
 sheet.innerHTML='<div class="sheetHead"><h2 id="sheetName">'+title+'</h2><button class="dismiss" aria-label="关闭">'+glyph("m6 6 12 12M18 6 6 18")+'</button></div><div class="sheetBody">'+(caption?'<p class="lead">'+caption+'</p>':'')+body+'</div><div class="sheetFoot"><div id="dest" aria-live="polite"></div><button class="secondary" id="back">取消</button><button class="primary" id="proceed">'+ok+'</button></div>';
 inside(".dismiss").onclick=inside("#back").onclick=()=>sheet.close();
  const error=document.createElement("p");
  error.className="sheetError";
  error.setAttribute("role","alert");
  error.hidden=true;
  inside(".sheetFoot").before(error);
  let busy=false;
  sheet.oncancel=e=>{if(busy)e.preventDefault();};
  const proceed=inside("#proceed");
  proceed.onclick=async()=>{
    if(busy||proceed.disabled)return;
    busy=true;
    const body=inside(".sheetBody");
    body.inert=proceed.disabled=inside("#back").disabled=inside(".dismiss").disabled=true;
    try {
      await fn();
      sheet.close();
    } catch(err) {
      error.textContent=err.message;
      error.hidden=false;
      error.scrollIntoView({block:"nearest"});
    } finally {
      busy=false;
      body.inert=proceed.disabled=inside("#back").disabled=inside(".dismiss").disabled=false;
    }
  };
  sheet.showModal();
  sheet.scrollTop=0;
}
sheet.addEventListener("keydown",e=>e.stopPropagation());

export function destinationForm(directories,selected,done){
  const options=directories.map(d=>{
    const enabled=d.key&&d.asset_count!=null;
    const badge=d.current?"当前目录":!enabled?"暂不可用":"";
    return '<label class="drive"><input type="radio" name="source" value="'+h(d.key)+'" '+
      (!enabled?'disabled':d.key===selected?'checked':'')+'><span class="driveIcon">'+driveIcon+'</span>'+
      '<span class="lib"><span class="libTitle">'+escapeName(d.name)+(badge?'<small>'+badge+'</small>':'')+
      '</span><span class="path" translate="no">'+h(d.root)+'</span></span><span class="radio">'+tickIcon+'</span></label>';
  });
  layout("dirs","选择保存目录",'<div class="choices">'+options.join("")+'</div>',"下一步",
    ()=>done(inside("[name=source]:checked").value),"请选择要写入的文件目录。");
  const checked=inside("[name=source]:checked");
  inside("#proceed").disabled=!checked;
  inside(".choices").onchange=()=>{inside("#proceed").disabled=false;};
  (checked||inside("[name=source]:enabled"))?.focus();
}

function markers(nodes){return nodes.map(f=>escapeName(f.name)).join(arrowIcon)}

export function bindGroup(field,data,value,root,title,fixed=false){
  const input=field.querySelector("input");
  const button=field.querySelector("button");
  const set=id=>{
    const chain=folderTrail(data,id);
    input.value=chain.length?id:"";
    button.innerHTML=folderIcon+(chain.length?markers(chain):data.restricted_folders?"选择授权目录":root)+
      (fixed?"":glyph("m6 9 6 6 6-6",16));
  };
  set(value);
  button.disabled=fixed;
  button.onclick=()=>chooseGroup(data,[],set,{value:input.value,root,title});
}

export function chooseGroup(data,batch,done,option=null){
 const rootName=option?.root||"未分组";
 const colors=groupColors(data);
 const allowRoot=!data.restricted_folders;
 const byParent=new Map();
 for(const group of data.folders){
   const parent=group.parent||"";
   if(!byParent.has(parent))byParent.set(parent,[]);
   byParent.get(parent).push(group);
 }
 const children=id=>byParent.get(id)||[];
 const has=id=>!!id && byParent.has(id);
 for(const list of byParent.values())list.sort((a,b)=>Number(has(b.id))-Number(has(a.id))||a.name.localeCompare(b.name,"zh"));
 let selectedId, trail=[];
 const path=id=>folderTrail(data,id);
 const roots=children("");
 // Show a real branch for orientation. Nothing is committed or checked by default.
 let preview=matchMedia("(max-width:620px)").matches?null:roots[0];
 while(preview&&has(preview.id)&&!trail.includes(preview.id)){trail.push(preview.id);preview=children(preview.id)[0]}
 if(option?.value){selectedId=option.value;trail=path(selectedId).map(f=>f.id)}
 const sourceDesc='<b>'+batch.length+' 项资产</b><i></i>'+batch.slice(0,2).map(a=>escapeName(a.name)).join('、')+(batch.length>2?' <span>等</span>':'');
 layout("groups",option?.title||"移动到资产组",
 (option?'<div class="selectSpacer"></div>':'<div class="batchInfo">'+sourceDesc+'</div>')+'<div class="groupTools"><strong>目标资产组</strong><label>'+glyph("M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0zm-2 5 6 6",16)+'<input id="groupQuery" type="search" placeholder="搜索资产组" aria-label="搜索资产组"></label></div><div class="columns"></div>',
 option?"选择此位置":"确认移动",async()=>{
 if(selectedId===undefined)return;
 await done(selectedId);
 });
 const cols=inside(".columns"),query=inside("#groupQuery");
 function paint(){
  const q=query.value.trim().toLowerCase();
  const same=!option&&batch.every(a=>(a.folder||"")===selectedId);
  inside("#proceed").disabled=selectedId===undefined||same;
  inside("#dest").innerHTML=selectedId===undefined?"请选择目标资产组":(same?'<span>已在此组</span>':'')+folderIcon+(selectedId?markers(path(selectedId)):rootName);
  function row(f,search=false){
   const on=selectedId===f.id,branch=trail.includes(f.id),sub=has(f.id);
   return '<button class="node'+(branch?' branch':'')+'" data-id="'+h(f.id)+'" aria-pressed="'+on+'"><span class="folder" style="color:'+h(colors.get(f.id)||'var(--muted)')+'">'+(f.id?folderIcon:glyph("M4 8V4h4m8 0h4v4m0 8v4h-4m-8 0H4v-4M10 12h4"))+'</span>'+(search&&f.id?markers(path(f.id)):f.id?escapeName(f.name):rootName)+'<em>'+(on?tickIcon:'')+(sub&&!search?arrowIcon:'')+'</em></button>';
  }
  const levels=[...trail];
  if(q){
    const hits=[...data.folders,...(allowRoot?[{name:rootName,id:""}]:[])].filter(f=>f.name.toLowerCase().includes(q));
    cols.innerHTML='<div class="col results">'+(hits.map(f=>row(f,true)).join("")||'<p>没有匹配的资产组</p>')+'</div>';
  }else{
   if(levels.length&&!has(levels.at(-1)))levels.pop();
   cols.innerHTML=["",...levels].map((id,i)=>{
    const list=id?children(id):[...roots,...(allowRoot?[{id:"",name:rootName}]:[])];
    return '<div class="col"><div class="level">'+(['一级分组','二级分组','三级分组'][i]||'第 '+(i+1)+' 级')+'</div>'+list.map(f=>row(f)).join("")+'</div>';
   }).join('');
  }
  const narrow=matchMedia("(max-width:620px)").matches;
  const count=cols.children.length;
  cols.classList.toggle("spaced",!narrow&&!q&&count<3&&data.folders.length>0);
  for(let i=0;i<count;i++)cols.children[i].hidden=i<count-(narrow?1:3);
  if(!q && cols.firstElementChild.hidden){
   const level=cols.querySelector(".col:not([hidden]) .level");
   level.innerHTML='<button id="upGroup">'+glyph("m15 6-6 6 6 6",14)+'上一级</button>';
   inside("#upGroup").onclick=()=>{trail=levels.slice(0,-1);selectedId=undefined;paint();inside(".col:not([hidden]) .node")?.focus()};
  }
 }
 cols.onclick=e=>{
  const b=e.target.closest("[data-id]");if(!b)return;
  selectedId=b.dataset.id;const searching=!!query.value;
  query.value="";
  const nextTrail=path(selectedId).map(f=>f.id);
  if(!matchMedia("(max-width:620px)").matches&&selectedId&&trail.includes(selectedId)&&has(selectedId)){
   trail=trail.filter(id=>has(id));
  }else trail=nextTrail;
  paint();
  (inside('.col:not([hidden]) [aria-pressed=true]')||inside(".col:not([hidden]) .node"))?.focus({preventScroll:!searching});
 };
 cols.onkeydown=e=>{
  const b=e.target.closest(".node");if(!b)return;
  const column=b.parentElement;
  if(e.key==="ArrowRight"){b.click();inside('[aria-pressed=true]')?.closest(".col")?.nextElementSibling?.querySelector(".node")?.focus()}
  else if(e.key==="ArrowLeft"){if(column.previousElementSibling&&!column.previousElementSibling.hidden)column.previousElementSibling.querySelector(".branch")?.focus();else inside("#upGroup")?.click()}
  else if(e.key==="ArrowUp")column.querySelectorAll(".node")[Array.from(column.querySelectorAll(".node")).indexOf(b)-1]?.focus();
  else if(e.key==="ArrowDown")b.nextElementSibling?.focus();else return;e.preventDefault();
 };
 query.oninput=()=>{selectedId=undefined;paint()};
 paint();
 query.focus();
 const mobile=matchMedia("(max-width:620px)");
 mobile.addEventListener("change",paint);
 sheet.addEventListener("close",()=>mobile.removeEventListener("change",paint),{once:true});
}
