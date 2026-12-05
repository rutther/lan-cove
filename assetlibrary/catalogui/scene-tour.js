import {createTourMap} from "./scene-tour-map.js";
import {createSpaceRoute} from "./scene-tour-space.js";
import {heading,aimPose,arrival,duration,normalizePoints,routePose,segmentPose,timedPose} from "./scene-tour-path.js";
export {routePose as tourPose} from "./scene-tour-path.js";

function validPose(state){
  return state && [state.position,state.target].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite));
}

export function renderLocation(renderer,gpu){
  let description="",fallback=false;
  try{
    if(gpu){
      const adapter=renderer.backend?.adapter,info=adapter?.info||renderer.backend?.device?.adapterInfo;
      description=[info?.vendor,info?.description,info?.architecture].filter(Boolean).join(" ");
      fallback=info?.isFallbackAdapter===true || adapter?.isFallbackAdapter===true;
    }else{
      const gl=renderer.getContext(),debug=gl.getExtension("WEBGL_debug_renderer_info");
      if(debug)description=gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)||"";
    }
  }catch{}
  const software=/swiftshader|llvmpipe|softpipe|software rasterizer|basic render driver|\bwarp\b/i.test(description);
  const hardware=/nvidia|radeon|geforce|intel|amd|apple|mali|adreno|powervr/i.test(description);
  return {place:software?"本机软件渲染":fallback?"本机兼容适配器":hardware?"本机 GPU":"本机浏览器渲染",engine:gpu?"WebGPU":"WebGL 2"};
}
export function showRenderLocation(element,info){
  element.textContent=info.place+" · "+info.engine;
  element.title="画面由打开网页的这台设备生成，模型可以来自另一台资料库服务器。";
}

export function connectTour({button,viewport,getView,storageKey,name,mode,example}){
  const panel=document.createElement("section");
  panel.className="tour-panel";panel.hidden=true;panel.setAttribute("aria-label","航路模式");
  const icon=path=>`<svg class="tour-icon" aria-hidden="true" viewBox="0 0 24 24"><path d="${path}"/></svg>`;
  const choices=(name,options)=>options.map(([value,label])=>
    `<label><input type="radio" name="tour-${name}" value="${value}"><span>${label}</span></label>`).join("");
  const hud=document.createElement("div");
  hud.className="tour-hud";hud.hidden=true;
  hud.innerHTML=`<button class="tour-exit" data-ui="exit" aria-label="退出航路模式" aria-keyshortcuts="Escape">${icon("M19 12H5m6-6-6 6 6 6")}退出航路模式<kbd>Esc</kbd></button>
    <div class="tour-switch" role="group" aria-label="航路视图"><button data-ui="compose">${icon("M3 7h4l2-3h6l2 3h4v13H3z M15.5 13a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0")}相机取景</button><button data-ui="inspect">${icon("M5 17c0-8 14-2 14-10 M7 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M21 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0")}三维航线</button></div>`;
  panel.innerHTML=`<div class="tour-inner">
    <div class="tour-track"><div class="tour-track-title"><strong>航点</strong><span data-ui="count"></span></div>
      <div class="tour-rail" data-ui="rail"><button class="tour-step" data-ui="prev" aria-label="向前查看航点">${icon("m15 5-7 7 7 7")}</button><div class="tour-sequence" data-ui="points" role="group" aria-label="航点与航段"></div><button class="tour-step" data-ui="next" aria-label="向后查看航点">${icon("m9 5 7 7-7 7")}</button></div>
      <button data-ui="add" class="tour-add">${icon("M12 5v14M5 12h14")}记录航点</button></div>
    <div class="tour-context"><div data-ui="edit" class="tour-edit"><strong data-ui="selection"></strong>
      <label data-ui="holdLabel">停留 <span class="tour-number"><input data-ui="hold" type="number" min="0" step="any" aria-label="停留秒数">秒</span></label><label data-ui="travelLabel">行进 <span class="tour-number"><input data-ui="travel" type="number" min="0.001" step="any" aria-label="航段秒数">秒</span></label>
      <button data-ui="aim">${icon("M3 9V4h5m8 0h5v5m0 6v5h-5M8 20H3v-5M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0")}调整朝向</button><button data-ui="update" title="用当前画面替换所选航点的位置与朝向">更新机位</button><button data-ui="insert">${icon("M12 5v14M5 12h14")}插入中间航点</button>
      <button class="tour-remove" data-ui="remove" title="移除选中航点" aria-label="移除航点">${icon("M4 7h16M9 7V4h6v3m-9 0 1 13h10l1-13M10 10v7m4-7v7")}</button></div>
      <span class="tour-hint" data-ui="hint"></span></div>
    <div class="tour-actions"><button data-ui="play" class="tour-play">${icon("M7 4l13 8-13 8z")}<span data-ui="playLabel">播放</span></button><output data-ui="timecode"></output>
      <input data-ui="time" type="range" min="0" max="1000" step="1" value="0" aria-label="航路进度">
      <div class="tour-output" data-ui="output">
        <button class="tour-export" data-ui="settings" aria-haspopup="dialog" aria-expanded="false" aria-controls="tour-export-sheet">${icon("M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5")}导出视频<i aria-hidden="true"></i></button>
        <section class="tour-export-sheet" id="tour-export-sheet" data-ui="sheet" role="dialog" aria-label="导出设置" hidden>
          <div class="tour-sheet-heading"><strong>导出设置</strong><button data-ui="dismiss" aria-label="收起导出设置">${icon("m6 6 12 12m0-12L6 18")}</button></div>
          <fieldset data-ui="size"><legend>分辨率</legend><div class="tour-choices">${choices("size",[[1280,"720p"],[1920,"1080p"],[2560,"2K"],[3840,"4K"]])}</div></fieldset>
          <fieldset data-ui="rate"><legend>帧率</legend><div class="tour-choices">${choices("fps",[[30,"30 fps"],[60,"60 fps"]])}</div></fieldset>
          <div class="tour-export-details" data-ui="details"></div>
          <div class="tour-export-footer"><progress data-ui="progress" max="100" aria-label="视频导出进度" hidden></progress>
            <div data-ui="exportStatus" role="status"></div><div class="tour-export-buttons">
              <button data-ui="export">开始导出</button><a data-ui="download" hidden>下载视频</a></div></div>
        </section></div></div>
    <div data-ui="status" role="status"></div></div>`;
  viewport.append(hud,panel);
  const ui=Object.fromEntries([hud,panel].flatMap(root=>[...root.querySelectorAll("[data-ui]")].map(el=>[el.dataset.ui,el])));
  const key=storageKey?"lancove.tour.1/"+storageKey:null;
  let points=[],chosen=-1,leg=false,width=1280,fps=30,time=0,raf=null,recording=null,opened=false,url="",exitAfterExport=false;
  let original,space,source,composition,overview=false,aiming=null,orbitLimits;
  let fittedPose=null;
  const fmt=n=>Number(n.toFixed(2));
  const map=createTourMap(viewport,getView,routePose,i=>select(i),movePoint);
  function persist(){
    if(key)try{localStorage.setItem(key,JSON.stringify({points,seconds:duration(points),width,fps}));}
    catch{ui.status.textContent="浏览器无法保存草稿，本次仍可导出。";}
  }
  function clearDownload(){
    if(url)URL.revokeObjectURL(url);
    url="";ui.download.hidden=true;ui.download.removeAttribute("href");ui.exportStatus.textContent="";
  }
  function exportSheet(show,returnFocus=false){
    ui.sheet.hidden=!show;ui.settings.setAttribute("aria-expanded",String(show));
    if(show)ui.dismiss.focus({preventScroll:true});
    else if(returnFocus)ui.settings.focus({preventScroll:true});
  }
  ui.settings.onclick=()=>exportSheet(ui.sheet.hidden);
  ui.dismiss.onclick=()=>exportSheet(false,true);
  const dismissOutside=e=>{if(!ui.sheet.hidden&&!ui.output.contains(e.target))exportSheet(false);};
  document.addEventListener("pointerdown",dismissOutside);
  document.addEventListener("focusin",dismissOutside);
  function timecode(t){
    time=Math.max(0,Math.min(duration(points),t));ui.time.value=duration(points)?Math.round(time/duration(points)*1000):0;
    ui.time.style.setProperty("--played",Number(ui.time.value)/10+"%");
    ui.timecode.value=fmt(time)+" / "+fmt(duration(points))+" s";
  }
  function controls(){
    const active=!!recording,playing=raf!==null,busy=active||playing||!!aiming;
    ui.add.disabled=busy||overview;ui.play.disabled=active||!!aiming||points.length<2;
    ui.export.disabled=!active&&(playing||!!aiming||points.length<2);
    ui.export.textContent=active?"取消导出":url?"重新导出":"开始导出";
    ui.progress.hidden=!active;
    ui.details.textContent=`${width} × ${width*9/16}　·　${fmt(duration(points))} 秒`;
    ui.playLabel.textContent=playing?"暂停":"播放";
    ui.play.classList.toggle("playing",playing);
    ui.play.querySelector("path").setAttribute("d",playing?"M7 4h3v16H7z M14 4h3v16h-3z":"M7 4l13 8-13 8z");
    ui.exit.title=active?"取消本次导出并退出航路模式":"退出航路模式 (Esc)";
    ui.add.hidden=overview;
    ui.time.disabled=active||!!aiming||points.length<2;ui.size.disabled=ui.rate.disabled=busy;ui.points.inert=busy;ui.edit.inert=busy;
    ui.compose.disabled=ui.inspect.disabled=busy;ui.inspect.disabled||=!points.length;
    ui.update.hidden=overview||leg;ui.compose.setAttribute("aria-pressed",String(!overview));ui.inspect.setAttribute("aria-pressed",String(overview));
    viewport.classList.toggle("tour-busy",active||playing);
    viewport.classList.toggle("tour-survey",overview&&!aiming);
    space?.show(!active&&!playing&&!aiming);
    ui.hint.textContent=playing?"正在播放":overview?"右键点击航线可插入航点":"摆好画面后记录航点";
  }
  function setOverview(on){
    if(on===overview)return;
    if(on)composition=getView().cameraState();
    else if(composition)getView().restoreCamera(composition);
    overview=on;space.inspect(on);map.suspend(on||!!recording);controls();
    fittedPose=on?space.fit():null;
    if(fittedPose)getView().restoreCamera(fittedPose);
  }
  function select(i,isLeg=false){
    if(recording||aiming||!points[i])return;
    pause();chosen=i;leg=isLeg&&i+1<points.length;
    const state=leg?segmentPose(points,i,.5):points[i];
    if(overview)composition=state;else getView().restoreCamera(state);
    timecode(arrival(points,i)+(leg?points[i].hold+points[i].travel*.5:0));list();
    ui.status.textContent="";
  }
  function movePoint(i,position){
    if(recording||!points[i])return;
    points[i]={...points[i],position};changed();select(i);
  }
  function changed(){
    clearDownload();space.setPoints(points);map.setPoints(points);persist();
  }
  function insert(i,f){
    if(recording||aiming||!points[i+1])return;
    const s=segmentPose(points,i,f),total=points[i].travel;
    points[i]={...points[i],travel:total*f};
    points.splice(i+1,0,{position:s.position,target:s.target,hold:0,travel:total*(1-f)});
    changed();select(i+1);ui.status.textContent="已插入航点 "+(i+2)+"，两段合计 "+fmt(total)+" 秒。";
  }
  function railControls(){
    const first=ui.points.firstElementChild,last=ui.points.lastElementChild;
    const content=last?last.offsetLeft+last.offsetWidth-first.offsetLeft:0;
    ui.rail.classList.toggle("scrollable",content+4>ui.rail.clientWidth);
    ui.prev.disabled=ui.points.scrollLeft<=1;
    ui.next.disabled=ui.points.scrollLeft+ui.points.clientWidth>=ui.points.scrollWidth-1;
  }
  ui.prev.onclick=()=>ui.points.scrollBy({left:-ui.points.clientWidth*.72});
  ui.next.onclick=()=>ui.points.scrollBy({left:ui.points.clientWidth*.72});
  ui.points.addEventListener("scroll",railControls,{passive:true});
  new ResizeObserver(railControls).observe(ui.rail);
  ui.points.onkeydown=e=>{
    if(!["ArrowLeft","ArrowRight","Home","End"].includes(e.key))return;
    const buttons=[...ui.points.children],i=buttons.indexOf(e.target);
    if(i<0)return;
    const step={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:buttons.length-1}[e.key];
    e.preventDefault();buttons[Math.max(0,Math.min(buttons.length-1,step))].click();
  };
  function list(){
    const restoreFocus=ui.points.contains(document.activeElement);
    const left=ui.points.scrollLeft;
    ui.points.replaceChildren();
    ui.count.textContent=points.length;
    ui.timecode.style.setProperty("--tour-clock",(String(Math.floor(duration(points))).length*2+11)+"ch");
    function chip(label,title,i,isLeg){
      const b=document.createElement("button");b.textContent=label;b.title=title;b.setAttribute("aria-label",title);
      b.className=isLeg?"tour-leg-chip":"tour-stop-chip";b.setAttribute("aria-pressed",String(chosen===i&&leg===isLeg));
      b.onclick=()=>select(i,isLeg);ui.points.append(b);
    }
    points.forEach((p,i)=>{
      chip(String(i+1),"航点 "+(i+1),i,false);
      if(i+1<points.length)chip(fmt(p.travel)+" s","航段 "+(i+1)+" 至 "+(i+2),i,true);
    });
    railControls();ui.points.scrollLeft=left;
    const selectedChip=ui.points.querySelector('[aria-pressed=true]');
    if(selectedChip){
      const box=selectedChip.getBoundingClientRect(),rail=ui.points.getBoundingClientRect();
      if(box.left<rail.left)ui.points.scrollLeft+=box.left-rail.left-2;
      if(box.right>rail.right)ui.points.scrollLeft+=box.right-rail.right+2;
      if(restoreFocus)selectedChip.focus({preventScroll:true});
    }
    railControls();
    map.setSelected(leg?-1:chosen);space?.setSelected(leg?-1:chosen);space?.setLeg(leg?chosen:-1);
    ui.edit.hidden=chosen<0;
    if(chosen>=0){
      ui.selection.textContent=leg?"航段 "+(chosen+1)+" → "+(chosen+2):"航点 "+(chosen+1);
      for(const el of [ui.holdLabel,ui.aim,ui.update,ui.remove])el.hidden=leg;
      ui.travelLabel.hidden=ui.insert.hidden=!leg;
      ui.hold.value=fmt(points[chosen].hold);ui.travel.value=Number(points[chosen].travel.toFixed(5));
    }
    controls();
  }
  function frame(t){timecode(t);if(points.length)getView().restoreCamera(timedPose(points,time));}
  function pause(){if(raf!==null)cancelAnimationFrame(raf);raf=null;controls();}
  function play(){
    if(recording||points.length<2)return;
    if(raf!==null){pause();return;}
    setOverview(false);
    const total=duration(points);if(time>=total)time=0;
    chosen=-1;leg=false;list();const start=performance.now()-time*1000;
    function tick(now){
      const t=Math.min(total,(now-start)/1000);frame(t);
      if(t<total)raf=requestAnimationFrame(tick);else{pause();chosen=points.length-1;list();}
    }
    raf=requestAnimationFrame(tick);controls();
  }
  function layout(){
    if(!opened)return;
    const h=Math.max(1,viewport.clientHeight-panel.offsetHeight),w=Math.min(viewport.clientWidth,h*16/9);
    viewport.style.setProperty("--tour-w",w+"px");viewport.style.setProperty("--tour-y",(h-w*9/16)/2+"px");
    viewport.style.setProperty("--tour-view-height",h+"px");
    if(overview&&fittedPose&&!aiming&&!recording){
      const current=getView().cameraState();
      if(["position","target"].every(k=>current[k].every((v,i)=>Math.abs(v-fittedPose[k][i])<1e-5))){
        fittedPose=space.fit();if(fittedPose)getView().restoreCamera(fittedPose);
      }
    }
  }
  const observer=new ResizeObserver(layout);observer.observe(viewport);observer.observe(panel);
  function open(){
    if(opened||button.disabled)return;
    opened=true;original=getView().cameraState();let saved;
    if(key)try{saved=JSON.parse(localStorage.getItem(key));}catch{}
    if(saved&&Array.isArray(saved.points)&&saved.points.every(validPose)){
      points=normalizePoints(saved.points,saved.seconds>0&&Number.isFinite(saved.seconds)?saved.seconds:6);
      width=[1280,1920,2560,3840].includes(saved.width)?saved.width:1280;
      fps=saved.fps===60?60:30;
    }else if(!points.length){points=normalizePoints(example?.(original)||[]);}
    document.body.classList.add("route-mode");panel.hidden=hud.hidden=false;button.setAttribute("aria-expanded","true");
    mode(true);layout();source=getView().tourMapSource();
    orbitLimits=[source.orbit.maxPolarAngle,source.orbit.maxDistance];source.orbit.maxPolarAngle=Math.PI;source.orbit.maxDistance=Infinity;
    space=createSpaceRoute({source,select:i=>select(i),segment:i=>select(i,true),insert});
    space.setPoints(points);map.open(points);chosen=points.length?0:-1;leg=false;overview=false;
    if(points.length)getView().restoreCamera(points[0]);
    ui.size.querySelector(`[value="${width}"]`).checked=true;
    ui.rate.querySelector(`[value="${fps}"]`).checked=true;
    timecode(0);list();ui.status.textContent=points.length?"":"摆好起点画面，点「记录航点」。";
    if(points.length&&new URLSearchParams(location.search).get("view")==="route")setOverview(true);
    ui.exit.focus({preventScroll:true});
  }
  function close(){
    if(recording){exitAfterExport=true;recording.abort();return;}
    if(aiming)finishAim(false);
    exportSheet(false);pause();map.close();space.close();space=null;overview=false;panel.hidden=hud.hidden=true;opened=false;
    viewport.classList.remove("tour-survey");fittedPose=null;
    [source.orbit.maxPolarAngle,source.orbit.maxDistance]=orbitLimits;
    document.body.classList.remove("route-mode");button.setAttribute("aria-expanded","false");
    getView().restoreCamera(original);mode(false);button.focus({preventScroll:true});
    const link=new URL(location.href);
    if(link.searchParams.get("panel")==="motion"){
      link.searchParams.delete("panel");if(link.searchParams.get("view")==="route")link.searchParams.delete("view");
      history.replaceState(history.state,"",link);
    }
  }
  // Dragging the image pans/tilts the lens while its optical centre stays fixed.
  const aimBar=document.createElement("div");aimBar.className="tour-aim-bar";aimBar.hidden=true;
  aimBar.innerHTML='<span>拖动画面调整镜头朝向</span><button type="button">取消</button><button type="button">保存朝向</button>';viewport.append(aimBar);
  function startAim(){
    const p=points[chosen],canvas=source.renderer.domElement;
    if(!p||leg)return;
    const oldView=getView().cameraState();getView().restoreCamera(p);
    aiming={oldView,enabled:source.orbit.enabled};source.orbit.enabled=false;
    let drag=null;
    const down=e=>{if(e.button!==0)return;e.stopImmediatePropagation();drag={x:e.clientX,y:e.clientY,...heading(getView().cameraState())};canvas.setPointerCapture(e.pointerId);};
    const move=e=>{
      if(!drag)return;e.stopImmediatePropagation();const scale=Math.PI/Math.max(180,canvas.clientHeight);
      const yaw=drag.yaw+(e.clientX-drag.x)*scale,pitch=Math.min(Math.PI/2-1e-5,Math.max(-Math.PI/2+1e-5,drag.pitch+(e.clientY-drag.y)*scale));
      getView().restoreCamera(aimPose(p.position,yaw,pitch,drag.distance));
    };
    const up=e=>{if(!drag)return;drag=null;e.stopImmediatePropagation();if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);};
    const listeners={pointerdown:down,pointermove:move,pointerup:up,pointercancel:up,lostpointercapture:up};
    for(const [type,fn] of Object.entries(listeners))canvas.addEventListener(type,fn,true);
    aiming.cleanup=()=>{for(const [type,fn] of Object.entries(listeners))canvas.removeEventListener(type,fn,true);};
    aimBar.hidden=false;viewport.classList.add("tour-aiming");map.suspend(true);controls();
  }
  function finishAim(save){
    if(!aiming)return;
    const {oldView,enabled,cleanup}=aiming;
    if(save){const p=getView().cameraState();points[chosen]={...points[chosen],target:p.target};changed();}
    cleanup();source.orbit.enabled=enabled;aiming=null;
    if(overview&&save)composition=points[chosen];
    if(overview||!save)getView().restoreCamera(oldView);
    aimBar.hidden=true;viewport.classList.remove("tour-aiming");map.suspend(overview);controls();
    ui.status.textContent=save?"已保存航点 "+(chosen+1)+" 的镜头朝向。":"";
  }
  const [cancelAim,saveAim]=aimBar.querySelectorAll("button");cancelAim.onclick=()=>finishAim(false);saveAim.onclick=()=>finishAim(true);
  ui.compose.onclick=()=>setOverview(false);ui.inspect.onclick=()=>setOverview(true);
  ui.aim.onclick=startAim;ui.insert.onclick=()=>insert(chosen,.5);
  ui.add.onclick=()=>{
    const p=getView().cameraState(),last=points.at(-1);
    if(last&&["position","target"].every(k=>p[k].every((v,j)=>Math.abs(v-last[k][j])<1e-6))){
      ui.status.textContent="当前画面已记录。调整取景后可记录下一个航点。";return;
    }
    points.push({...p,hold:0,travel:3});changed();select(points.length-1);
  };
  ui.update.onclick=()=>{points[chosen]={...points[chosen],...getView().cameraState()};changed();select(chosen);ui.status.textContent="已更新航点 "+(chosen+1)+"。";};
  ui.remove.onclick=()=>{
    if(chosen<0)return;
    if(chosen>0&&chosen+1<points.length)points[chosen-1].travel+=points[chosen].travel;
    points.splice(chosen,1);changed();chosen=Math.min(chosen,points.length-1);
    if(chosen>=0)select(chosen);else{setOverview(false);timecode(0);list();}
  };
  function editTime(field,input){
    if(chosen<0||!input.value||!input.checkValidity()){list();return;}
    points[chosen][field]=input.valueAsNumber;changed();select(chosen,leg);
  }
  ui.hold.onchange=()=>editTime("hold",ui.hold);ui.travel.onchange=()=>editTime("travel",ui.travel);
  ui.size.onchange=ui.rate.onchange=()=>{
    width=Number(ui.size.querySelector(":checked").value);
    fps=Number(ui.rate.querySelector(":checked").value);
    clearDownload();persist();controls();
  };
  ui.time.oninput=()=>{pause();setOverview(false);chosen=-1;frame(Number(ui.time.value)/1000*duration(points));list();};
  ui.play.onclick=play;ui.exit.onclick=close;button.onclick=open;
  ui.export.onclick=async()=>{
    if(recording){recording.abort();return;}if(points.length<2)return;
    const controller=new AbortController(),before=getView().cameraState(),total=duration(points);
    recording=controller;map.suspend(true);clearDownload();ui.progress.value=0;controls();ui.exportStatus.textContent="准备生成视频…";
    try{
      const {encodeTour}=await import("./scene-video.js");
      const {blob,extension,averageMbps}=await encodeTour({view:getView(),poseAt:t=>timedPose(points,t*total),seconds:total,width,fps,signal:controller.signal,
        progress:(n,count)=>{
          const percent=Math.round(n/count*100);
          if(ui.progress.value!==percent){ui.progress.value=percent;ui.exportStatus.textContent=percent===100?"正在封装视频…":`正在导出 ${percent}%`;}
        }});
      url=URL.createObjectURL(blob);ui.download.href=url;ui.download.download=`${name}-${width}x${width*9/16}-${fps}fps.${extension}`;
      ui.download.textContent="下载 "+extension.toUpperCase();ui.download.hidden=false;ui.download.click();
      ui.exportStatus.textContent=`视频已生成 · ${fps} fps · 平均 ${averageMbps.toFixed(1)} Mbps`;
    }catch(error){ui.exportStatus.textContent=controller.signal.aborted?"已取消导出。":"导出失败："+error.message;}
    finally{
      recording=null;getView().restoreCamera(before);map.suspend(overview);controls();
      if(exitAfterExport){exitAfterExport=false;close();}
    }
  };
  document.addEventListener("keydown",e=>{
    if(e.key!=="Escape"||!opened||e.defaultPrevented||e.repeat)return;
    if(document.querySelector("dialog[open], .appearance[open]"))return;
    if(!ui.sheet.hidden){e.preventDefault();exportSheet(false,true);return;}
    if(aiming){finishAim(false);ui.aim.focus();return;}
    close();
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden&&raf!==null)pause();});
  window.addEventListener("pagehide",()=>recording?.abort());
  button.disabled=false;return {open};
}
