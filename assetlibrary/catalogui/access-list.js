import {$,escape as h,folderPath} from "./common.js";

const nowSeconds=()=>Date.now()/1000;
export const formatTime=t=>t?new Date(t*1000).toLocaleString(window.LanCoveI18n.language,{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hour12:false}):"尚未使用";
function lifetime(k,now){
  const duration=Math.max(1,k.expires-k.created);
  const seconds=Math.max(0,k.expires-now);
  const fraction=k.revoked?0:Math.min(1,seconds/duration);
  const soon=seconds<=Math.min(3*86400,duration/5);
  const status=k.revoked?"已停用":!seconds?"已过期":soon?"即将到期":k.last_used?"已使用":"待使用";
  let left;
  if(seconds>=86400)left=Math.floor(seconds/86400)+" 天 "+Math.floor(seconds%86400/3600)+" 小时";
  else if(seconds>=3600)left=Math.floor(seconds/3600)+" 小时 "+Math.floor(seconds%3600/60)+" 分钟";
  else left=seconds<60?"不足 1 分钟":Math.floor(seconds/60)+" 分钟";
  return {status,fraction,label:k.revoked||!seconds?status:"剩余 "+left};
}
function meter(k,t){
  return '<div class="key-meter"><span>'+h(t.label)+'</span><progress max="1" value="'+t.fraction+'" aria-label="剩余有效期" aria-valuetext="'+h(t.label)+'"></progress><small>'+formatTime(k.expires)+' 到期</small></div>';
}
function scope(k,info){return k.all_folders?"全部目录":k.folders.map(id=>folderPath(info,id)).filter(Boolean).join("、")||"授权目录已删除"}
export function renderList(keys,info){
  const now=nowSeconds(),filter=$("#filter-keys").value,query=$("#search-keys").value.trim().toLocaleLowerCase();
  const rows=[];
  for(const k of keys){
    const t=lifetime(k,now);
    if(!k.name.toLocaleLowerCase().includes(query)||(filter!=="全部状态"&&filter!==t.status))continue;
    rows.push('<tr data-id="'+h(k.id)+'"><td><button translate="no" class="key-name" data-command="view">'+h(k.name)+'</button></td><td'+(!k.all_folders?' translate="no"':"")+'>'+h(scope(k,info))+'</td><td><span class="key-state" data-state="'+t.status+'">'+t.status+'</span></td><td>'+meter(k,t)+'</td><td>'+formatTime(k.last_used)+'</td><td><button class="dots" aria-label="管理 '+h(k.name)+'" aria-controls="key-menu" aria-expanded="false">•••</button></td></tr>');
  }
  $("#count").textContent=keys.length;
  $("#no-issued").hidden=keys.length!==0;
  $(".key-tools").hidden=$(".key-table").hidden=keys.length===0;
  $("#list").innerHTML=rows.join("")||'<tr><td colspan="6" class="no-keys">'+(keys.length?'没有匹配的密钥。请调整名称或状态。':'尚未发放密钥。点击「新建密钥」设置访问目录和有效期。')+'</td></tr>';
}
export function showDetails(k,info){
  const t=lifetime(k,nowSeconds());
  const rights=["浏览",k.can_download&&"下载原文件",k.can_upload&&"上传文件",k.can_create&&"新建资产",k.can_group&&"新建资产组"].filter(Boolean);
  const facts={"状态":t.status,"可访问目录":scope(k,info),"权限":rights,"发放时间":formatTime(k.created),"最近使用":formatTime(k.last_used)};
  $("#detail-title").translate=false;$("#detail-title").textContent=k.name;
  $("#key-facts").innerHTML=Object.entries(facts).map(([label,value])=>"<dt>"+label+"</dt><dd"+(label==="可访问目录"&&!k.all_folders?' translate="no"':"")+">"+(Array.isArray(value)?value.map(v=>"<span>"+h(v)+"</span>").join(" · "):h(value))+"</dd>").join("")+"<dt>有效期</dt><dd>"+meter(k,t)+"</dd>"+(!k.recoverable?"<dt>旧版密钥</dt><dd>仅保存了摘要。需要重新分发时，请新建密钥。</dd>":"");
  $("#show-code").hidden=!k.recoverable||k.revoked||k.expires<=nowSeconds();
  if(!$("#detail").open)$("#detail").showModal();
}
