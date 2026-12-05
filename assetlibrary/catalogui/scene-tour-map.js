// A single overhead render supplies the map. Panning the main camera or playing
// a route subsequently moves a 2D indicator, without drawing the scene twice.
function overhead(source){
  const {renderer,scene,camera,viewCamera,bounds}=source;
  if(bounds.isEmpty())return null;
  const x=(bounds.min.x+bounds.max.x)/2,z=(bounds.min.z+bounds.max.z)/2;
  const span=Math.max(bounds.max.x-bounds.min.x,bounds.max.z-bounds.min.z,.1);
  const w=Math.max(bounds.max.x-bounds.min.x,span*.08)*1.035;
  const h=Math.max(bounds.max.z-bounds.min.z,span*.08)*1.035;
  const top=bounds.max.y+span,depth=top-bounds.min.y+span;
  Object.assign(camera,{left:-w/2,right:w/2,top:h/2,bottom:-h/2,near:.001,far:depth,zoom:1});
  camera.position.set(x,top,z);camera.up.set(0,0,-1);camera.lookAt(x,bounds.min.y,z);camera.updateProjectionMatrix();
  const image=document.createElement("canvas");
  image.width=Math.max(1,Math.round(600*w/Math.max(w,h)));
  image.height=Math.max(1,Math.round(600*h/Math.max(w,h)));
  try{
    renderer.render(scene,camera);
    image.getContext("2d").drawImage(renderer.domElement,0,0,image.width,image.height);
  }finally{renderer.render(scene,viewCamera);}
  return {image,left:x-w/2,top:z-h/2,width:w,height:h};
}

export function createTourMap(viewport,getView,poseAt,selectPoint,movePoint){
  const root=document.createElement("section");
  root.className="tour-map folded";root.hidden=true;root.setAttribute("aria-label","航线俯视图");
  root.innerHTML=`<div class="tour-map-head"><button type="button" class="tour-map-toggle" aria-expanded="false" title="展开航线图">航线俯视图<i></i></button><button type="button" class="tour-map-undo" hidden>撤销移动</button><span class="tour-map-count"></span><button type="button" class="tour-map-expand" aria-label="放大航线图" aria-pressed="false">放大</button></div>
    <div class="tour-map-body"><canvas aria-hidden="true"></canvas><div class="tour-map-stops" role="group" aria-label="地图上的航点"></div><div class="tour-map-camera" aria-hidden="true"><i></i></div></div>
    <div class="tour-map-foot"><span><i></i> 镜头朝向</span><span class="tour-map-tip">拖动航点可移动</span><output title="相机在场景内的 Y 坐标"></output></div>`;
  viewport.append(root);
  const toggle=root.querySelector("button"),body=root.querySelector(".tour-map-body");
  const canvas=root.querySelector("canvas"),ctx=canvas.getContext("2d");
  const stops=root.querySelector(".tour-map-stops"),marker=root.querySelector(".tour-map-camera");
  const count=root.querySelector(".tour-map-count"),heightLabel=root.querySelector("output");
  let source=null,base=null,points=[],samples=[],nodes=[],selected=-1,pending=0;
  const undo=root.querySelector(".tour-map-undo");
  let drag=null,lastMove=null;
  let expanded=false,suspended=false,dirty=true,extent=null,projection=null;
  function bounds(){
    let left=Infinity,right=-Infinity,top=Infinity,bottom=-Infinity;
    function include(x,z){left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,z);bottom=Math.max(bottom,z);}
    if(base){include(base.left,base.top);include(base.left+base.width,base.top+base.height);}
    for(const p of samples)include(p[0],p[2]);
    const current=getView().cameraState();include(current.position[0],current.position[2]);
    if(right-left<.001 && bottom-top<.001){include(left-1,top-1);include(right+1,bottom+1);}
    return {left,right,top,bottom};
  }
  function positions(w,h){
    const padding=20;
    const scale=Math.min((w-2*padding)/Math.max(.001,extent.right-extent.left),(h-2*padding)/Math.max(.001,extent.bottom-extent.top));
    const cx=(extent.left+extent.right)/2,cz=(extent.top+extent.bottom)/2;
    return {x:v=>(v-cx)*scale+w/2,y:v=>(v-cz)*scale+h/2,scale};
  }
  function layoutPins(w,h){
    const taken=[];
    nodes.forEach((node,i)=>{
      const p=points[i].position,x=projection.x(p[0]),y=projection.y(p[2]);
      let px=x,py=y,found=false;
      // Separate stacked floors or two shots filmed from the same spot.
      for(let ring=0;ring<6 && !found;ring++){
        const steps=Math.max(1,ring*8);
        for(let a=0;a<steps;a++){
          const angle=a*2*Math.PI/steps;
          const testX=x+Math.cos(angle)*ring*23,testY=y+Math.sin(angle)*ring*23;
          if(testX<11||testX>w-11||testY<11||testY>h-11)continue;
          if(taken.every(([ax,ay])=>Math.hypot(ax-testX,ay-testY)>=22)){
            px=testX;py=testY;found=true;break;
          }
        }
      }
      taken.push([px,py]);
      node.style.left=px+"px";node.style.top=py+"px";
      if(Math.hypot(px-x,py-y)>2){
        ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(px,py);ctx.strokeStyle="#42566b";ctx.lineWidth=1;ctx.stroke();
      }
    });
  }
  function background(w,h){
    const dpr=Math.min(2,window.devicePixelRatio||1);
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
    ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
    const {x,y,scale}=projection;
    if(base){
      ctx.save();ctx.globalAlpha=.96;ctx.filter="contrast(1.55) brightness(.92) saturate(.75)";
      ctx.drawImage(base.image,x(base.left),y(base.top),base.width*scale,base.height*scale);
      ctx.restore();
    }
    if(samples.length>1){
      ctx.beginPath();
      samples.forEach((p,i)=>{if(i)ctx.lineTo(x(p[0]),y(p[2]));else ctx.moveTo(x(p[0]),y(p[2]));});
      ctx.lineJoin=ctx.lineCap="round";ctx.strokeStyle="#fff";ctx.lineWidth=5;ctx.stroke();
      ctx.strokeStyle="#2454bd";ctx.lineWidth=2.7;ctx.stroke();
    }
    layoutPins(w,h);
  }
  function draw(){
    pending=0;
    if(!source||suspended||!expanded)return;
    const w=body.clientWidth,h=body.clientHeight;
    if(w<45||h<45)return;
    if(base===null){try{base=overhead(source)||false;}catch{base=false;}}
    const pose=getView().cameraState(),[x,y,z]=pose.position;
    if(!extent)extent=bounds();
    if(!drag && !dirty && projection && (projection.x(x)<7||projection.x(x)>w-7||projection.y(z)<7||projection.y(z)>h-7)){
      extent={left:Math.min(x,extent.left),right:Math.max(x,extent.right),top:Math.min(z,extent.top),bottom:Math.max(z,extent.bottom)};
      dirty=true;
    }
    if(dirty){projection=positions(w,h);background(w,h);dirty=false;}
    marker.style.left=projection.x(x)+"px";marker.style.top=projection.y(z)+"px";
    const dx=pose.target[0]-x,dz=pose.target[2]-z;
    marker.classList.toggle("on-stop",points.some(p=>Math.hypot((p.position[0]-x)*projection.scale,(p.position[2]-z)*projection.scale)<8));
    marker.classList.toggle("vertical",Math.hypot(dx,dz)<1e-7);
    marker.style.setProperty("--bearing",Math.atan2(dx,-dz)+"rad");
    heightLabel.value="高度 "+Number(y.toFixed(1))+" m";
  }
  function schedule(){
    if(source&&!pending&&!suspended&&expanded)pending=requestAnimationFrame(draw);
  }
  new ResizeObserver(()=>{dirty=true;schedule();}).observe(body);
  const enlarge=root.querySelector(".tour-map-expand");
  enlarge.onclick=()=>{
    const large=root.classList.toggle("large");
    enlarge.textContent=large?"还原":"放大";enlarge.setAttribute("aria-pressed",String(large));
    enlarge.setAttribute("aria-label",large?"还原航线图大小":"放大航线图");
    dirty=true;schedule();
  };
  toggle.onclick=()=>{
    if(drag)cancelDrag();
    expanded=!expanded;root.classList.toggle("folded",!expanded);
    toggle.setAttribute("aria-expanded",String(expanded));toggle.title=expanded?"收起航线图":"展开航线图";
    dirty=true;schedule();
  };
  function setSelected(index){
    selected=index;
    nodes.forEach((node,i)=>node.setAttribute("aria-pressed",String(selected===i)));
  }
  function sampleRoute(route){
    const steps=(route.length-1)*24,result=[];
    for(let n=0;route.length && n<=steps;n++)result.push(poseAt(route,steps?n/steps:0).position);
    return result;
  }
  function cancelDrag(){
    if(!drag)return;
    const {original,node,id}=drag;drag=null;points=original;samples=sampleRoute(points);dirty=true;
    if(node.hasPointerCapture(id))node.releasePointerCapture(id);
    schedule();
  }
  function bindPin(node,index){
    let ignoreClick=false;
    node.onclick=()=>{if(!ignoreClick)selectPoint(index);ignoreClick=false;};
    node.onpointerdown=e=>{
      if(e.button!==0||drag||!projection)return;
      selectPoint(index);
      drag={original:points,node,id:e.pointerId,x:e.clientX,y:e.clientY,scale:projection.scale,moved:false};
      node.setPointerCapture(e.pointerId);
    };
    node.onpointermove=e=>{
      if(!drag||drag.node!==node||e.pointerId!==drag.id)return;
      const dx=e.clientX-drag.x,dz=e.clientY-drag.y;
      if(!drag.moved && Math.hypot(dx,dz)<4)return;
      drag.moved=true;
      const old=drag.original[index], [x,y,z]=old.position;
      const position=[x+dx/drag.scale,y,z+dz/drag.scale];
      points=drag.original.slice();points[index]={...old,position};samples=sampleRoute(points);
      dirty=true;schedule();
    };
    node.onpointerup=e=>{
      if(!drag||drag.node!==node||e.pointerId!==drag.id)return;
      const {original,moved}=drag,position=points[index].position;
      cancelDrag();ignoreClick=true;
      if(moved){
        const previous=original[index].position.slice();
        movePoint(index,position);
        lastMove={index,position:previous};undo.hidden=false;
      }
    };
    node.onlostpointercapture=node.onpointercancel=()=>{if(drag?.node===node)cancelDrag();};
    node.onkeydown=e=>{if(e.key==="Escape"&&drag){e.stopPropagation();cancelDrag();}};
  }
  undo.onclick=()=>{if(lastMove)movePoint(lastMove.index,lastMove.position);};
  function setPoints(next){
    lastMove=null;undo.hidden=true;drag=null;points=next;samples=sampleRoute(points);
    stops.replaceChildren();
    nodes=points.map((p,i)=>{
      const node=document.createElement("button");
      const name="航点 "+(i+1);
      node.type="button";node.textContent=String(i+1);node.setAttribute("aria-label",name);
      node.title=name+" · 高度 "+Number(p.position[1].toFixed(1))+" m";
      bindPin(node,i);stops.append(node);return node;
    });
    count.textContent=points.length+" 个航点";setSelected(selected);extent=null;dirty=true;
    cancelAnimationFrame(pending);draw();
  }
  return {
    setSelected,setPoints,
    open(next){
      suspended=false;root.hidden=false;source=getView().tourMapSource();base=null;
      source.orbit.addEventListener("change",schedule);setPoints(next);
    },
    close(){
      cancelDrag();source?.orbit.removeEventListener("change",schedule);
      cancelAnimationFrame(pending);pending=0;source=null;base=null;root.hidden=true;
    },
    suspend(on){suspended=on;root.hidden=on||!source;if(!on)schedule();}
  };
}
