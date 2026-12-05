import {heading,segmentPose} from './scene-tour-path.js';

const ns='http://www.w3.org/2000/svg';
function svg(tag,attrs,parent){
  const el=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  parent.append(el);return el;
}

export function createSpaceRoute({source,select,segment,insert}){
  const camera=source.viewCamera, host=source.renderer.domElement.parentElement;
  const root=svg('svg',{class:'tour-space','aria-label':'空间航线'},host);
  const paths=svg('g',{},root),markers=svg('g',{},root);
  let points=[],lines=[],pins=[],selected=-1,overview=false,visible=true,frame=0;
  const scratch=camera.position.clone();
  function project(world,w,h){
    scratch.fromArray(world).applyMatrix4(camera.matrixWorldInverse);
    const depth=-scratch.z;
    // The model renderer may clip unused space in front of the factory.
    // A waypoint in that space is still useful as an editing guide.
    if(depth<=.001)return null;
    scratch.applyMatrix4(camera.projectionMatrix);
    return {x:(scratch.x+1)*w/2,y:(1-scratch.y)*h/2,depth};
  }
  function draw(){
    frame=0;if(!visible)return;
    const w=host.clientWidth,h=host.clientHeight;
    camera.updateMatrixWorld();
    for(const line of lines){
      line.screen=line.world.map(p=>project(p,w,h));
      let d='',previous=null;
      for(const p of line.screen){
        if(p)d+=(previous?'L':'M')+p.x.toFixed(2)+' '+p.y.toFixed(2)+' ';
        previous=p;
      }
      for(const path of [line.under,line.stroke,line.hit])path.setAttribute('d',d);
      const a=line.screen[17],b=line.screen[18];
      line.arrow.setAttribute('display',a&&b?'inline':'none');
      if(a&&b)line.arrow.setAttribute('transform','translate('+b.x+' '+b.y+') rotate('+Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI+')');
    }
    for(let i=0;i<pins.length;i++){
      const pin=pins[i],pose=points[i],p=project(pose.position,w,h);
      pin.g.setAttribute('display',p?'inline':'none');if(!p)continue;
      pin.badge.setAttribute('transform','translate('+p.x+' '+p.y+')');
      const target=i===selected?project(pose.target,w,h):null;
      pin.sight.setAttribute('d',target?'M'+p.x+' '+p.y+' L'+target.x+' '+target.y:'');
      pin.focus.setAttribute('display',target?'inline':'none');
      if(target){pin.focus.setAttribute('cx',target.x);pin.focus.setAttribute('cy',target.y);}
      // Wireframe is built in world space. Its open face indicates the lens direction.
      const {yaw,pitch}=heading(pose),sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
      const forward=[sy*cp,sp,cy*cp],right=[-cy,0,sy],up=[-sy*sp,cp,-cy*sp];
      const scale=2*p.depth*Math.tan(camera.fov*Math.PI/360)/Math.max(1,h);
      const corner=(x,y,z)=>project(pose.position.map((v,k)=>v+scale*(x*right[k]+y*up[k]+z*forward[k])),w,h);
      const corners=[corner(-12,-7,33),corner(12,-7,33),corner(12,7,33),corner(-12,7,33)];
      if(corners.every(Boolean)){
        const xy=v=>v.x+' '+v.y;
        pin.wire.setAttribute('d','M'+corners.map(xy).join(' L')+' Z '+corners.map(c=>'M'+xy(p)+' L'+xy(c)).join(' '));
      }else pin.wire.setAttribute('d','');
    }
  }
  function schedule(){if(visible&&!frame)frame=requestAnimationFrame(draw);}
  const resize=new ResizeObserver(schedule);resize.observe(host);source.orbit.addEventListener('change',schedule);
  function setPoints(next){
    points=next;paths.replaceChildren();markers.replaceChildren();lines=[];pins=[];
    points.forEach((p,i)=>{
      if(i+1<points.length){
        const world=Array.from({length:33},(_,j)=>segmentPose(points,i,j/32).position);
        const g=svg('g',{'data-leg':i},paths);
        const line={world,screen:[],under:svg('path',{class:'tour-line-edge'},g),stroke:svg('path',{class:'tour-line'},g),
          arrow:svg('path',{class:'tour-arrow',d:'M -5 -4 L 1 0 L -5 4'},g),hit:svg('path',{class:'tour-hit'},g)};
        lines.push(line);
        line.hit.addEventListener('click',e=>{if(overview){e.stopPropagation();segment(i);}});
        line.hit.addEventListener('contextmenu',e=>{
          if(!overview)return;
          e.preventDefault();e.stopPropagation();
          const box=root.getBoundingClientRect(),mx=e.clientX-box.left,my=e.clientY-box.top;
          let f=.5,best=Infinity;
          for(let j=1;j<line.screen.length;j++){
            const a=line.screen[j-1],b=line.screen[j];if(!a||!b)continue;
            const dx=b.x-a.x,dy=b.y-a.y,length=dx*dx+dy*dy;
            const k=Math.max(0,Math.min(1,length?((mx-a.x)*dx+(my-a.y)*dy)/length:0));
            const error=(mx-a.x-k*dx)**2+(my-a.y-k*dy)**2;
            if(error<best){best=error;const ratio=k*a.depth/((1-k)*b.depth+k*a.depth);f=(j-1+ratio)/32;}
          }
          insert(i,Math.max(.02,Math.min(.98,f)));
        });
      }
      const g=svg('g',{'data-stop':i},markers),sight=svg('path',{class:'tour-sight'},g);
      const focus=svg('circle',{class:'tour-focus',r:3.5},g),wire=svg('path',{class:'tour-frustum'},g);
      const badge=svg('g',{class:'tour-node'},g);
      svg('circle',{r:10.5},badge);
      const text=svg('text',{y:3.7,'text-anchor':'middle'},badge);text.textContent=i+1;
      const title=svg('title',{},badge);title.textContent='航点 '+(i+1);
      badge.addEventListener('click',()=>select(i));pins.push({g,wire,badge,sight,focus});
    });
    setSelected(selected);schedule();
  }
  function setSelected(i){selected=i;pins.forEach((p,j)=>p.g.classList.toggle('selected',i===j));schedule();}
  return {
    setPoints,setSelected,
    setLeg(index){lines.forEach((line,i)=>line.stroke.parentNode.classList.toggle('chosen-leg',i===index));},
    show(on){visible=on;root.style.display=on?'':'none';if(on)schedule();},
    inspect(on){overview=on;root.classList.toggle('inspect',on);schedule();},
    fit(){
      const aspect=host.clientWidth/Math.max(1,host.clientHeight);
      const box=source.bounds.clone(),v=camera.position.clone(),locations=[];
      if(!box.isEmpty()){
        for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z])locations.push([x,y,z]);
      }
      for(const p of points){locations.push(p.position,p.target);box.expandByPoint(v.fromArray(p.position));box.expandByPoint(v.fromArray(p.target));}
      if(box.isEmpty())return null;
      const target=box.getCenter(v.clone());
      const first=points[0]?.position,last=points.at(-1)?.position;
      const dx=last&&last[0]-first[0],dz=last&&last[2]-first[2];
      const dir=v.set(.85,.65,1);
      if(Math.hypot(dx,dz)>.01){dir.set(-dz,0,dx).normalize();dir.y=.6;}
      dir.normalize();
      const right=v.clone().crossVectors(camera.up,dir).normalize(),up=v.clone().crossVectors(dir,right);
      const tan=Math.tan(camera.fov*Math.PI/360);
      let distance=1;
      for(const point of locations){
        const delta=v.clone().fromArray(point).sub(target);
        const fit=Math.max(Math.abs(delta.dot(up)),Math.abs(delta.dot(right))/aspect)/tan;
        distance=Math.max(distance,delta.dot(dir)+fit*1.14);
      }
      return {position:target.clone().addScaledVector(dir,distance).toArray(),target:target.toArray()};
    },
    close(){cancelAnimationFrame(frame);resize.disconnect();source.orbit.removeEventListener('change',schedule);root.remove();}
  };
}
