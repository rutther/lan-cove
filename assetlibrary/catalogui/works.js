import {storageName,newRequestKey} from "./common.js";
const $ = id => document.getElementById(id);
const body = $("content");
const html = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const attr = html;
const userText = value => '<span translate="no">'+html(value)+'</span>';
const timestamp = value => '<time datetime="'+attr(value)+'">'+html(new Date(value).toLocaleString(document.documentElement.lang))+'</time>';
document.addEventListener("lancove:languagechange", () => {
  for (const date of document.querySelectorAll("time[datetime]")) date.textContent = new Date(date.dateTime).toLocaleString(document.documentElement.lang);
});
const endpoint = "/api/v2";
let library, current, snapshot, items = [], deliveries = [];
let search = sessionStorage.getItem("works-search") || "";
let locale = sessionStorage.getItem("works-locale") || "zh-CN";
let channel = sessionStorage.getItem("works-channel") || "内部审片";
let generation = 0;
let source=sessionStorage.getItem("works-source")||"", sources=[];
let pageCursor="",nextPage=null,previousPages=[];
async function api(path, method="GET", data, key) {
  const url = path.startsWith("/api/") ? path : endpoint+path;
  const headers = {"X-Library-Request":"1"};
  if (library) headers["X-Library-ID"] = library.library_id;
  if (data !== undefined) headers["Content-Type"] = "application/json";
  if (key) headers["Idempotency-Key"] = key;
  const response = await fetch(url,{method,headers,body:data===undefined?undefined:JSON.stringify(data)});
  const obj = await response.json();
  if (!response.ok) throw new Error(obj.message || obj.error || "请求失败");
  return obj;
}
const button = (id,name,primary=false) => '<button type="button" data-action="'+id+'"'+(primary?' class="primary"':'')+'>'+name+'</button>';
const label = n => "V"+String(n).padStart(3,"0");
const reviewName = value => ({approve:"已通过",return:"已退修"}[value] || "待审");
const filter = () => "?locale="+encodeURIComponent(locale)+"&channel="+encodeURIComponent(channel)+"&last_valid=true";
function filters() {
  return '<label>语言<input id="locale" value="'+attr(locale)+'"></label><label>交付渠道<input id="channel" value="'+attr(channel)+'"></label>'+button("filter","应用筛选");
}
async function render() {
  const seq = ++generation;
  $("message").hidden=true;
  const [workId,sid] = location.hash.slice(1).split("/");
  if (!workId) {
    body.innerHTML='<p role="status">正在读取作品…</p>';
    const data=await api("/works?"+new URLSearchParams({summary:1,q:search,source,locale,channel,cursor:pageCursor}));
    if(seq!==generation)return;
    sources=data.directories;
    $("library-name").textContent=sources.find(d=>d.current)?.name||storageName(library.name);
    nextPage=data.next_cursor;
    const directories=new Map(sources.map(d=>[d.key,d]));
    const name=d=>d.name+(sources.filter(s=>s.name===d.name).length>1?" · "+d.key.slice(0,6):"");
    const rows=data.items.map(w=>{
      const dir=directories.get(w.source);
      const link=dir.current?'href="#'+attr(w.id)+'"':'href="#'+attr(w.id)+'" data-owner="'+attr(dir.key)+'"';
      return '<article class="work-record"><div><a '+link+'><strong translate="no">'+html(w.name)+'</strong></a>'+
        '<small translate="no">'+html(name(dir))+'</small></div><div><small>当前版本</small><span>'+
        (w.snapshot?label(w.seq):"尚无版本")+'</span></div><div><small>审核</small><span>'+
        (w.snapshot?reviewName(w.decision):"—")+'</span></div><div><small>最近交付</small><span>'+
        (w.delivered?label(w.delivered):"尚无交付")+'</span></div><a class="secondary" '+link+'>查看作品</a></article>';
    }).join("");
    const offline=sources.filter(d=>d.offline&&(!source||d.key===source));
    const missing=source&&!directories.has(source);
    const warning=offline.length||missing?'<div class="work-error" role="alert">目录暂时不可用　'+
      offline.map(d=>userText(name(d))).join("、")+button("retry","重试")+button("reset","全部目录")+'</div>':"";
    const empty=search||pageCursor?'<h2>没有符合条件的作品</h2>'+button("reset","清除筛选"):
      source?'<h2>这个目录还没有作品</h2>'+button("reset","全部目录"):'<h2>还没有作品</h2><p>新建作品后，可以添加镜头、保存版本并登记交付。</p>'+button("new","创建第一部作品",true);
    const choices=sources.map(d=>'<option translate="no" value="'+attr(d.key)+'" '+(source===d.key?"selected":"")+'>'+html(name(d))+'</option>').join("");
    body.innerHTML='<div class="bar"><h1>作品</h1>'+button("new","新建作品",true)+'</div>'+
      '<div class="work-query"><label>作品名称<input id="q" type="search" value="'+attr(search)+'"></label>'+
      '<label>来源<select id="work-source"><option value="">全部目录</option>'+choices+'</select></label>'+
      '<fieldset><legend>仅筛选最近交付</legend>'+filters()+'</fieldset></div>'+warning+
      (rows||(warning?"":'<div class="work-empty">'+empty+'</div>'));
    $("work-source").onchange=()=>act("filter").catch(error);
    if(previousPages.length||nextPage)body.insertAdjacentHTML("beforeend",'<div class="bar">'+
      (previousPages.length?button("previous","上一页"):"")+(nextPage?button("next","下一页"):"")+'</div>');
    return;
  }
  const [w,versions,hist] = await Promise.all([api("/works/"+workId),api("/works/"+workId+"/snapshots"),api("/works/"+workId+"/deliveries")]);
  const last=hist.items.find(d=>!d.withdrawn && d.channel===channel && d.locale===locale);
  const id=sid || last?.snapshot_id || versions.items[0]?.id;
  const selected=id?await api("/snapshots/"+id):null;
  if(seq!==generation)return;
  if(selected && selected.work_id!==workId)throw new Error("指定版本属于另一部作品。");
  current=w;items=versions.items;deliveries=hist.items;snapshot=selected;
  body.innerHTML='<a href="#">← 全部作品</a><div class="bar"><h1 translate="no">'+html(w.name)+'</h1>'+button("shot","添加镜头")+button("freeze","冻结新版本",true)+'</div><div class="grid"><div>'+
    (selected?player(selected):'<section class="panel"><h2>尚无作品版本</h2>添加镜头并选入实际使用的资产文件，即可冻结第一个版本。</section>')+
    '</div><aside><section class="panel version-index"><h2>各版产物</h2><details class="channel-setup"><summary translate="no">'+html(locale+" · "+channel)+'</summary><div class="bar">'+filters()+'</div></details><p class="last-delivery">'+(last?'上次交付 <a href="#'+w.id+'/'+last.snapshot_id+'">'+label(last.version_number)+'</a>':'尚无交付')+'</p>'+
    items.map(v=>'<a class="item timeline-version" '+(v.id===selected?.id?'aria-current="page" ':'')+'href="#'+w.id+'/'+v.id+'"><strong>'+label(v.seq)+'</strong><em>'+reviewName(v.decision)+'</em><small>'+html(v.note)+'</small></a>').join("")+'</section><section class="panel"><h2>工作镜头</h2>'+w.shots.map(s=>'<p translate="no">'+html(s.name)+'</p>').join("")+'</section></aside></div>'+
    (selected?composition(selected):'')+'<section class="panel"><h2>交付记录</h2>'+ (hist.items.map(d=>'<p>'+[label(d.version_number),userText(d.locale),userText(d.channel),userText(d.recipient),timestamp(d.delivered_at),d.withdrawn?"<span>已撤回</span> · "+userText(d.withdrawn):"<span>已交付</span>"].join(" · ")+
    (d.withdrawn?'':' <button data-withdraw="'+d.id+'">撤回</button>')+'</p>').join("")||'尚无交付')+'</section>';
}
function player(s) {
  const url=endpoint+"/view/"+s.id+"/"+s.manifest.entry.split("/").map(encodeURIComponent).join("/");
  const view = !s.availability.playable?'<p>观看所需文件缺失</p>':/\.(mp4|webm|mov|ogg)$/i.test(s.manifest.entry)?'<video class="stage" controls src="'+attr(url)+'"></video>':'<iframe class="stage" sandbox="allow-scripts" title="作品 '+label(s.seq)+'" src="'+attr(url)+'"></iframe>';
  return '<section class="panel"><h2>'+label(s.seq)+' · '+reviewName(s.review?.decision)+'</h2>'+view+'<p translate="no">'+html(s.note)+'</p><div class="bar">'+
  (s.review?(s.review.decision==="approve"?button("deliver","登记交付",true):''):button("review","审看这版",true))+button("derive","从此版继续")+button("checkout","恢复源工程")+(items.length>1?button("compare","比较版本"):'')+'</div><div id="comparison"></div></section>';
}
function composition(s) {
  const m=s.manifest;
  function file(f) {
    const source="/api/v2/content/"+encodeURIComponent(f.version_id)+"/"+f.part_key.split("/").map(encodeURIComponent).join("/");
    return '<div class="file path"><strong translate="no">'+html(f.part_key)+' · '+html(f.role)+'</strong>'+userText(f.mount)+'<br><a href="'+attr(source)+'">取回这版文件</a>　<a href="/library/#/a/'+attr(f.asset_id)+'?v='+attr(f.version_id)+'&amp;f='+f.ordinal+'">资产详情</a></div>';
  }
  return '<section class="panel"><h2>这版用了什么</h2><p>'+ (s.availability.editable?'编辑所需文件齐备':'编辑文件缺失或未约定')+' · '+timestamp(s.availability.verified_at)+'</p>'+
  s.availability.missing.map(f=>'<p class="path"><span>缺件</span> · '+userText(f.mount)+'</p>').join("")+
  m.shots.map(shot=>'<details open><summary>'+userText(shot.name)+(shot.timebase?' · '+(shot.in_tick*shot.timebase.num/shot.timebase.den).toFixed(2)+'–'+(shot.out_tick*shot.timebase.num/shot.timebase.den).toFixed(2)+' 秒':'')+'</summary>'+m.files.filter(f=>shot.mounts.includes(f.mount)).map(file).join("")+'</details>').join("")+
  '<details><summary>完整清单 · '+m.files.length+' 个文件</summary>'+m.files.map(file).join("")+'</details></section>';
}
const field = (name,title,value="",type="text") => '<label class="field">'+title+'<input required name="'+name+'" type="'+type+'" value="'+attr(value)+'"></label>';
const options = (pairs, keepNames=false) => pairs.map(([v,t])=>'<option value="'+attr(v)+'"'+(keepNames && v ? ' translate="no"' : '')+'>'+html(t)+'</option>').join("");
const select = (name,title,pairs) => '<label class="field">'+title+'<select name="'+name+'">'+options(pairs,["project_id","asset","shot"].includes(name))+'</select></label>';
function form(title,fields,submit) {
  $("form-title").textContent=title;$("fields").innerHTML=fields;$("form-error").textContent="";
  const key=newRequestKey();
  $("work-form").onsubmit=async e=>{
    e.preventDefault();const b=e.submitter;b.disabled=true;
    try{await submit(Object.fromEntries(new FormData(e.target)),key);$("action").close();await refresh();}
    catch(err){$("form-error").textContent=err.message;}finally{b.disabled=false;}
  };
  $("action").showModal();
}
async function act(id) {
  if(id==="next" && nextPage){previousPages.push(pageCursor);pageCursor=nextPage;return render();}
  if(id==="previous" && previousPages.length){pageCursor=previousPages.pop();return render();}
  if(id==="retry")return render();
  if(id==="reset"){
    search=source=pageCursor="";previousPages=[];
    sessionStorage.removeItem("works-source");sessionStorage.removeItem("works-search");
    return render();
  }
  if(id==="filter"){
    if($("work-source")){
      source=$("work-source").value;
      sessionStorage.setItem("works-source",source);
    }
    pageCursor="";previousPages=[];
    locale=$("locale").value.trim();channel=$("channel").value.trim();
    if($("q"))search=$("q").value.trim();
    for(const [k,v] of [["search",search],["locale",locale],["channel",channel]])sessionStorage.setItem("works-"+k,v);
    return render();
  }
  if(id==="new"){
    const dir=sources.find(d=>d.key===source);
    if(source&&(!dir||dir.offline))throw new Error("目录暂时不可用");
    if(dir&&!dir.current)return openWork(dir,"");
    const desk=await api("/api/desk");
    return form("新建作品",field("name","作品名")+select("project_id","项目",[...desk.projects.map(p=>[p.id,p.name]),["","新建同名项目"]]),async(d,k)=>{
      if(!d.project_id)d.project_id=(await api("/api/projects","POST",{name:d.name})).id;
      const w=await api("/works","POST",d,k);location.hash=w.id;
    });
  }
  const wp="/works/"+current.id;
  if(id==="shot")return form("添加镜头",field("name","镜头名称"),(d,k)=>api(wp+"/shots","POST",{...d,expected_rev:current.rev},k));
  if(id==="derive")return form("从 "+label(snapshot.seq)+" 继续",field("note","本次变更说明"),async(d,k)=>{
    const v=await api(wp+"/snapshots","POST",{...d,parent_snapshot_id:snapshot.id,expected_rev:current.rev},k);location.hash=current.id+"/"+v.id;
  });
  if(id==="freeze")return freezeForm(wp);
  if(id==="review")return form("审看 "+label(snapshot.seq),select("decision","结论",[["approve","通过"],["return","退修"]])+'<label class="field">意见<textarea name="note"></textarea></label>',(d,k)=>api("/snapshots/"+snapshot.id+"/reviews","POST",{...d,expected_rev:current.rev},k));
  if(id==="deliver")return form("登记 "+label(snapshot.seq)+" 的交付",field("locale","语言",locale)+field("channel","渠道",channel)+field("recipient","交付对象")+select("scope","交付范围",[["playable","观看件"],["editable","观看件与可编辑工程"]])+select("audience","使用范围",[["internal","内部"],["public","公开"]])+field("date","实际交付时间",new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16),"datetime-local"),async(d,k)=>{
    const p=await api("/deliveries/preflight","POST",{...d,snapshot_id:snapshot.id});
    await api("/deliveries","POST",{preflight_id:p.id,expected_rev:p.rev,recipient:d.recipient,delivered_at:new Date(d.date).toISOString()},k);
  });
  if(id==="checkout")return form("恢复 "+label(snapshot.seq)+" 的源工程",field("target","新工作目录的完整路径"),async(d,k)=>{
    const r=await api("/checkouts","POST",{...d,snapshot_id:snapshot.id,library_id:library.library_id},k);$("library-name").textContent="已恢复到 "+r.entry;
  });
  if(id==="compare")return form("与 "+label(snapshot.seq)+" 比较",select("other","选择另一版",items.filter(v=>v.id!==snapshot.id).map(v=>[v.id,label(v.seq)])),async d=>{
    const diff=await api(wp+"/compare?left="+snapshot.id+"&right="+d.other);
    comparison={id:snapshot.id,other:await api("/snapshots/"+d.other),time:0,shots:diff.shots,
      text:diff.changes.map(c=>c.mount+" · "+(!c.left?"新增":!c.right?"移除":"已变更")).join("\n")||"文件清单一致"};
  });
}
let comparison;
async function freezeForm(wp){
  const list=await api("/api/v1/assets?limit=100&sort=name");
  const picked=[];
  form("冻结新版本",field("note","版本说明")+
    '<div class="bar"><label>查找资产<input id="pick-query" type="search"></label><button type="button" id="pick-search">查找</button></div>'+
    select("asset","资产",list.items.map(a=>[a.id,a.name]))+
    '<label class="field">固定版本<select id="pick-version"></select></label><label class="field">文件<select id="pick-file"></select></label>'+
    '<label class="field">包内路径<input id="pick-mount"></label>'+select("usage","用于",[["both","观看与编辑"],["editing","仅编辑"],["distribution","随包分发"]])+
    '<label class="field">文件角色<input id="pick-role" value="original"></label>'+
    select("shot","采用镜头",[["","作品共用"],...current.shots.map(s=>[s.id,s.name])])+
    '<button type="button" id="pick-add">加入清单</button><ul id="picked"></ul><label class="field">观看入口<select name="entry"></select></label>'+
    '<details><summary>使用工程已有的清单</summary><input name="manifest" type="file" accept=".json"></details>',async(d,k)=>{
      let m;
      if(d.manifest?.size)m=JSON.parse(await d.manifest.text());
      else m={files:picked.map(({shot,...f})=>f),entry:d.entry,
        shots:current.shots.map(s=>({shot_id:s.id,mounts:picked.filter(f=>f.shot===s.id).map(f=>f.mount)}))};
      const v=await api(wp+"/snapshots","POST",{...m,note:d.note,expected_rev:current.rev},k);location.hash=current.id+"/"+v.id;
    });
  const fields=$("fields"), asset=fields.querySelector("[name=asset]"), versions=$("pick-version"), files=$("pick-file");
  let sequence=0;
  async function refreshFiles(){
    const seq=++sequence, key=asset.value, vid=versions.value;
    files.replaceChildren();$("pick-mount").value="";
    if(!key||!vid)return;
    const data=await api("/assets/"+encodeURIComponent(key)+"/versions/"+encodeURIComponent(vid)+"/members");
    if(seq!==sequence)return;
    const rows=data.source_mode==="source_only"?[]:data.source_mode==="referenced"?data.external:data.members;
    files.innerHTML=options(rows.map(f=>[f.part_key,f.part_key]),true);
    $("pick-mount").value=files.value;
    $("form-error").textContent=data.source_mode==="source_only"?"此版仅登记出处，请选择含原件的版本。":"";
  }
  async function refreshAsset(){
    const seq=++sequence,key=asset.value;
    versions.replaceChildren();files.replaceChildren();$("pick-mount").value="";
    const item=key?await api("/api/v1/assets/"+encodeURIComponent(key)):null;
    if(seq!==sequence)return;
    versions.innerHTML=options((item?.versions||[]).map(v=>[v.id,label(v.num)]));await refreshFiles();
  }
  asset.onchange=()=>refreshAsset().catch(error);versions.onchange=()=>refreshFiles().catch(error);files.onchange=()=>$("pick-mount").value=files.value;
  $("pick-search").onclick=async()=>{const res=await api("/api/v1/assets?limit=100&q="+encodeURIComponent($("pick-query").value));
    asset.innerHTML=options(res.items.map(a=>[a.id,a.name]),true);await refreshAsset();};
  function display(){
    $("picked").replaceChildren();for(const [idx,f] of picked.entries()){const li=document.createElement("li");li.innerHTML=userText(f.mount)+" ";const rm=document.createElement("button");
      rm.type="button";rm.textContent="移除";rm.onclick=()=>{picked.splice(idx,1);display();};li.append(rm);$("picked").append(li);}
    const entry=fields.querySelector("[name=entry]"),old=entry.value;
    entry.innerHTML=options(picked.filter(f=>f.required_for.includes("playback")).map(f=>[f.mount,f.mount]),true);
    if([...entry.options].some(o=>o.value===old))entry.value=old;
  }
  $("pick-add").onclick=()=>{
    const mode=fields.querySelector("[name=usage]").value,mount=$("pick-mount").value.trim();
    if(!files.value || !mount || picked.some(f=>f.mount.toLowerCase()===mount.toLowerCase())){$("form-error").textContent="请选择文件，并填写尚未使用的包内路径。";return;}
    $("form-error").textContent="";picked.push({asset_id:asset.value,version_id:versions.value,part_key:files.value,mount,role:$("pick-role").value,
      required_for:mode==="both"?["playback","editing"]:[mode],shot:fields.querySelector("[name=shot]").value});display();};
  await refreshAsset();
}
function showComparison() {
  const box=$("comparison");
  if(!box || !comparison || comparison.id!==snapshot?.id)return;
  const shots=snapshot.manifest.shots;
  const shot=shots.find(s=>s.shot_id===comparison.shotId)||shots[0];
  function panel(s){
    const match=s.manifest.shots.find(x=>x.shot_id===shot?.shot_id);
    if(!match)return '<p>'+label(s.seq)+' · 此版没有这个镜头</p>';
    const start=match.timebase?match.in_tick*match.timebase.num/match.timebase.den:0;
    const end=match.timebase?match.out_tick*match.timebase.num/match.timebase.den:Infinity;
    const time=start+comparison.time;
    if(time>=end)return '<p>'+label(s.seq)+' · 该时刻超过镜头区间</p>';
    const url=endpoint+"/view/"+s.id+"/"+s.manifest.entry.split("/").map(encodeURIComponent).join("/");
    return '<div><strong>'+label(s.seq)+' · '+time.toFixed(2)+' 秒</strong>'+
      (/\.(mp4|webm|mov)$/i.test(s.manifest.entry)?'<video class="stage" controls src="'+attr(url+"#t="+time)+'"></video>':
      '<iframe class="stage" sandbox="allow-scripts" title="对照 '+label(s.seq)+'" src="'+attr(url+"?t="+time)+'"></iframe>')+'</div>';
  }
  box.innerHTML='<h2>同镜对照</h2><div class="bar">'+select("shot","镜头",shots.map(s=>[s.shot_id,s.name]))+
    field("seek","镜头内秒数",comparison.time,"number")+button("seek","定位")+'</div><div class="compare-pair">'+panel(snapshot)+panel(comparison.other)+'</div><p class="path"></p>';
  if(shot)box.querySelector("select").value=shot.shot_id;
  box.querySelector("input").step="0.01";box.querySelector("input").min="0";
  box.querySelector("p.path").innerText=comparison.text;
  box.querySelector("[data-action=seek]").onclick=e=>{e.stopPropagation();comparison.shotId=box.querySelector("select").value;
    comparison.time=Math.max(0,Number(box.querySelector("input").value)||0);showComparison();};
}
async function refresh() {await render();showComparison();}
function error(err){
  if(body.querySelector("[role=status]"))body.innerHTML='<div class="work-empty">'+button("retry","重试")+'</div>';
  $("message").hidden=false;$("message").textContent=err.message;}
async function openWork(dir,work){
  const {url}=await api("/api/v1/desktop/directories/"+dir.key+"/open","POST",{binding:dir.binding,...(work?{work}:{})});
  location.assign(new URL("/works/?from=directory"+(work?"#"+work:"&new=1"),url));
}
body.addEventListener("click",e=>{
  const link=e.target.closest("[data-owner]");
  if(link){
    e.preventDefault();
    openWork(sources.find(d=>d.key===link.dataset.owner),link.hash.slice(1)).catch(error);
    return;
  }
  if(e.target.matches("a[href='#']")&&location.search.includes("from=directory")&&history.length>1){
    e.preventDefault();history.back();return;
  }
  const b=e.target.closest("button");if(!b)return;
  if(b.dataset.withdraw)form("撤回交付",field("reason","撤回原因"),(d,k)=>api("/deliveries/"+b.dataset.withdraw+"/withdraw","POST",{...d,expected_rev:current.rev},k));
  else act(b.dataset.action).catch(error);
});
body.addEventListener("keydown",e=>{if(e.key==="Enter" && e.target.matches("#q,#locale,#channel"))act("filter").catch(error);});
$("cancel").onclick=()=>$("action").close();
window.addEventListener("hashchange",()=>refresh().catch(error));
try{library=await api("/info");$("library-name").textContent=storageName(library.name);await refresh();
  if(location.search.includes("new=1")&&!location.hash){
    source=sources.find(d=>d.current)?.key||"";
    history.replaceState(null,"","?from=directory");
    await act("new");
  }
}catch(err){error(err);}

