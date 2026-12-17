import {$,escape as h,folderPath} from "./common.js";

const rights = [
  ["download","下载原文件"], ["upload","上传文件和新版本"],
  ["create","新建资产"], ["group","新建资产组"]
];
// The order is the persisted mask order. Labels remain the accessible names.
const descriptions=[
  ["保存授权目录内的原件","M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"],
  ["向已有资产添加文件或版本","M12 15V3m-5 5 5-5 5 5M4 15v5h16v-5"],
  ["创建资产记录，上传需单独授权","M3 7l9-5 9 5-9 5zM3 7v10l9 5 9-5V7m-9 5v10"],
  ["在授权目录内添加分组","M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM9 13h6m-3-3v6"]
];
function permissionRow([name,title],index,scope){
  const [hint,path]=descriptions[index], id=scope+"-"+name;
  return '<label><svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>'+
    '<span><span id="'+id+'">'+title+'</span><small id="'+id+'-hint">'+hint+'</small></span>'+
    '<input type="checkbox" role="switch" name="'+name+'" aria-labelledby="'+id+'" aria-describedby="'+id+'-hint"></label>';
}
const modes = {0:"仅浏览",1:"下载交付",15:"协作编辑"};
const hours = {hour:1,day:24,week:168,month:720,year:8760};
const en = () => document.documentElement.lang.startsWith("en");
const text = (zh,english) => en()?english:zh;
const list = selector => [...document.querySelectorAll(selector)];

export function guestPass(info){
  const form=$("#create"), fields=form.elements;
  const directory=$("#directory"), trigger=$("#scope-open"), search=$("#find-folder");
  const storeKey="lan-cove:guest-rights:"+info.instance_id;
  const paths=new Map(info.folders.map(f=>[f.id,folderPath(info,f.id)]));
  let custom=false, preset=0;
  try {
    const stored=Number(localStorage.getItem(storeKey));
    if(Number.isInteger(stored)&&stored>=0&&stored<=15)preset=stored;
  }catch{}
  for(const slot of ["#extra","#default-options"]){
    $(slot).innerHTML=rights.map((item,i)=>permissionRow(item,i,slot.slice(1))).join("");
  }
  function previewPreset(){
    const current=mask("#default-options");
    for(const btn of list("[data-preset]"))btn.setAttribute("aria-pressed",String(+btn.dataset.preset===current));
    $("#preset-mode").textContent=modes[current]?"附加权限":"自定义权限";
    $("#preset-count").textContent=list("#default-options input:checked").length+text(" / 4 项已开启"," / 4 enabled");
  }
  for(const btn of list("[data-preset]"))btn.onclick=()=>{
    apply("#default-options",+btn.dataset.preset);
    previewPreset();
  };
  $("#default-options").onchange=previewPreset;
  function apply(slot,mask){
    list(slot+" input").forEach((input,i)=>input.checked=!!(mask & (1<<i)));
  }
  function mask(slot){
    return list(slot+" input").reduce((n,input,i)=>input.checked?n|(1<<i):n,0);
  }
  $("#preset-open").onclick=()=>{
    apply("#default-options",preset);
    previewPreset();
    $("#preset-error").textContent="";
    $("#preset").showModal();
  };
  $("#defaults").onsubmit=e=>{
    e.preventDefault();
    const choice=mask("#default-options");
    try{localStorage.setItem(storeKey,String(choice));}
    catch{$("#preset-error").textContent="浏览器禁止保存偏好。";return;}
    preset=choice;apply("#extra",choice);syncConfirm();update();$("#preset").close();
  };
  const children=new Map();
  for(const f of info.folders){
    if(!children.has(f.parent))children.set(f.parent,[]);
    children.get(f.parent).push(f);
  }
  function tree(parent=null){
    const nodes=children.get(parent);
    if(!nodes)return "";
    return "<ul>"+nodes.map(f=>'<li><label translate="no"><input name="folder" type="checkbox" value="'+h(f.id)+'"><span>'+h(f.name)+'</span></label>'+tree(f.id)+'</li>').join("")+"</ul>";
  }
  $("#branches").innerHTML=tree()||"暂无资产组";
  const folders=list("#branches input"), whole=$("#whole");
  function filter(){
    const q=search.value.toLocaleLowerCase().trim();
    for(const input of folders){
      input.closest("label").hidden=!paths.get(input.value).toLocaleLowerCase().includes(q);
    }
    for(const li of list("#branches li").reverse()){
      li.hidden=!li.querySelector("label:not([hidden])");
    }
    whole.closest("label").hidden=!!q;
    $("#folder-scroll").classList.toggle("empty",!!q&&!$("#branches label:not([hidden])"));
  }
  search.oninput=filter;
  search.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();$("#branches label:not([hidden]) input:enabled")?.focus();}};
  function position(){
    if(!directory.matches(":popover-open"))return;
    // The desktop workspace scales on high-resolution displays. DOMRect is in viewport pixels.
    const b=trigger.getBoundingClientRect(),scale=b.width/trigger.offsetWidth||1;
    const w=Math.min(innerWidth-24,Math.max(320*scale,b.width));
    const up=b.bottom+320*scale>innerHeight && b.top>innerHeight-b.bottom;
    Object.assign(directory.style,{width:w/scale+"px",left:Math.min(innerWidth-12-w,Math.max(12,b.left))/scale+"px",
      top:up?"auto":(b.bottom+5)/scale+"px",bottom:up?(innerHeight-b.top+5)/scale+"px":"auto",
      maxHeight:Math.min(438,Math.max(156,((up?b.top:innerHeight-b.bottom)-18)/scale))+"px"});
  }
  trigger.onclick=()=>{
    search.value="";filter();directory.showPopover({source:trigger});position();search.focus({preventScroll:true});
  };
  directory.addEventListener("toggle",()=>trigger.setAttribute("aria-expanded",String(directory.matches(":popover-open"))));
  $("#scope-done").onclick=()=>{directory.hidePopover();trigger.focus();};
  addEventListener("resize",position);
  addEventListener("scroll",position,{passive:true});
  function scope(){
    for(const input of folders){
      const parent=input.closest("li").parentElement.closest("li")?.querySelector("input");
      input.disabled=whole.checked||!!(parent?.checked||parent?.disabled);
      input.closest("label").classList.toggle("inherited",input.disabled);
    }
    fields.scope.value=whole.checked?"all":folders.some(f=>f.checked)?"some":"";
    syncConfirm();update();
  }
  $("#clear-scope").onclick=()=>{
    for(const input of [whole,...folders])input.checked=false;
    search.value="";filter();scope();search.focus();
  };
  directory.onchange=scope;
  function syncConfirm(){
    const confirm=$("#confirm-download"), input=confirm.querySelector("input");
    input.checked=false;
    input.required=whole.checked&&fields.download.checked;
    confirm.hidden=!input.required;
  }
  fields.download.onchange=()=>{syncConfirm();update();};
  for(const button of list("[data-mode]"))button.onclick=()=>{
    apply("#extra",Number(button.dataset.mode));syncConfirm();update();
  };
  for(const button of list("[data-days]"))button.onclick=()=>{
    custom=!button.dataset.days;
    if(!custom){fields.unit.value="day";fields.duration.value=button.dataset.days;}
    update();
    if(custom)fields.duration.focus();
  };
  for(const button of list("[data-unit]"))button.onclick=()=>{
    fields.unit.value=button.dataset.unit;update();
  };
  function update(){
    const name=fields.namedItem("name").value.trim(), value=mask("#extra");
    const full=fields.scope.value==="all", selected=folders.filter(f=>f.checked&&!f.disabled);
    const label=full?"全部目录":selected.map(f=>paths.get(f.value)).join("、");
    const duration=fields.duration.valueAsNumber, factor=hours[fields.unit.value];
    fields.duration.max=Math.floor(8760/factor);
    const valid=fields.duration.validity.valid;
    const expiry=valid?new Date(Date.now()+duration*factor*3600000).toLocaleString(en()?"en-GB":"zh-CN",{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hour12:false}):"";
    $(".duration").hidden=!custom;
    for(const btn of list("[data-unit]"))btn.setAttribute("aria-pressed",String(btn.dataset.unit===fields.unit.value));
    for(const btn of list("[data-days]"))btn.setAttribute("aria-pressed",String(btn.dataset.days===(custom?"":String(duration))));
    for(const btn of list("[data-mode]"))btn.setAttribute("aria-pressed",String(+btn.dataset.mode===value));
    $("#pass-name").translate=!name;$("#pass-name").textContent=name||"尚未填写";
    for(const el of [$("#scope-value"),$("#pass-scope")]){
      el.translate=full||!label;el.textContent=label||(el.id==="scope-value"?"选择目录":"尚未选择");
    }
    trigger.classList.toggle("has-scope",!!label);
    $("#clear-scope").disabled=!label;
    $("#expiry").textContent=valid?text("预计 "+expiry+" 到期","Expires "+expiry)+(fields.unit.value==="month"?text("（每月 30 天）"," (30 days per month)"):""):"有效期为 1 小时至 365 天";
    $("#pass-time").textContent="—";
    if(valid){
      const span=duration*factor;
      $("#pass-time").textContent=(span%24?span+text(" 小时"," h"):(span/24)+text(" 天"," days"))+" · "+expiry;
    }
    $("#pass-mode").textContent=modes[value]||"自定义权限";
    const allowed=rights.filter((r,i)=>value&(1<<i));
    $("#pass-rights").replaceChildren(...["浏览分组和封面",...allowed.map(r=>r[1])].map(label=>Object.assign(document.createElement("span"),{textContent:label})));
    $("#right-count").textContent=allowed.length+text(" / 4 项已开启"," / 4 enabled");
    $("#upload-tip").hidden=!fields.namedItem("create").checked||fields.upload.checked;
    const missing=!name?"请输入密钥名称":!label?"请选择目录":!valid?"请检查有效期":!$("#confirm-download input").validity.valid?"请确认下载范围":"";
    $("#ready").textContent=missing||"已就绪，可以签发";
    $("#ready").classList.toggle("ready",!missing);
    form.querySelector(".primary").disabled=form.hasAttribute("aria-busy");
    form.querySelector(".primary").setAttribute("aria-describedby","ready");
  }
  function validate(){
    if(!fields.namedItem("name").value.trim()){
      $("#guest-name").focus();return false;
    }
    if(!fields.scope.value){trigger.click();return false;}
    if(!fields.duration.validity.valid){fields.duration.reportValidity();return false;}
    return form.reportValidity();
  }
  function changed(){$("#issue-error").textContent="";update();}
  form.addEventListener("input",changed);form.addEventListener("change",changed);
  function reset(){
    form.reset();fields.unit.value="day";custom=false;$("#rights").open=false;
    apply("#extra",preset);$("#issue-error").textContent="";scope();
  }
  $("#new-key").onclick=()=>{$("#guest-name").focus();form.scrollIntoView({block:"center"});};
  reset();
  new MutationObserver(update).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
  setInterval(()=>{if(!document.hidden&&form.getClientRects().length)update();},60000);
  return {update,reset,validate};
}