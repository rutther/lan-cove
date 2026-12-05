import {lampPosition} from './scene-lights.js';

// HTML handles stay legible at every camera distance; their anchors are world positions.
export function lightHandles(T,host,camera,lamps,hitTest,updated) {
  const overlay=document.createElement('div');overlay.className='lamp-handles';host.append(overlay);
  const handles=new Map(), ray=new T.Raycaster(), ndc=new T.Vector2();
  let drag=null;
  function pointerRay(e) {
    const b=host.getBoundingClientRect();
    ndc.set(((e.clientX-b.left)/b.width)*2-1,1-((e.clientY-b.top)/b.height)*2);
    ray.setFromCamera(ndc,camera);
  }
  function attach(key,lamp,aim) {
    const button=document.createElement('button');button.type='button';button.className=aim?'aim-handle':'lamp-handle';
    button.dataset.handle=key;
    const glyph=document.createElement('i'), name=document.createElement('span');
    glyph.setAttribute('aria-hidden','true');button.append(glyph,name);
    button.onpointerdown=e=>{
      if(e.button!==0 || drag)return;
      e.preventDefault();lamps.select(lamp.id);updated();
      const position=aim?new T.Vector3(...lamps.active.target):lampPosition(T,lamps.active);
      const plane=new T.Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new T.Vector3()),position);
      pointerRay(e);
      const picked=ray.ray.intersectPlane(plane,new T.Vector3());
      drag={button,start:[e.clientX,e.clientY],before:lamps.snapshot(),plane,offset:picked?position.clone().sub(picked):new T.Vector3(),aim};
      button.setPointerCapture(e.pointerId);
    };
    button.onpointermove=e=>{
      if(drag?.button!==button||Math.hypot(e.clientX-drag.start[0],e.clientY-drag.start[1])<3)return;
      pointerRay(e);
      if(drag.aim){const hit=hitTest(ray);if(hit)lamps.pointAt(hit,false);}
      else {const p=ray.ray.intersectPlane(drag.plane,new T.Vector3());if(p)lamps.moveSource(p.add(drag.offset));}
    };
    function finish(){if(drag?.button===button){lamps.checkpoint(drag.before);drag=null;updated();}}
    button.onpointerup=finish; button.onlostpointercapture=finish;button.onpointercancel=finish;
    button.onclick=()=>{if(lamps.active?.id!==lamp.id){lamps.select(lamp.id);updated();}};
    overlay.append(button);handles.set(key,button);return button;
  }
  function draw(){
    overlay.hidden=!lamps.markersVisible || host.classList.contains('placing');
    if(overlay.hidden)return;
    const keys=new Set(), w=host.clientWidth,h=host.clientHeight;
    function place(l,aim) {
      const key=(aim?'aim':'lamp')+l.id;keys.add(key);
      const el=handles.get(key)??attach(key,l,aim);
      const text=aim?'照射点':l.name;
      if(el.lastChild.textContent!==text)el.lastChild.textContent=text;
      el.title=aim?'拖动到设备表面以重新瞄准':'拖动移动灯位 · '+l.name;
      el.setAttribute('aria-label',el.title);el.dataset.type=l.type;
      el.classList.toggle('is-current',lamps.active?.id===l.id);el.classList.toggle('muted',!l.enabled);
      const p=(aim?new T.Vector3(...l.target):lampPosition(T,l)).project(camera);
      el.hidden=p.z < -1||p.z>1||Math.abs(p.x)>1.01||Math.abs(p.y)>1.01;
      el.style.left=((p.x+1)*w/2)+'px';el.style.top=((1-p.y)*h/2)+'px';
    }
    for(const l of lamps.entries)place(l,false);
    if(lamps.active && lamps.active.type!=='point')place(lamps.active,true);
    for(const [key,el] of handles)if(!keys.has(key)){el.remove();handles.delete(key);}
  }
  return {draw,dispose(){overlay.remove();}};
}

