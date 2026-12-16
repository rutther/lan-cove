export const fixtureNames = {area:'柔光面灯', spot:'聚光灯', point:'点光源'};
const energies = {area:12, spot:350, point:155};
const deg = angle => angle * Math.PI / 180;
const temperatures = [
  [2700,0xffb777], [4000,0xffd4ad], [5500,0xffefdb],
  [6500,0xffffff], [8000,0xe0eaff], [10000,0xcadaff]
];
function lightColor(T, value) {
  const i = temperatures.findIndex(([k]) => k >= value);
  if (i <= 0) return new T.Color(temperatures[i === 0 ? 0 : temperatures.length - 1][1]);
  const [k,a] = temperatures[i-1], [next,b] = temperatures[i];
  return new T.Color(a).lerp(new T.Color(b),(value-k)/(next-k));
}
export function lampPosition(T, lamp) {
  const yaw = deg(lamp.angle);
  return new T.Vector3(...lamp.target).add(new T.Vector3(Math.sin(yaw)*lamp.distance,lamp.height,Math.cos(yaw)*lamp.distance));
}
function offsets(T, pos, target) {
  const diff = pos.clone().sub(new T.Vector3(...target));
  return {distance:Math.hypot(diff.x,diff.z),height:diff.y,angle:T.MathUtils.radToDeg(Math.atan2(diff.x,diff.z))};
}

export const maxFixtures=32;
// Files may be shared outside the library. Only consume bounded fixture values.
export function readLightFile(text){
  const data=JSON.parse(text);
  const env=data?.lancoveEnvironment, lamps=data?.lancoveLights;
  const bounded=(v,min,max)=>Number.isFinite(v)&&v>=min&&v<=max;
  if(data?.format!=="lancove.lighting/1" || !Array.isArray(lamps) || !lamps.length || lamps.length>maxFixtures ||
     !env || !["original","studio","outside"].includes(env.environment) || !["studio","side","flat"].includes(env.preset) ||
     !bounded(env.strength,0,150) || env.strength%5 || typeof env.mainShadow!=="boolean" ||
     typeof env.background!=="string" || !/^#[0-9a-f]{6}$/i.test(env.background))throw Error();
  const ids=new Set();
  for(const l of lamps){
    if(!l || !Number.isInteger(l.id) || l.id<1 || l.id>2147483647 || ids.has(l.id) ||
      !["area","spot","point"].includes(l.type) || typeof l.name!=="string" || !l.name.trim() || l.name.length>48 ||
      typeof l.enabled!=="boolean" || typeof l.shadow!=="boolean" ||
      !Array.isArray(l.target) || l.target.length!==3 || !l.target.every(n=>bounded(n,-1e9,1e9)) ||
      !bounded(l.height,-1e9,1e9) || !bounded(l.distance,0,1e9) || !bounded(l.angle,-180,180) ||
      !bounded(l.power,0,250) || !bounded(l.kelvin,2700,10000) || !bounded(l.width,.25,10) ||
      !bounded(l.beam,5,120) || !bounded(l.range,1,60))throw Error();
    ids.add(l.id);
  }
  return data;
}
export function previewLights(T, scene, redraw, setLocalShadows, onChange) {
  const rig = new T.Group(), sources = new Map();
  const available = {area:[], spot:[], point:[]};
  let prepared = false;
  let shaderRevision = 0;
  scene.add(rig);
  let entries = [], serial = 0, selected = null, solo = null, original = false;
  let editing = false, guides = true, initializingArea = false;
  const undo = [], redo = [];
  const lineGeometry = new T.BufferGeometry().setFromPoints([new T.Vector3(), new T.Vector3()]);
  const line = new T.Line(lineGeometry, new T.LineDashedMaterial({
    dashSize:.18,gapSize:.09,depthTest:false,transparent:true,opacity:.9
  }));
  line.frustumCulled=false; line.renderOrder=9; scene.add(line);
  const geometry = new T.BufferGeometry();
  const outline = new T.LineSegments(geometry,new T.LineBasicMaterial({depthTest:false,transparent:true,opacity:.85}));
  outline.renderOrder=9; outline.frustumCulled=false; scene.add(outline);
  function themeGuides() {
    const accent=getComputedStyle(document.documentElement).getPropertyValue('--action').trim();
    if(accent){ line.material.color.setStyle(accent);outline.material.color.copy(line.material.color); }
    redraw();
  }
  themeGuides();
  const observer=new MutationObserver(themeGuides);
  observer.observe(document.documentElement,{attributes:true,attributeFilter:['data-accent','data-scheme']});
  const current = () => entries.find(l=>l.id===selected);
  const snapshot = () => JSON.stringify({entries,selected,solo});
  function checkpoint(previous) {
    if(previous === snapshot()) return;
    undo.push(previous); if(undo.length>60) undo.shift();
    redo.length=0;
    onChange?.(entries);
  }
  function buildSource(type) {
    if(type==='area') {
      if(!initializingArea){ if(T.RectAreaLightNode) T.RectAreaLightNode.setLTC(T.RectAreaLightTexturesLib.init());
        else T.RectAreaLightUniformsLib.init(); initializingArea=true; }
      return new T.RectAreaLight();
    }
    if(type==='point') return new T.PointLight();
    const light = new T.SpotLight(); light.penumbra=.48;
    light.shadow.autoUpdate=false;
    light.shadow.mapSize.set(1024,1024);light.shadow.normalBias=.012;light.shadow.bias=-.00008;
    rig.add(light.target); return light;
  }
  function updateGuide() {
    const l=current(), show=Boolean(l && editing && guides && !original);
    line.visible=show && l.type!=='point';
    outline.visible=show && l.type==='area';
    if(line.visible) {
      const p=lampPosition(T, l), t=l.target, v=lineGeometry.attributes.position;
      v.setXYZ(0,p.x,p.y,p.z); v.setXYZ(1,...t); v.needsUpdate=true; line.computeLineDistances();
    }
    if(outline.visible) {
      const light=sources.get(l.id);
      outline.position.copy(light.position); outline.quaternion.copy(light.quaternion);
      outline.scale.set(l.width,l.width*.625,1);
    }
  }
  // Three specializes each material for the number of lights of each type.
  // Keep idle slots in the rig at zero intensity so a switch only changes uniforms.
  function newSlot(type){
    const source=buildSource(type);
    source.userData.fixtureType=type;
    source.intensity=0;
    source.position.set(0,5,5);
    rig.add(source);
    shaderRevision++;
    return source;
  }
  function prepareSlots(){
    if(prepared)return;
    for(const [type,count] of Object.entries({area:4,spot:2,point:2})){
      for(let i=0;i<count;i++)available[type].push(newSlot(type));
    }
    prepared=true;
  }
  geometry.setAttribute('position',new T.Float32BufferAttribute([-.5,-.5,0,.5,-.5,0,.5,-.5,0,.5,.5,0,.5,.5,0,-.5,.5,0,-.5,.5,0,-.5,-.5,0],3));
  function sync(afterPaint=false) {
    let shadowsDirty=false;
    if(entries.length)prepareSlots();
    for(const [id,s] of sources) {
      if(entries.some(l=>l.id===id)) continue;
      s.intensity=0;
      if(s.castShadow){s.castShadow=false;shadowsDirty=true;shaderRevision++;}
      available[s.userData.fixtureType].push(s);
      sources.delete(id);
    }
    for(const l of entries) {
      let s=sources.get(l.id);
      if(!s){ s=available[l.type].pop()??newSlot(l.type); sources.set(l.id,s); }
      const pos=lampPosition(T, l);
      const target=new T.Vector3(...l.target);
      const active=!original && (solo===null ? l.enabled : solo===l.id);
      if(s.isSpotLight){
        const cast=Boolean(l.shadow && active && l.power>0);
        if(s.castShadow!==cast){shadowsDirty=true;shaderRevision++;}
        if(cast && (!s.castShadow || !s.position.equals(pos) || !s.target.position.equals(target) || s.angle!==deg(l.beam/2))){
          s.shadow.needsUpdate=true;shadowsDirty=true;
        }
        s.target.position.copy(target);s.angle=deg(l.beam/2);s.castShadow=cast;
      }
      s.position.copy(pos); s.color.copy(lightColor(T, l.kelvin));
      s.intensity=active ? energies[l.type]*l.power/100 : 0;
      if(s.isRectAreaLight){ s.width=l.width; s.height=l.width*.625; s.lookAt(target); }
      if(s.isPointLight) s.distance=l.range;
    }
    rig.visible=editing || entries.length>0;
    setLocalShadows([...sources.values()].some(s=>s.castShadow),shadowsDirty);
    updateGuide(); redraw(afterPaint);
  }
  function create(type,target,cameraPosition,overrides) {
    const id=++serial;
    const yaw=Math.round(T.MathUtils.radToDeg(Math.atan2(cameraPosition.x-target.x,cameraPosition.z-target.z)));
    const lamp={id,type,name:fixtureNames[type]+' '+id,target:target.toArray(),angle:yaw,height:3.2,distance:3.8,
      enabled:true,power:100,kelvin:5500,width:3,beam:50,range:15,shadow:false,...overrides};
    entries.push(lamp); selected=id; original=false; solo=null; return lamp;
  }
  function restore(json) {
    const state=JSON.parse(json); entries=state.entries; selected=state.selected; solo=state.solo; sync();
  }
  sync();
  return {
    get shaderRevision(){return rig.visible ? shaderRevision : 0;},
    prepare(){prepareSlots();},
    invalidateShadows(){for(const light of sources.values())if(light.castShadow)light.shadow.needsUpdate=true;},
    get entries(){return entries;}, get active(){return current();}, get solo(){return solo;}, get original(){return original;},
    get guides(){return guides;}, get markersVisible(){return editing && guides && !original;},
    get canUndo(){return undo.length>0;}, get canRedo(){return redo.length>0;},
    snapshot, checkpoint,
    load(fixtures){
      if(!fixtures?.length)return;
      if(!Array.isArray(fixtures)||fixtures.length>maxFixtures)throw Error("场景灯具数据无效。");
      entries=structuredClone(fixtures);
      serial=Math.max(...entries.map(l=>l.id));
      selected=entries[0].id;
      sync();
    },
    // Comparison and solo are temporary. The cover must match the saved rig.
    savedLook(){
      const previous={original,solo};
      if(!original && solo===null)return ()=>{};
      original=false;solo=null;sync();
      return ()=>{original=previous.original;solo=previous.solo;sync();};
    },
    session(){return {state:snapshot(),serial,original,guides,undo:[...undo],redo:[...redo]};},
    resume(saved){serial=saved.serial;original=saved.original;guides=saved.guides;undo.push(...saved.undo);redo.push(...saved.redo);restore(saved.state);},
    photoLights(){return [...sources.values()].filter(light=>light.intensity>0).map(light=>light.clone());},
    dispose(){observer.disconnect();rig.traverse(o=>o.shadow?.dispose());},
    importRig(fixtures,environment,settings){
      if(entries.length)throw Error();
      const before={rig:snapshot(),environment:settings.get()};
      settings.set(environment);
      this.load(fixtures);
      original=false;solo=null;sync();
      undo.push(before);if(undo.length>60)undo.shift();redo.length=0;
      onChange?.(entries);
    },
    history(back,settings){
      const from=back?undo:redo,to=back?redo:undo;
      if(!from.length)return;
      const prior=from.pop();
      if(typeof prior==="string"){to.push(snapshot());restore(prior);}
      else{
        to.push({rig:snapshot(),environment:settings.get()});
        settings.set(prior.environment);restore(prior.rig);
      }
      onChange?.(entries);
    },
    add(type,target,camera,overrides={}){const old=snapshot();create(type,target,camera,overrides);sync(true);checkpoint(old);},
    setup(target,camera){
      const old=snapshot();
      const key=create('area',target,camera,{name:'主光',kelvin:4400,width:3.5,power:85});
      key.angle=T.MathUtils.euclideanModulo(key.angle+40+180,360)-180;
      create('spot',target,camera,{name:'轮廓光',kelvin:7800,power:105,beam:46,
        angle:T.MathUtils.euclideanModulo(key.angle+145+180,360)-180,height:3,distance:3});
      selected=key.id;sync(true);checkpoint(old);
    },
    select(id){if(entries.some(l=>l.id===id)){selected=id;if(solo!==null&&solo!==id)solo=null;sync();}},
    edit(values,record=true){
      const lamp=current();if(!lamp)return;
      const old=record?snapshot():null;Object.assign(lamp,values);sync();if(record)checkpoint(old);
    },
    moveSource(pos){this.edit(offsets(T, pos,current().target),false);},
    pointAt(pos,record=true){const p=lampPosition(T, current()), target=pos.toArray();this.edit({...offsets(T, p,target),target},record);},
    toggle(id){const l=entries.find(x=>x.id===id);if(!l)return;const old=snapshot();l.enabled=!l.enabled;if(!l.enabled&&solo===id)solo=null;sync(true);checkpoint(old);},
    isolate(){const l=current();if(!l)return;const old=snapshot();solo=solo===l.id?null:l.id;original=false;sync(true);checkpoint(old);},
    duplicate(){const l=current();if(!l)return;const old=snapshot();const id=++serial;entries.push({...structuredClone(l),id,name:l.name.slice(0,44)+' 副本'});selected=id;solo=null;sync(true);checkpoint(old);},
    remove(){if(!current())return;const old=snapshot(),at=entries.findIndex(l=>l.id===selected);entries.splice(at,1);
      if(solo===selected)solo=null;selected=(entries[at]??entries[at-1])?.id??null;sync();checkpoint(old);},
    compare(value){original=value;sync();},
    editing(value){editing=value;rig.visible=value||entries.length>0;updateGuide();redraw();},
    setGuides(value){guides=value;updateGuide();redraw();},
    clean(on){line.visible=outline.visible=false;if(!on)updateGuide();}
  };
}

