"use strict";

const phases={queued:"待分派",working:"制作中",review:"待审",changes:"退修中",ready:"待交付",delivered:"已交付"};
const verbs={create:"建立需求",edit:"修改制作要求",assign:"调整分工",submit:"提交版本",approve:"审定通过",return:"退回修改",deliver:"登记交付"};
let session=null,desk=null,job=null;
let lastTick=null,syncInFlight=false;
const workFilter={phase:"active",project:"",person:"",q:""};

function isLead(){return session?.actor?.role==="lead";}
function can(member){return isLead()||session?.actor?.id===member;}
function pill(k){return `<span class="phase ${k}"><i></i>${esc(phases[k])}</span>`;}
function memberOptions(){return desk.members.map(m=>[m.id,m.name,true]);}
function day(s){return s?s.slice(5).replace("-","/"):"未定";}
function overdue(j){const d=new Date();d.setHours(0,0,0,0);return j.due&&new Date(j.due+"T00:00:00")<d&&j.status!=="delivered";}
function leadNext(j){return j.status==="review"?j.reviewer_name:j.status==="queued"?"组长":j.status==="delivered"?"":j.owner_name;}
function nextId(j){return j.status==="review"?j.reviewer:j.status==="queued"?"lead":j.status==="delivered"?null:j.owner;}
function jobThumb(j){
  const hash=desk.previews[j.version];
  if(hash)return `<img class="jobthumb" src="/api/images/${hash}" alt="">`;
  return '<span class="jobthumb plain" aria-hidden="true"><span></span></span>';
}
async function sessionReady(page,key){
  if(page==="invite"&&key){
    const token=key; history.replaceState(null,"","#/desk");
    try {await api("session/exchange","POST",{token});location.replace("/library/");return false;}
    catch(e){main.innerHTML=title("邀请未生效",e.message);return false;}
  }
  if(!session){
    session=await api("info");
    if(session.shared&&session.actor)lastTick=(await api("sync")).tick;
    if(session.shared&&session.actor&&!isLead())workFilter.phase="mine";
  }
  document.body.classList.toggle("participant",!isLead());
  $("#identity").textContent=session.shared?(session.actor?"团队模式 · "+session.actor.name:"团队模式"):"单机模式 · 组长";
  if(!session.actor){
    document.title="加入团队 · 资产组工作台";
    main.innerHTML=title("加入资产组","请打开组长为你生成的邀请链接。在这台设备登录后即可处理分派给你的工作。");
    return false;
  }
  return true;
}
function workTitle(){
  return title("制作任务","安排资产需求，跟进制作、审定与交付。",isLead()?btn("＋ 新建任务","new-job","primary"):"");
}
function taskRow(j){
  const person=leadNext(j);
  return `<a class="jobrow" href="#/job/${j.id}">${jobThumb(j)}<span class="jobcopy"><strong><span translate="no">${esc(j.title)}</span>${j.priority==="high"?'<span class="priority">优先</span>':""}</strong><small translate="no">${esc(j.project_name)} · ${esc(j.place)}</small><small class="mobileperson">${person?"当前经手 · "+esc(person):""}</small></span>
    <span class="statuscell">${pill(j.status)}</span><span class="nextperson"${person&&j.status!=="queued"?' translate="no"':""}>${esc(person||"已交接")}</span><span class="deadline ${overdue(j)?"late":""}">${overdue(j)?"逾期 ":""}${esc(day(j.due))}</span></a>`;
}
function matches(j){
  const s=workFilter;
  return (!s.project||j.project===s.project)&&(!s.person||(s.person.startsWith("turn/")?nextId(j)===s.person.slice(5):[j.owner,j.reviewer].includes(s.person)))
  &&(!s.q||[j.title,j.place,j.project_name,j.owner_name||"",j.reviewer_name||""].join(" ").toLocaleLowerCase().includes(s.q.trim().toLocaleLowerCase()));
}
function sortJobs(rows){
  return rows.sort((a,b)=>Number(a.status==="delivered")-Number(b.status==="delivered")||(a.due||"9999").localeCompare(b.due||"9999")||Number(b.priority==="high")-Number(a.priority==="high")||b.changed.localeCompare(a.changed));
}
function drawJobs(){
  const all=desk.jobs.filter(matches);
  const tabs=[["active","进行中",all.filter(j=>j.status!=="delivered").length],["queued","待分派",all.filter(j=>j.status==="queued").length],["review","待审",all.filter(j=>j.status==="review").length],["changes","退修",all.filter(j=>j.status==="changes").length],["delivered","已交付",all.filter(j=>j.status==="delivered").length],["all","全部",all.length]];
  $("#phase-tabs").innerHTML=tabs.map(([v,t,n])=>`<button data-do="phase" data-id="${v}" aria-pressed="${v===workFilter.phase}">${t} <span>${n}</span></button>`).join("");
  if(session.shared){
    const mine=all.filter(j=>nextId(j)===session.actor.id).length;
    $("#phase-tabs").insertAdjacentHTML("afterbegin",'<button data-do="phase" data-id="mine" aria-pressed="'+(workFilter.phase==="mine")+'">我的待办 <span>'+mine+'</span></button>');
  }
  const list=sortJobs(all.filter(j=>workFilter.phase==="mine"?nextId(j)===session.actor.id:workFilter.phase==="active"?j.status!=="delivered":workFilter.phase==="all"||j.status===workFilter.phase));
  $("#joblist").innerHTML=list.length?'<div class="jobheads"><span>任务 / 交付位置</span><span>阶段</span><span>当前经手</span><span>截止</span></div>'+list.map(taskRow).join(""):'<p class="mutedblock">当前筛选下没有任务。</p>';
}
function board(){
  document.title="制作任务 · 资产组工作台";
  if(!desk.jobs.length){
    const demoReady=desk.projects.length===0&&desk.members.length===1;
    main.innerHTML=workTitle()+`<section class="empty"><h2>安排第一项制作任务</h2><p>写下项目、交付位置和需要的资产。制作者和审定人可以在派工时指定。</p><div class="row">${isLead()?btn("新建制作任务","new-job","primary"):""}${isLead()&&demoReady?btn("体验示例项目","team-demo"):""}</div></section>`;return;
  }
  const ongoing=desk.jobs.filter(j=>j.status!=="delivered");
  const people=desk.members.map(m=>[m,ongoing.filter(j=>nextId(j)===m.id&&j.status!=="review").length,ongoing.filter(j=>j.reviewer===m.id&&j.status==="review").length]).filter(([,prod,rev])=>prod+rev);
  const personFilter=memberOptions();
  if(workFilter.person.startsWith("turn/")){
    const m=desk.members.find(x=>x.id===workFilter.person.slice(5));
    if(m)personFilter.unshift([workFilter.person,"当前经手 · "+m.name]);
  }
  main.innerHTML=workTitle()+`<div class="workgrid"><section class="workmain"><div class="phasebar" id="phase-tabs" aria-label="按阶段筛选"></div>
    <div class="tools tasktools">${search("work-q","搜索任务或交付位置",workFilter.q)}<div class="filters">${selectFilter("work-project","全部项目",desk.projects.map(p=>[p.id,p.name,true]),workFilter.project)}${selectFilter("work-person","全部成员",personFilter,workFilter.person)}</div></div>
    <div class="joblist" id="joblist"></div></section><aside class="workside"><div class="sectionhead"><h2>成员分工</h2><a href="#/members" class="link">查看成员</a></div>
    ${people.length?people.map(([m,prod,rev])=>`<button class="personline" data-do="pick-turn" data-id="${m.id}"><span class="avatar">${esc(m.name.slice(-1))}</span><span><strong translate="no">${esc(m.name)}</strong><small>${[prod?prod+" 项经手":"",rev?rev+" 项待审":""].filter(Boolean).join(" · ")}</small></span></button>`).join(""):"<p class='dim'>尚未派工。</p>"}
    </aside></div>`;
  drawJobs();
}
function projectsView(){
  document.title="项目 · 资产组工作台";
  main.innerHTML=title("项目","按项目查看需求、交付位置与进度。",isLead()?btn("＋ 新建项目","new-project","primary"):"")+
    (desk.projects.length?`<div class="records">${desk.projects.map(p=>{
      const rows=desk.jobs.filter(j=>j.project===p.id);return `<article class="record"><h2 translate="no">${esc(p.name)}</h2><p translate="no">${esc(p.brief)}</p>
        <div class="split"><span class="meta">进行中 ${rows.filter(j=>j.status!=="delivered").length} · 已交付 ${rows.filter(j=>j.status==="delivered").length}</span>${btn("查看任务","pick-project","smallbtn",p.id)}</div></article>`;}).join("")}</div>`:'<div class="empty"><h2>尚未建立项目</h2><p>也可以在新建任务时一起建立项目。</p></div>');
}
function membersView(){
  document.title="成员 · 资产组工作台";
  main.innerHTML=title("成员","安排制作与审定，查看每个人手中的任务。",isLead()?btn("＋ 添加成员","new-member","primary"):"")+
   `<div class="records">${desk.members.map(m=>{
     const count=desk.jobs.filter(j=>j.status!=="delivered"&&[j.owner,j.reviewer].includes(m.id)).length;
     return `<article class="record"><div class="row"><span class="avatar">${esc(m.name.slice(-1))}</span><div><h2 translate="no">${esc(m.name)}</h2><p>${m.role==="lead"?"组长":"组员"}</p></div></div><div class="split"><span class="meta">参与 ${count} 项进行中的任务</span>${btn("查看任务","pick-person","smallbtn",m.id)}</div>
       ${isLead()&&session.shared&&m.role!=="lead"?`<div class="row space">${btn("生成邀请链接","invite","smallbtn",m.id)}${btn("撤回访问","revoke","smallbtn",m.id)}</div>`:""}</article>`;}).join("")}</div>`;
}
function jobView(j){
  job=j;const lead=isLead(), maker=can(j.owner),reviewer=can(j.reviewer);
  document.title=j.title+" · 资产组工作台";
  const act=[];
  if(lead&&["queued","working","changes"].includes(j.status))act.push(btn("编辑要求","edit-job"));
  if(lead&&j.status!=="delivered")act.push(btn(j.status==="queued"?"分派任务":"调整分工","assign-job",j.status==="queued"?"primary":""));
  if(maker&&["working","changes"].includes(j.status)){
    act.push(btn("提交制作文件","submit-job","primary"),btn("选用已有版本","reuse-job"));
  }
  if(reviewer&&j.status==="review")act.push(btn("审定提交","decide-job","primary"));
  if(maker&&j.status==="ready")act.push(btn("登记交付","deliver-job","primary"));
  const facts=[["所属项目",j.project_name],["交付位置",j.place+" · "+j.kind],["发布范围",j.scope==="public"?"公开":"内部"],["制作者",j.owner_name||"待分派"],["审定人",j.reviewer_name||"待分派"],["截止日期",j.due||"未安排"],["优先级",j.priority==="high"?"优先":"普通"]];
  const latestReturn=j.history.find(x=>x.action==="return");
  main.innerHTML=`<a class="back" href="#/desk">← 制作任务</a>`+title(j.title,j.project_name+" / "+j.place,pill(j.status),true)+
  `<div class="jobdetail"><section class="panel pad"><h2>制作要求</h2><p class="brief"${j.brief?' translate="no"':""}>${esc(j.brief||"尚未填写制作说明。")}</p>
    ${j.status==="changes"&&latestReturn?`<div class="returnnote"><strong>退修意见</strong><p translate="no">${esc(latestReturn.detail)}</p></div>`:""}
    ${j.version?`<a class="submitted" href="#/asset/${j.asset}/${j.version}">${jobThumb(j)}<span><strong translate="no">${esc(j.asset_name)}</strong><small>提交版本 ${vnum(j.version_num)} · 查看文件与预览 →</small></span></a>`:""}
    <div class="row space">${act.join("")}${j.use_id?'<a class="btn" href="#/uses">查看使用位置</a>':""}</div>
    <h3 class="section">工作记录</h3><ol class="history workhistory">${j.history.map(e=>`<li><strong>${esc(verbs[e.action]||e.action)}</strong> · <span translate="no">${esc(e.actor_name)}</span> ${e.num?'<span class="ver">'+vnum(e.num)+'</span>':""}
    ${e.detail&&e.action!=="create"?`<p translate="no">${esc(e.detail)}</p>`:""}<time>${esc(when(e.created))}</time></li>`).join("")}</ol>
    </section><aside class="panel pad"><h2>分工与交付</h2><dl class="facts">${facts.map(([k,v])=>`<dt>${esc(k)}</dt><dd${(k==="所属项目"||k==="制作者"&&j.owner_name||k==="审定人"&&j.reviewer_name)?' translate="no"':""}>${k==="交付位置"?'<span translate="no">'+esc(j.place)+'</span> · <span>'+esc(j.kind)+'</span>':esc(v)}</dd>`).join("")}</dl></aside></div>`;
}
async function teamView(page,key,stamp){
  const data=await api("desk");if(stamp!==routeNumber)return;
  desk=data;current=null;
  if(page==="job"&&key){const j=await api("jobs/"+encodeURIComponent(key));if(stamp===routeNumber)jobView(j);}
  else if(page==="members")membersView();else if(page==="projects")projectsView();else board();
}
function planFields(j={}){
  return selectField("制作者","owner",[["","待分派"],...memberOptions()],j.owner||"").replace(" required","")+
    selectField("审定人","reviewer",[["","待分派"],...memberOptions()],j.reviewer||"").replace(" required","")+
    field("截止日期（选填）",`<input name="due" type="date" value="${esc(j.due)}">`)+
    selectField("优先级","priority",[["normal","普通"],["high","优先"]],j.priority||"normal");
}
function toggleSection(id,show){
  const block=document.getElementById(id);if(!block)return;
  block.hidden=!show;block.querySelectorAll("input,select,textarea").forEach(el=>el.disabled=!show);
}
function namedForm(member){
  const path=member?"members":"projects";
  modal(member?"添加成员":"新建项目",textField(member?"姓名":"项目名称","name","",100,true)+(member?"":area("项目说明（选填）","brief")),
    "保存",async fd=>{await api(path,"POST",Object.fromEntries(fd));await done("已保存");});
}
function filterJump(key,val){
  Object.assign(workFilter,{phase:"all",project:"",person:"",q:"",[key]:val});
  if(location.hash==="#/desk"){board();}else location.hash="#/desk";
}
Object.assign(actions,{
  phase:value=>{workFilter.phase=value;drawJobs();},
  "pick-person":id=>filterJump("person",id),"pick-project":id=>filterJump("project",id),
  "new-member":()=>namedForm(true),"new-project":()=>namedForm(false),
  "pick-turn":id=>filterJump("person","turn/"+id),
  "edit-job":()=>{const j=job;modal("编辑制作要求",textField("任务名称","title",j.title,180,true)+textField("交付位置","place",j.place,180,true)+area("制作要求","brief",j.brief)+selectField("用途","kind",["镜头","网页","其他"],j.kind)+selectField("发布范围","scope",[["internal","内部"],["public","公开"]],j.scope),"保存要求",async d=>{
    await api("jobs/"+j.id+"/brief","POST",{...Object.fromEntries(d),rev:j.rev});await done("制作要求已更新");});},
  "team-demo":()=>modal("体验示例项目","<p>在这个空工作区载入一个示例项目、两位组员、四项任务与对应模型。</p>","载入示例",async()=>{await api("demo","POST",{});await done("已载入输送线示例项目");}),
  "new-job":()=>{
    const def=workFilter.project||desk.projects[0]?.id||"_new";
    const pfield=selectField("所属项目","project",[...desk.projects.map(p=>[p.id,p.name,true]),["_new","新建项目…"]],def);
    modal("新建制作任务",textField("任务名称","title","",180,true)+pfield+'<div id="project-name">'+textField("新项目名称","project_name","",100,true)+'</div>'+
      textField("交付位置","place","",180,true)+area("制作要求（选填）","brief")+
      '<div class="formpair">'+selectField("用途","kind",["镜头","网页","其他"],"镜头")+selectField("发布范围","scope",[["internal","内部"],["public","公开"]],"internal")+'</div>'+
      '<div class="formpair">'+planFields()+'</div>',"建立任务",async d=>{
      const obj=Object.fromEntries(d);if(obj.project==="_new")delete obj.project;
      const res=await api("jobs","POST",obj);await done("任务已建立","#/job/"+res.id);
    });toggleSection("project-name",def==="_new");
  },
  "assign-job":()=>{const j=job;modal("分派任务",planFields(j),"保存分工",async d=>{
    await api("jobs/"+j.id+"/assign","POST",{...Object.fromEntries(d),rev:j.rev});await done("分工已保存");});},
  "reuse-job":async()=>{const j=job;const versions=(await api("reusable")).filter(v=>j.scope!=="public"||v.rights==="public");
    if(!versions.length){modal("选用已有版本","<p>尚无符合此任务发布范围的已审定版本。可以回到任务提交制作文件。</p>",null,null);return;}
    modal("选用已有版本",selectField("提交给本任务审定的版本","version",versions.map(v=>[v.id,v.name+" · "+vnum(v.num),true]),versions[0].id),"提交审定",async d=>{
      await api("jobs/"+j.id+"/reuse","POST",{version:d.get("version"),rev:j.rev});await done("已提交审定");});
  },
  "submit-job":async()=>{const j=job,as=await api("assets"),def=j.asset||"_new";
    modal("提交制作文件",selectField("文件归入","asset",[["_new","新建资产"],...as.map(a=>[a.id,a.name])],def)+
      '<div id="asset-name">'+textField("资产名称","name",j.title,140,true)+selectField("类别","category",categories,"模型")+'</div>'+fileFields(),"提交审定",async d=>{
      if(d.get("asset")==="_new")d.delete("asset");d.set("rev",String(j.rev));
      await api("jobs/"+j.id+"/upload","POST",d);await done("已提交制作文件，等待审定");});
    toggleSection("asset-name",def==="_new");form.elements.rights.value=j.scope==="public"?"public":"internal";
  },
  "decide-job":()=>{const j=job;modal("审定提交",`<p class="dim">${esc(j.asset_name)} · ${vnum(j.version_num)} · ${esc(j.place)}</p>`+
    selectField("处理结果","decision",[["approve","通过，待交付"],["return","退回修改"]],"approve")+area("审定意见","note"),"保存审定",async d=>{
    if(d.get("decision")==="return"&&!d.get("note").trim())throw Error("请写明需要修改的地方。");
    await api("jobs/"+j.id+"/review","POST",{...Object.fromEntries(d),rev:j.rev});await done("审定意见已记录");});},
  "deliver-job":()=>{const j=job,l=j.location,replace=l&&l.version!==j.version;
    modal("登记交付",`<p>将 ${esc(j.asset_name)} ${vnum(j.version_num)} 交至 ${esc(j.project_name)} / ${esc(j.place)}。</p>`+
      (replace?`<label><input type="checkbox" required> 确认将该位置的 ${vnum(l.num)} 切换至 ${vnum(j.version_num)}</label>`:"")+area("交付说明（选填）","note"),
      "确认交付",async d=>{await api("jobs/"+j.id+"/deliver","POST",{rev:j.rev,note:d.get("note"),replace_generation:replace?l.generation:null});await done("已登记交付，可在使用位置核对文件");});},
  invite:async id=>{const r=await api("members/"+id+"/invite","POST",{});modal("成员邀请",field("一次性链接",`<input id="invite-link" readonly value="${esc(r.url)}">`,"发给该成员本人，七天有效。重新生成将使此前尚未使用的邀请失效。"),null,null,btn("复制链接","copy-invite","primary"));},
  "copy-invite":async()=>{const el=$("#invite-link");el.select();try{await navigator.clipboard.writeText(el.value);notify("已复制链接");}catch{if(document.execCommand("copy"))notify("已复制链接");else notify("链接已选中，可直接复制");}},
  revoke:id=>modal("撤回成员访问","<p>此成员已登录的设备和待用邀请会失效，其任务与制作记录将保留。</p>","撤回访问",async()=>{await api("members/"+id+"/revoke","POST",{});await done("已撤回访问");}),
  about:()=>modal("资产组工作台","<p>0.1.0 · MIT 许可证</p><p class='help'>管理项目需求、人员分工、制作文件、审定和交付。桌面启动器可打开资料目录、恢复备份或开启团队模式。</p>",null,null,session?.shared?btn("退出当前账号","logout"):""),
  logout:async()=>{await api("session/logout","POST",{});session=null;await done("已退出","#/desk");}
});
document.addEventListener("input",e=>{if(e.target.id==="work-q"){workFilter.q=e.target.value;drawJobs();}});
document.addEventListener("change",e=>{
  if(e.target.id==="work-project"||e.target.id==="work-person"){workFilter[e.target.id==="work-project"?"project":"person"]=e.target.value;drawJobs();}
  if(e.target.name==="project")toggleSection("project-name",e.target.value==="_new");
  if(e.target.name==="asset")toggleSection("asset-name",e.target.value==="_new");
});
async function followTeam() {
  if(!session?.shared||!session.actor||syncInFlight||document.hidden||dialog.open||
     document.activeElement?.matches("input,select,textarea"))return;
  syncInFlight=true;
  try {
    const data=await api("sync");
    if(data.tick!==lastTick&&!dialog.open){lastTick=data.tick;await route();}
  } catch(error) {
    if(error.status===401){session=null;await route();}
  } finally{syncInFlight=false;}
}
setInterval(followTeam,2500);
window.addEventListener("focus",followTeam);
document.addEventListener("visibilitychange",followTeam);
route();
