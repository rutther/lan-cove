import {renderList,showDetails} from "./access-list.js";
import {$,escape as h,versionLabel} from "./common.js";
import {settingsPage} from "./settings-pages.js";

let info, settings, editing;
let messageTimer;
const message=text=>{clearTimeout(messageTimer);$("#message").textContent=text;if(text)messageTimer=setTimeout(()=>$("#message").textContent="",6500);};

async function call(path,method="GET",data){
  const r=await fetch("/api/"+path,{method,headers:{...(info?.instance_id?{"X-Library-Instance":info.instance_id}:{}),"Content-Type":"application/json","X-Library-Request":"1"},
    body:data===undefined?undefined:JSON.stringify(data)});
  const result=await r.json();
  if(!r.ok)throw Error(result.error||"请求失败");
  return result;
}
function guarded(form,action,error){
  form.onsubmit=async event=>{
    event.preventDefault();
    const button=form.querySelector('button.primary');
    if(button.disabled)return;
    button.disabled=true;form.setAttribute("aria-busy","true");error.textContent="";
    try{await action(new FormData(form));}catch(e){error.textContent=e.message;}
    finally{form.removeAttribute("aria-busy");button.disabled=false;if(form.id==="policy-form")draftEffect();if(form.id==="create")updateIssue();}
  };
}
$("#recheck").onclick=async()=>{
  $("#recheck").disabled=true;
  $("#checked-status").textContent="";
  try{await refresh();$("#checked-status").textContent="已刷新连接状态";}
  catch(e){$("#checked-status").textContent=e.message;}
  finally{$("#recheck").disabled=false;}
};
let policyDraft=false;
function policyEffect(required){
  if(!settings.shared)return "仅本机管理，无远程访客。";
  if(required || !settings.lan_browse)return "密钥限定可浏览的分组。下载、上传和新建权限由每把密钥单独授予。";
  return settings.share_directories?"访客可浏览和下载所有共享目录中的资产和场景。":"访客只能浏览和下载服务启动目录中的资产和场景。";
}
function draftEffect(){
  const required=$("#require").checked;
  $("#draft-effect").textContent=required?"保存后，访客须持有效密钥或已授权账号。":
    !settings.lan_browse?"桌面端未开启免密浏览。即使不勾选，访客仍需密钥。":
    $("#share-directories").checked?"包括以后登记的目录。单独要求密钥的目录除外，访客无法编辑或删除。":
    "仅共享服务启动目录。其他目录中的资产和场景仅在本机可见。";
  $("#share-directories").disabled=required||!settings.lan_browse;
  if($("#share-directories").disabled)$("#share-directories").checked=settings.share_directories;
  $("#policy-form button").disabled=required===settings.required&&$("#share-directories").checked===settings.share_directories;
}
function draw(){
  $("#directory-sharing").hidden=!settings.can_share_directories;
  if(!policyDraft){
    $("#require").checked=settings.required;
    $("#share-directories").checked=settings.share_directories;
  }
  const remote=settings.shared && settings.lan_bound;
  $("#connection").classList.toggle("connected",remote);
  $("#share-network").textContent=remote?"局域网共享已开启":"仅本机可访问";
  $("#share-instruction").textContent=remote?"同一局域网内的设备可以连接到此资料库。":
    settings.shared?"共享服务仅监听本机地址。请在服务电脑的桌面设置中更改监听地址。":
    "在服务电脑打开「览库 · 设置」，进入「网络访问」，将「访问范围」设为「局域网共享」，再点「应用并重新连接」。";
  $("#live-policy").hidden=!settings.shared;
  $("#share-auth").textContent=settings.required||!settings.lan_browse?"需要密钥或已授权账号":"允许局域网免密访问";
  const options=$("#policy-options");
  if(!options.dataset.ready){
    options.open=settings.shared;
    options.dataset.ready="1";
  }
  options.querySelector("summary").textContent=settings.shared?"访客策略":"预设访客权限";
  $("#policy-help").textContent=policyEffect(settings.required);
  $("#policy-summary").textContent=remote?policyEffect(settings.required):"可先创建密钥，开启局域网共享后访客才能连接。";
  $("#account-network").textContent=settings.lan_bound?"局域网内的设备可以连接。":settings.shared?"仅本机可连接。请在桌面端设置局域网地址。":"可先设置账号，开启局域网共享后才能远程登录。";
  draftEffect();
  renderList(settings.items,info);
}
async function refresh(){settings=await call("access/keys");draw();}
$("#share-directories").onchange=$("#require").onchange=()=>{policyDraft=true;$("#policy-result").textContent="";draftEffect();};
guarded($("#policy-form"),async()=>{
  const required=$("#require").checked;
  const changes={required};
  if(settings.can_share_directories&&$("#share-directories").checked!==settings.share_directories){
    changes.share_directories=$("#share-directories").checked;
  }
  await call("access/policy","POST",changes);
  policyDraft=false;await refresh();
  $("#policy-result").textContent="访客策略已保存。";
},$("#policy-result"));
for(const b of document.querySelectorAll("[data-close]"))b.onclick=()=>b.closest("dialog").close();
function branchPicker(parent=null){
  const groups=info.folders.filter(f=>f.parent===parent);
  if(!groups.length)return "";
  return "<ul>"+groups.map(f=>{
    const children=branchPicker(f.id);
    const label='<label><input name="folder" type="checkbox" value="'+h(f.id)+'"> '+h(f.name)+'</label>';
    return '<li>'+ (children?'<details open><summary>'+label+'</summary>'+children+'</details>':label)+'</li>';
  }).join("")+"</ul>";
}
$("#branches").onchange=e=>{
  if(!e.target.matches("input"))return;
  for(const child of $("#branches").querySelectorAll("li input")){
    let parent=child.closest("li").parentElement.closest("li");
    let inherited=false;
    while(parent){
      if(parent.querySelector("input").checked){inherited=true;break;}
      parent=parent.parentElement.closest("li");
    }
    child.disabled=inherited;
    child.closest("label").classList.toggle("inherited",inherited);
  }
};
$("#new-key").onclick=()=>{
  $("#create").reset();$("#branches").hidden=true;$("#issue-error").textContent="";
  $("#branches").innerHTML=branchPicker()||"暂无资产组";
  syncScope();$("#issue").showModal();
};
function syncScope(){
  const fields=$("#create").elements;
  $("#branches").hidden=fields.scope.value!=="some";
  const confirm=$("#confirm-download"), check=confirm.querySelector("input");
  check.checked=false;
  check.required=fields.scope.value==="all" && fields.download.checked;
  confirm.hidden=!check.required;
  updateIssue();
}
function updateIssue(){
  const form=$("#create"), fields=form.elements;
  $("#upload-tip").hidden=!fields.namedItem("create").checked||fields.upload.checked;
  const scoped=fields.scope.value==="all" || !!$("#branches input:checked:enabled");
  form.querySelector(".primary").disabled=!!form.querySelector(":invalid") || !fields.namedItem("name").value.trim() || !scoped || form.hasAttribute("aria-busy");
}
$("#create").addEventListener("input",updateIssue);
$("#create").addEventListener("change",updateIssue);
$("#create").elements.scope.onchange=$("#create").elements.download.onchange=syncScope;
guarded($("#create"),async f=>{
  const all=f.get("scope")==="all";
  if(!all&&!f.getAll("folder").length)throw Error("请至少选择一个分组。");
  const key=await call("access/keys","POST",{name:f.get("name"),duration:Number(f.get("duration")),unit:f.get("unit"),
    can_download:f.has("download"),can_upload:f.has("upload"),can_create:f.has("create"),can_group:f.has("group"),all_folders:all,folders:all?[]:f.getAll("folder")});
  $("#search-keys").value="";$("#filter-keys").value="全部状态";
  $("#code-title").textContent="密钥已生成";$("#issue").close();$("#secret").value=key.code;$("#copy-key").textContent="复制密钥";$("#issued").showModal();
  await refresh();
},$("#issue-error"));
$("#issued").onclose=()=>{$("#secret").value="";};
$("#copy-key").onclick=async()=>{
  $("#secret").select();
  try{if(navigator.clipboard)await navigator.clipboard.writeText($("#secret").value);
    else if(!document.execCommand("copy"))throw Error();
    $("#copy-key").textContent="已复制";
  }catch{$("#copy-key").textContent="已选中，请手动复制";}
};
let menuKey,anchor,detailKey;
const menu=$("#key-menu");
const settingsNav=document.querySelector(".settings-nav");
const settingsToggle=$("#settings-toggle");
function setSettingsMenu(expanded){
  settingsNav.classList.toggle("expanded",expanded);
  settingsToggle.setAttribute("aria-expanded",String(expanded));
}
function closeSettingsMenu(){
  if(!settingsNav.classList.contains("expanded"))return;
  if(settingsNav.contains(document.activeElement) && settingsToggle.getClientRects().length)settingsToggle.focus();
  setSettingsMenu(false);
}
function revealCurrentSetting(){
  const link=settingsNav.querySelector("[aria-current]");
  if(!link || settingsNav.scrollWidth<=settingsNav.clientWidth)return;
  const nav=settingsNav.getBoundingClientRect(), item=link.getBoundingClientRect();
  if(item.left<nav.left)settingsNav.scrollLeft+=item.left-nav.left;
  else if(item.right>nav.right)settingsNav.scrollLeft+=item.right-nav.right;
}
new ResizeObserver(([entry])=>{
  document.documentElement.style.setProperty("--settings-top",entry.target.offsetHeight+"px");
}).observe(document.querySelector(".studio-header"));
new ResizeObserver(revealCurrentSetting).observe(settingsNav);
function updateView(){
  if(location.hash==="#help")history.replaceState(null,"","#updates");
  const requested=location.hash.slice(1).split("/")[0];
  const allowed=info?["keys","share","updates","api","display","storage"]:["display"];
  if(!$("#account-link").hidden)allowed.push("account");
  const tab=allowed.includes(requested)?requested:allowed[0];
  document.querySelector(".settings-title").textContent=tab==="storage"?"存储":"资料库设置";
  settingsToggle.firstChild.nodeValue=tab==="storage"?"切换工具":"设置目录";
  if(accountReady && tab!=="account")closeOwnerEditor();
  if(accountReady && tab==="account" && $("#credential-panel").hidden)loadOwner().catch(e=>message(e.message));
  $("#owner").hidden=!info && requested!=="display";
  $("#login-panel").hidden=!!info || requested==="display";
  if(!info)for(const a of settingsNav.querySelectorAll('a:not(.back-link),small'))a.hidden=a.hash!=="#display";
  for(const panel of document.querySelectorAll("[data-view]"))panel.hidden=panel.dataset.view!==tab;
  for(const link of document.querySelectorAll(".settings-nav a")) {
    if(link.hash==="#"+tab){
      link.setAttribute("aria-current","page");document.title=link.textContent+" · 览库";
    }else link.removeAttribute("aria-current");
  }
  revealCurrentSetting();
  if(tab==="display")import("./scene-display.js");
  if(tab==="storage")mountStorage().catch(e=>message(e.message));
  if(info && (tab==="updates" || tab==="api"))settingsPage(tab,info);
}
let storageReady;
async function mountStorage(){
  if(!storageReady)storageReady=(async()=>{
    const response=await fetch("/library-ui/storage-pane.html");
    if(!response.ok)throw Error("暂时无法读取此页面。");
    const page=new DOMParser().parseFromString(await response.text(),"text/html");
    $("#storage-pane").replaceChildren(...page.body.childNodes);
    await import("./storage.js");
  })().catch(error=>{storageReady=null;throw error;});
  return storageReady;
}
settingsToggle.onclick=()=>{
  const expanded=!settingsNav.classList.contains("expanded");
  setSettingsMenu(expanded);
  if(expanded)settingsNav.querySelector("[aria-current]")?.focus();
};
settingsNav.addEventListener("click",event=>{
  if(event.target.closest('a[href^="#"]'))closeSettingsMenu();
});
settingsNav.addEventListener("keydown",event=>{
  if(event.key==="Escape" && settingsNav.classList.contains("expanded")){
    event.preventDefault();closeSettingsMenu();
  }
});
window.addEventListener("hashchange",()=>{closeSettingsMenu();updateView();window.scrollTo(0,0);});
function updateList(){if(settings)renderList(settings.items,info)}
$("#search-keys").oninput=updateList;
$("#filter-keys").onchange=updateList;
$("#list").onclick=e=>{
  const row=e.target.closest("tr[data-id]");
  if(!row)return;
  const k=settings.items.find(item=>item.id===row.dataset.id);
  if(e.target.closest(".key-name")){detailKey=k;showDetails(k,info);return}
  const button=e.target.closest(".dots");
  if(!button)return;
  menuKey=k;anchor=button;
  const active=!k.revoked && k.expires>Date.now()/1000;
  const copy=menu.querySelector("[data-command=copy]");
  copy.disabled=!active||!k.recoverable;
  copy.textContent=!k.recoverable?"旧版密钥无法复制":"复制密钥";
  menu.querySelector("[data-command=revoke]").hidden=!active;
  menu.showPopover();
  const rect=button.getBoundingClientRect();
  menu.style.left=Math.max(6,Math.min(innerWidth-menu.offsetWidth-6,rect.right-menu.offsetWidth))+"px";
  menu.style.top=(rect.bottom+menu.offsetHeight+5>innerHeight?Math.max(4,rect.top-menu.offsetHeight-4):rect.bottom+4)+"px";
  button.setAttribute("aria-expanded","true");
  menu.querySelector("button").focus();
};
menu.addEventListener("toggle",e=>{if(e.newState==="closed"&&anchor){anchor.setAttribute("aria-expanded","false");}});
menu.onkeydown=e=>{
  if(e.key==="Escape"){e.preventDefault();menu.hidePopover();anchor?.focus();return}
  const buttons=[...menu.querySelectorAll("button:not(:disabled):not([hidden])")];
  if(["ArrowDown","ArrowUp"].includes(e.key)){
    e.preventDefault();buttons[(buttons.indexOf(document.activeElement)+(e.key==="ArrowDown"?1:-1)+buttons.length)%buttons.length].focus();
  }
};
$("#show-code").onclick=async()=>{
  try{
    const {code}=await call("access/keys/"+encodeURIComponent(detailKey.id)+"/reveal","POST",{});
    $("#code-title").textContent=detailKey.name+" · 访问密钥";
    $("#secret").value=code;$("#copy-key").textContent="复制密钥";$("#issued").showModal();
  }catch(err){$("#detail").close();message(err.message)}
};
menu.onclick=async e=>{
  const cmd=e.target.closest("button")?.dataset.command;
  if(!cmd)return;
  const key=menuKey;
  menu.hidePopover();anchor?.focus();
  if(cmd==="view"){detailKey=key;showDetails(key,info);return}
  if(cmd==="copy"){
    try{
      const {code}=await call("access/keys/"+encodeURIComponent(key.id)+"/reveal","POST",{});
      try{
        await navigator.clipboard.writeText(code);
        message("已复制「"+key.name+"」的密钥");
      }catch{
        $("#code-title").textContent=key.name+" · 复制密钥";
        $("#secret").value=code;$("#copy-key").textContent="复制密钥";$("#issued").showModal();
        $("#copy-key").click();
      }
    }catch(err){message(err.message)}
    return;
  }
  editing={id:key.id,rename:cmd==="rename"};
  $("#edit-title").textContent=editing.rename?"修改密钥名称":"停用「"+key.name+"」？";
  $("#edit-form").elements.name.value=key.name;$("#rename-label").hidden=!editing.rename;
  $("#edit-note").textContent=editing.rename?"已分发的密钥继续有效。":"所有使用此密钥的浏览器将立即失去密钥权限。";
  $("#edit-ok").textContent=editing.rename?"保存":"停用";$("#edit-error").textContent="";$("#edit").showModal();
};
guarded($("#edit-form"),async f=>{
  await call("access/keys/"+editing.id,"PATCH",editing.rename?{name:f.get("name")}:{revoke:true});$("#edit").close();await refresh();
},$("#edit-error"));
guarded($("#login"),async f=>{await call("access/login","POST",{code:f.get("code")});location.replace("/library/");},$("#message"));
guarded($("#remote-login"),async f=>{
  await call("access/owner-login","POST",Object.fromEntries(f));location.replace("/library/");
},$("#message"));
let username="", accountReady=false;
function showPassword(show,repeat=false){
  $(repeat?"#repeat-password":"#owner-password").type=show?"text":"password";
  const button=$(repeat?"#show-repeat":"#show-password");
  button.setAttribute("aria-pressed",String(show));
  button.setAttribute("aria-label",button.title=repeat?(show?"隐藏确认密码":"显示确认密码"):(show?"隐藏密码":"显示密码"));
  button.querySelector("use").setAttribute("href","/library-ui/vendor/scene-icons.svg#"+(show?"eye-off":"eye"));
}
function closeOwnerEditor(){
  $("#credentials").hidden=true;$("#credentials").reset();showPassword(false);showPassword(false,true);
  $("#edit-owner").hidden=false;$("#edit-owner").setAttribute("aria-expanded","false");
  $("#match-error").textContent="";$("#repeat-password").removeAttribute("aria-invalid");
  $("#disable-confirm").hidden=$("#signout-confirm").hidden=true;
  $("#owner-result").textContent="";
}
function ownerDisplay({username:name,sessions}){
  username=name;
  $("#owner-name").translate=!name;
  $("#owner-name").textContent=name||"尚未设置主账号";
  $("#owner-state").textContent=name?"远程主账号已配置":"此账号可管理全部资产、分组和密钥。";
  $("#credential-panel").classList.toggle("configured",!!name);
  $("#edit-owner").textContent=name?"更改账号或密码":"设置主账号";
  $("#disable-row").hidden=$("#session-row").hidden=!name;
  $("#session-count").textContent=String(sessions||0);
  $("#sign-out-all").disabled=!sessions;
  accountReady=true;
}
async function loadOwner(){
  const state=await call("access/owner");
  if($("#credentials").hidden)ownerDisplay(state);
}
$("#edit-owner").onclick=()=>{
  closeOwnerEditor();
  $("#edit-owner").hidden=true;$("#edit-owner").setAttribute("aria-expanded","true");
  $("#credentials").hidden=false;$("#edit-warning").hidden=!username;
  $("#owner-login-name").value=username;
  $(username?"#owner-password":"#owner-login-name").focus();
};
$("#cancel-owner").onclick=()=>{closeOwnerEditor();$("#edit-owner").focus();};
$("#show-repeat").onclick=()=>showPassword($("#repeat-password").type==="password",true);
$("#show-password").onclick=()=>showPassword($("#owner-password").type==="password");
$("#credentials").oninput=()=>{
  $("#match-error").textContent="";$("#repeat-password").removeAttribute("aria-invalid");
};
guarded($("#credentials"),async f=>{
  if($("#repeat-password").value!==f.get("password")){
    $("#match-error").textContent="两次输入的密码不一致。";
    $("#repeat-password").setAttribute("aria-invalid","true");
    $("#repeat-password").focus();return;
  }
  await call("access/owner","POST",Object.fromEntries(f));
  closeOwnerEditor();await loadOwner();
  $("#owner-result").textContent="已保存主账号。";$("#edit-owner").focus();
},$("#owner-result"));
function confirmOwner(op,button,action,result){
  const panel=$("#"+op+"-confirm"), cancel=$("#cancel-"+op), submit=$("#confirm-"+op);
  button.onclick=()=>{
    $("#disable-confirm").hidden=$("#signout-confirm").hidden=true;
    panel.hidden=false;cancel.focus();
  };
  cancel.onclick=()=>{panel.hidden=true;button.focus();};
  submit.onclick=async()=>{
    submit.disabled=true;
    try{
      await call("access/owner","POST",action);
      closeOwnerEditor();await loadOwner();$("#owner-result").textContent=result;$("#edit-owner").focus();
    }catch(e){$("#owner-result").textContent=e.message;}
    finally{submit.disabled=false;}
  };
}
confirmOwner("disable",$("#disable-owner"),{disable:true},"远程主账号登录已关闭。");
confirmOwner("signout",$("#sign-out-all"),{sign_out_all:true},"所有远程主账号已退出。");
$("#logout").onclick=async()=>{try{await call("access/logout","POST",{});location.replace("/library/");}catch(e){message(e.message);}};
try{
  const state=await call("info");
  $("#logout").hidden=!state.shared||!["key","lead","member"].includes(state.actor?.role);
  if(state.actor?.role==="lead"){
    info=await call("v1/info");await refresh();$("#owner").hidden=false;
    $("#product-version").textContent=versionLabel(info);
    $("#product-version").setAttribute("aria-label","当前版本 "+versionLabel(info)+"，查看软件版本更新");
    $("#product-version").hidden=false;
    updateView();
    document.addEventListener("visibilitychange",()=>{
      if(!document.hidden && !document.querySelector("dialog[open]"))refresh().catch(e=>message(e.message));
    });
    setInterval(()=>{
      if(document.hidden)return;
      if(accountReady && !$("#credential-panel").hidden && $("#credentials").hidden)loadOwner().catch(e=>message(e.message));
      if($("#detail").open && detailKey)showDetails(detailKey,info);
      if(!menu.matches(":popover-open") && !$("#list").contains(document.activeElement))updateList();
    },15000);
    if(location.hostname==="127.0.0.1"){
      await loadOwner();$("#role-owner").hidden=$("#account-link").hidden=false;updateView();
      $("#logout").hidden=true;
    }
  }else updateView();
}catch(e){updateView();if(!location.hash.startsWith("#display"))message(e.message);}

