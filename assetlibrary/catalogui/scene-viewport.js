import {sceneDraw} from "./scene-draw.js";

export function createSceneView(host, onSelect, onTransform, fileUrl = item => "/api/v1/versions/"+encodeURIComponent(item.version)+"/files/"+item.ordinal+"?inline=1", pipeline) {
  const T=pipeline.T;
  const scene = new T.Scene();
  const dark = document.documentElement.dataset.scheme === "dark";
  scene.background = new T.Color(dark ? 0x788089 : 0xdce1e5);
  const camera = new T.PerspectiveCamera(40, 1, 0.002, 10000);
  camera.position.set(5, 4, 6);
  const renderer = pipeline.renderer || new T.WebGLRenderer({antialias:true,alpha:false,logarithmicDepthBuffer:true,powerPreference:"high-performance"});
  const gpu=pipeline.kind==="gpu";
  renderer.shadowMap.type=gpu?T.PCFShadowMap:T.PCFSoftShadowMap;
  const studio = new T.RoomEnvironment();
  const pmrem = new T.PMREMGenerator(renderer);
  const environment=pmrem.fromScene(studio,0.04);
  scene.environment=environment.texture;
  scene.environmentIntensity = 0.85;
  studio.dispose();
  pmrem.dispose();
  let previewWidth=1920;
  const fullRatio=()=>Math.min(previewWidth/Math.max(1,host.clientWidth),previewWidth*9/16/Math.max(1,host.clientHeight));
  renderer.setPixelRatio(fullRatio());
  host.append(renderer.domElement);
  renderer.domElement.addEventListener("wheel",wheel,{capture:true,passive:false});
  const orbit = new T.OrbitControls(camera, renderer.domElement);
  const transform = new T.TransformControls(camera, renderer.domElement);
  const handles = transform.getHelper();
  // Thicken the visible tubes along their normals without moving the axis or its pick surface.
  const rotationRings=handles.getObjectByProperty("isTransformControlsGizmo",true).gizmo.rotate;
  for(const ring of rotationRings.children){
    const {position,normal}=ring.geometry.attributes;
    const extraRadius=.0075;
    for(let i=0;i<position.count;i++){
      position.setXYZ(i,position.getX(i)+normal.getX(i)*extraRadius,
        position.getY(i)+normal.getY(i)*extraRadius,position.getZ(i)+normal.getZ(i)*extraRadius);
    }
    ring.geometry.computeBoundingSphere();
  }
  function sizeTransform(){
    const {clientWidth:width,clientHeight:height}=host;
    if(!width || !height)return;
    // At size 1 the outer rotation ring spans about 36% of the viewport height.
    const diameter=Math.min(124,Math.min(width,height)/4);
    transform.setSize(transform.getMode()==="rotate"?diameter/(height*.36):1);
  }
  const sky=new T.HemisphereLight(0xffffff,0x777b82,.6);
  renderer.toneMapping=T.ACESFilmicToneMapping;
  scene.add(handles,sky);
  const key = new T.DirectionalLight(0xfff6e9, 2.8);
  key.shadow.autoUpdate=false;
  const lightDirection=new T.Vector3(-4,8,5);
  key.position.copy(lightDirection);
  scene.add(key);
  const grid = new T.GridHelper(120, 120, 0x858c92, dark ? 0x393939 : 0xd1d4d7);
  grid.material.transparent=true;grid.material.opacity=dark?.28:.56;grid.material.depthWrite=false;
  scene.add(grid);
  const content = new T.Group();
  scene.add(content);
  const drawing=sceneDraw(T,renderer,scene,content);
  const ground=new T.Mesh(new T.PlaneGeometry(1,1),new T.ShadowMaterial({opacity:dark?.42:.28,depthWrite:false}));
  const shadowFloor=ground.material, solidFloor=new T.MeshStandardMaterial({color:0xaeb3b6,roughness:.9,metalness:0});
  let floorStyle={mode:"original"}, groundGeneration=0, currentImage="", floorMap=null;
  function rasterImage(url){
    if(typeof url!=="string" || !/^data:image\/(webp|png|jpeg);base64,/.test(url))throw Error("图片格式无效");
    const image=new Image();image.src=url;
    return image.decode().then(()=>image);
  }
  async function setFloor(style={mode:"original"}){
    const generation=++groundGeneration;
    let nextMap=floorMap;
    if(style.mode==="image" && (!floorMap || currentImage!==style.image)){
      const image=await rasterImage(style.image);
      if(disposed || generation!==groundGeneration)return;
      nextMap=new T.CanvasTexture(image);nextMap.colorSpace=T.SRGBColorSpace;
      nextMap.wrapS=nextMap.wrapT=T.RepeatWrapping;nextMap.anisotropy=anisotropy;
    }else if(style.mode!=="image")nextMap=null;
    if(nextMap!==floorMap){floorMap?.dispose();floorMap=nextMap;solidFloor.map=nextMap;solidFloor.needsUpdate=true;}
    currentImage=nextMap?style.image:"";floorStyle=style;
    solidFloor.color.set(nextMap?0xffffff:0xaeb3b6);
    balance();
    boundsDirty=true;render();
  }
  ground.rotation.x=-Math.PI/2;
  ground.receiveShadow=true;ground.visible=false;
  scene.add(ground);
  const bounds=new T.Box3(),center=new T.Vector3(),extent=new T.Vector3(),direction=new T.Vector3();
  let boundsDirty=true, localShadows=false, ambience="original", strength=1, preset="studio";
  const originalBackground=scene.background.clone();let skyMap;
  function outdoorBackground(){
    if(skyMap)return skyMap;
    const skyCanvas=document.createElement("canvas");skyCanvas.width=128;skyCanvas.height=128;
    const ctx=skyCanvas.getContext("2d"),gradient=ctx.createLinearGradient(0,0,0,128);
    gradient.addColorStop(0,"#7098be");gradient.addColorStop(.51,"#dfebf0");gradient.addColorStop(1,"#bfc4bf");
    ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
    skyMap=new T.CanvasTexture(skyCanvas);skyMap.colorSpace=T.SRGBColorSpace;return skyMap;
  }
  function balance(){
    sky.intensity=(preset==="flat"?2:preset==="side"?.35:.6)*strength;
    key.intensity=(preset==="flat"?.4:2.8)*strength;
    scene.environmentIntensity=(ambience==="studio"?1.05:preset==="side"?1.1:.85)*strength;
    key.color.set(ambience==="outside"?0xffeccd:0xfff6e9);
    sky.color.set(ambience==="outside"?0xc5deff:0xffffff);
    scene.background=ambience==="outside"?outdoorBackground():ambience==="studio"?new T.Color(0xa9b0b5):originalBackground;
    ground.material=floorStyle.mode==="original" && ambience==="original"?shadowFloor:solidFloor;
    solidFloor.color.set(floorMap?0xffffff:ambience==="outside"?0xc4c6ba:0xaeb3b6);
    boundsDirty=true;render();
  }
  function updateBounds(){
    if(!boundsDirty)return;
    // Camera motion leaves world-space shadow maps valid.
    drawing.sync();
    key.shadow.needsUpdate=true;
    lamps?.invalidateShadows();
    bounds.makeEmpty();
    for(const obj of content.children)if(obj.visible)bounds.expandByObject(obj);
    boundsDirty=false;
    const empty=bounds.isEmpty();
    ground.visible=floorStyle.mode!=="original" || ambience!=="original" || ((key.castShadow||localShadows) && !empty);
    bounds.getCenter(center);bounds.getSize(extent);
    const span=empty?10:Math.max(.05,extent.length());
    ground.position.set(center.x,(empty?0:Math.min(0,bounds.min.y))-span*.00015,center.z);
    const spacing=Math.max(.1,Math.pow(2,Math.ceil(Math.log2(span/30))));
    grid.scale.setScalar(spacing);
    grid.position.set(Math.round(center.x/spacing)*spacing,ground.position.y+span*.00020,Math.round(center.z/spacing)*spacing);
    const side=Math.max(100,span*24);
    ground.scale.setScalar(side);
    if(floorMap){
      const width=Math.max(.1,Number(floorStyle.width)||4), height=width*floorMap.image.height/floorMap.image.width;
      floorMap.repeat.set(side/width,side/height);
      floorMap.offset.set((center.x-side/2)/width,(-center.z-side/2)/height);
    }
    if(!empty && key.castShadow){
      key.target.position.copy(center);
      key.position.copy(center).addScaledVector(lightDirection.clone().normalize(),span*1.8);
      Object.assign(key.shadow.camera,{left:-span*.55,right:span*.55,top:span*.55,bottom:-span*.55,near:span*.3,far:span*3});
      key.shadow.camera.updateProjectionMatrix();key.shadow.normalBias=span*.00008;
    }
  }
  // Use the occupied depth interval. A tiny fixed near plane loses sub-millimetre decals at overview distances.
  function updateClipPlanes(){
    if(selection?.visible)selection.update();
    updateBounds();if(bounds.isEmpty())return;
    camera.getWorldDirection(direction);
    const depth=(center.x-camera.position.x)*direction.x+(center.y-camera.position.y)*direction.y+(center.z-camera.position.z)*direction.z;
    const half=(extent.x*Math.abs(direction.x)+extent.y*Math.abs(direction.y)+extent.z*Math.abs(direction.z))*.5;
    const distance=Math.max(.0001,camera.position.distanceTo(orbit.target));
    const near=Math.max(.00001,Math.min(distance*.002,.001),Math.min(distance*.2,(depth-half)*.8));
    const far=Math.max(near*2,depth+half+extent.length()*3,distance+20,floorStyle.mode==="original"?0:depth+Math.max(80,extent.length()*16));
    if(camera.near!==near || camera.far!==far){camera.near=near;camera.far=far;camera.updateProjectionMatrix();}
  }
  const byId = new Map(), sources = new Map();
  const manager = new T.LoadingManager();
  manager.setURLModifier(uri => {
    if (/^(blob:|data:)/.test(uri)) return uri;
    throw Error("此模型依赖外部文件，请导出内嵌资源的 GLB。");
  });
  const anisotropy=Math.min(8,(gpu?renderer.getMaxAnisotropy():renderer.capabilities.getMaxAnisotropy()));
  const loader = new T.GLTFLoader(manager);
  const ray = new T.Raycaster();
  let pendingFrame=0, photoMode=false;
  let observed=null,disposed=false,movie=false,lampHandles;
  function stats(){
    const info=renderer.info.render;
    return {width:renderer.domElement.width,height:renderer.domElement.height,calls:gpu?info.drawCalls:info.calls,triangles:info.triangles,frame:gpu?renderer.info.frame:info.frame};
  }
  let compiledLights=0, lightingCompile=null, presentLightEdit=false;
  let staging=!!pipeline.deferFirstFrame, reportingLights=false, resizePending=true;
  const needsLightingCompile=()=>lamps?.shaderRevision && lamps.shaderRevision!==compiledLights;
  async function compileLighting(report,label="准备灯光"){
    report?.(label);
    if(gpu){
      await renderer.compileAsync(scene,camera,null,event=>{
        if(event.lengthComputable && event.total>0)report?.(label,event.loaded,event.total,"percent");
      });
      return;
    }
    await renderer.compileAsync(scene,camera);
    if(disposed)return;
    let hasTransmission=false;
    scene.traverseVisible(object=>{
      const material=object.material;
      if(!hasTransmission && material){
        hasTransmission=Array.isArray(material)?material.some(m=>m.transmission>0):material.transmission>0;
      }
    });
    if(!hasTransmission)return;
    report?.("准备透光材质");
    // WebGL shades the opaque factory a second time in linear colour behind glass.
    // compileAsync captures its render target on submission, before it starts polling.
    const previous=renderer.getRenderTarget();
    let linearPass;
    try{
      renderer.setRenderTarget(environment);
      linearPass=renderer.compileAsync(scene,camera);
    }finally{renderer.setRenderTarget(previous);}
    await linearPass;
  }
  async function readyLighting(){
    while(!disposed && (lightingCompile || needsLightingCompile())){
      if(!lightingCompile){
        const revision=lamps.shaderRevision;
        reportingLights=true;
        lightingCompile=compileLighting(pipeline.lightingProgress)
          .catch(error=>console.warn("灯光预编译失败，将在绘制时重试",error))
          .finally(()=>{
            compiledLights=revision;lightingCompile=null;
            render();
          });
      }
      await lightingCompile;
    }
  }
  function drawScene(){
    try{
      // Resizing clears the backing buffer. Keep the previous image until we can replace it.
      if(resizePending && host.clientWidth && host.clientHeight){
        renderer.setDrawingBufferSize(host.clientWidth,host.clientHeight,fullRatio());
        resizePending=false;
      }
      updateClipPlanes();renderer.render(scene,camera);lampHandles?.draw();if(observed)observed(stats());
    }finally{
      if(reportingLights){reportingLights=false;pipeline.lightingProgress?.(null);}
    }
  }
  function draw(){
    pendingFrame=0;
    if(movie || disposed)return;
    if(presentLightEdit){
      presentLightEdit=false;lampHandles?.draw();render();return;
    }
    if(needsLightingCompile()){
      readyLighting();
      return;
    }
    drawScene();
  }
  const render=afterPaint=>{
    if(afterPaint===true)presentLightEdit=true;
    if(!staging && !movie && !disposed && !pendingFrame && !lightingCompile)pendingFrame=requestAnimationFrame(draw);
  };
  const resize = new ResizeObserver(() => {
    if (movie || !host.clientWidth || !host.clientHeight) return;
    sizeTransform();
    resizePending=true;
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    render();
  });
  resize.observe(host);
  const canvas = renderer.domElement;
  function restored(){boundsDirty=true;render();}
  canvas.addEventListener("webglcontextrestored",restored);
  orbit.addEventListener("change", render);
  transform.addEventListener("change", render);
  let decalPick=null;
  let gizmoDrag = false, start;
  transform.addEventListener("dragging-changed", e => {
    orbit.enabled = !e.value;
    if(e.value){gizmoDrag=true;baseline=transform.object.scale.clone();}
    if(!e.value && transform.object) commitTransform();
  });
  let baseline,uniform=false,measure=null,firstPoint=null,line=null;
  function commitTransform(){
    const obj = transform.object;
    onTransform(obj.userData.instance, {
      position:obj.position.toArray(), rotation:[obj.rotation.x,obj.rotation.y,obj.rotation.z].map(T.MathUtils.radToDeg),
      scale:obj.scale.toArray()
    });
  }
  transform.addEventListener("objectChange",()=>{
    boundsDirty=true;
    if(assembly && transform.object===pivot){
      poseAssembly(assembly.root,assembly.items,{
        position:pivot.position.toArray(),rotation:pivot.rotation.toArray().slice(0,3).map(T.MathUtils.radToDeg)
      },false);
      outlineAssembly();render();
    }
    if(uniform && transform.getMode()==="scale" && baseline){
      const obj=transform.object;
      const ratios=obj.scale.toArray().map((n,i)=>n/baseline.getComponent(i));
      const index=["X","Y","Z"].indexOf(transform.axis);
      const factor=index>=0?ratios[index]:ratios.reduce((a,b)=>Math.abs(b-1)>Math.abs(a-1)?b:a,1);
      obj.scale.copy(baseline).multiplyScalar(Math.max(.000001,factor));
    }
  });
  function clearLine(){
    firstPoint=null;
    if(line){scene.remove(line);line.geometry.dispose();line.material.dispose();line=null;}
  }
  // A close-up pan can move several screen pixels before OrbitControls emits change.
  canvas.addEventListener("pointermove",e=>{
    if(e.buttons===2 && orbit.enabled && orbit.enablePan)render();
  });
  let lightingOpen=false,placingLamp=false,selectedId=null,movableId=null,warmFrame=0;
  function prepareLighting(){
    if(!lightingOpen || disposed || !lamps)return;
    lamps.prepare();
    render();
  }
  const bench=pipeline.workbench;
  function applyShadows(){
    const enabled=key.castShadow||localShadows;
    renderer.shadowMap.enabled=enabled;
    content.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=enabled;});
    boundsDirty=true;
  }
  const lamps=(bench?.previewLights??pipeline.previewLights)?.(T,scene,render,(on,dirty)=>{
    if(localShadows!==on){localShadows=on;applyShadows();}
    if(dirty)renderer.shadowMap.needsUpdate=true;
  },pipeline.onLights);
  function lightSurface(pickRay,hit){
    updateBounds();
    const near=hit?.point??pickRay.ray.intersectPlane(new T.Plane(new T.Vector3(0,1,0),-ground.position.y),new T.Vector3());
    return near && near.distanceTo(center)<Math.max(10,extent.length()*2)?near:null;
  }
  function intersect(pickRay){return pickRay.intersectObjects(content.children.filter(o=>o.visible),true)[0];}
  if(lamps && bench)lampHandles=bench.lightHandles(T,host,camera,lamps,r=>lightSurface(r,intersect(r)),bench.refresh);
  const selection=bench?new T.BoxHelper(undefined,0x3879ff):null;
  if(selection){selection.visible=false;scene.add(selection);}
  // Keep the scene flat for picking, camera tours, photos and offline viewers.
  // Only the transform gizmo is attached to a temporary rigid pivot.
  const pivot=new T.Group(),outline=new T.Group();
  outline.geometry=new T.BufferGeometry();
  scene.add(pivot);
  let assembly=null;
  function assemblyBounds(items,visibleOnly){
    const box=new T.Box3();
    for(const item of items){
      const part=byId.get(item.id);
      if(part && (!visibleOnly||part.visible))box.expandByObject(part);
    }
    return box;
  }
  function outlineAssembly(){
    const box=assemblyBounds(assembly.items,true);
    if(box.isEmpty())return false;
    // BoxHelper reads the local bounding box of this unrendered proxy.
    outline.geometry.boundingBox=box;
    selection?.setFromObject(outline);
    return true;
  }
  function setPivot(root){
    pivot.userData.instance=root.id;
    pivot.position.fromArray(root.position);
    pivot.rotation.set(...root.rotation.map(T.MathUtils.degToRad));
    pivot.updateMatrixWorld();
  }
  function poseAssembly(root,items,pose,commit=true){
    const from=new T.Vector3(...root.position),to=new T.Vector3(...pose.position);
    const temp=new T.Group();
    temp.rotation.set(...root.rotation.map(T.MathUtils.degToRad));
    const inverse=temp.quaternion.clone().invert();
    temp.rotation.set(...pose.rotation.map(T.MathUtils.degToRad));
    const delta=temp.quaternion.clone().multiply(inverse);
    // Always start from the saved pose. Never accumulate mouse-move deltas.
    const updates=[];
    for(const item of items){
      const pos=new T.Vector3(...item.position).sub(from).applyQuaternion(delta).add(to);
      temp.rotation.set(...item.rotation.map(T.MathUtils.degToRad));
      temp.quaternion.premultiply(delta);
      const rotation=pose.rotation.every((v,i)=>v===root.rotation[i])?item.rotation:
        temp.rotation.toArray().slice(0,3).map(T.MathUtils.radToDeg);
      updates.push({item,position:pos.toArray(),rotation});
    }
    for(const {item,position,rotation} of updates){
      const object=byId.get(item.id);
      if(object){
        object.position.fromArray(position);object.rotation.set(...rotation.map(T.MathUtils.degToRad));
      }
      if(commit)Object.assign(item,{position,rotation});
    }
    boundsDirty=true;
    if(commit){
      Object.assign(root,{position:pose.position,rotation:pose.rotation});
      setPivot(root);outlineAssembly();render();
    }
  }
  function updateSelection(){
    transform.detach();
    if(assembly)setPivot(assembly.root);
    const obj=assembly?pivot:byId.get(selectedId);
    const show=!!obj?.visible && !photoMode && !lightingOpen && !measure && (!assembly||outlineAssembly());
    if(selection){selection.visible=show;if(show&&!assembly)selection.setFromObject(obj);}
    if(show && movableId===selectedId)transform.attach(obj);
    render();
  }
  // Only probe on an explicit part focus. Preserve the current angle when clear,
  // and never change visibility just to get a sight line through an assembly.
  function focusDirection(part,heading,distance){
    const bounds=new T.Box3();
    const objects=content.children.filter(o=>o.visible &&
      bounds.setFromObject(o).distanceToPoint(orbit.target)<=distance);
    const probe=new T.Raycaster(),point=new T.Vector3();
    probe.far=distance;
    function first(direction){
      probe.set(point.copy(orbit.target).addScaledVector(direction,distance),direction.clone().negate());
      probe.near=0;
      const hit=probe.intersectObjects(objects,true)[0];
      let root=hit?.object;
      while(root && root.parent!==content)root=root.parent;
      if(root && root!==part)return root;
      // The candidate camera can be inside an opaque shell. Its outward face
      // only registers from the reverse direction. Ignore anything behind the part.
      probe.near=hit ? Math.max(0,distance-hit.distance+1e-6) : 0;
      probe.set(orbit.target,direction);
      const back=probe.intersectObjects(objects,true)[0];
      return back ? back.object : root;
    }
    const front=first(heading);
    if(!front || front===part)return heading;
    // Try side views before diagonals to avoid aiming along rows of neighbouring parts.
    for(const offset of [0,Math.PI/3,-Math.PI/3,Math.PI/4]){
      const directions=Array.from({length:4},(_,i)=>{
        const a=offset+i*Math.PI/2;
        return new T.Vector3(Math.sin(a),.045,Math.cos(a)).normalize();
      });
      directions.sort((a,b)=>b.dot(heading)-a.dot(heading));
      for(const direction of directions)if(first(direction)===part)return direction;
    }
    return heading;
  }
  function frameBox(box,part){
    if(box.isEmpty())return;
    const heading=camera.position.clone().sub(orbit.target).normalize();
    box.getCenter(orbit.target);
    const size=Math.max(part ? .001 : .5,box.getSize(new T.Vector3()).length());
    const distance=size*.65/Math.tan(camera.fov*Math.PI/360)/Math.min(1,camera.aspect);
    const direction=part?focusDirection(part,heading,distance):heading;
    camera.position.copy(orbit.target).addScaledVector(direction,distance);orbit.update();render();
  }
  function modelHit(e){
    const box=canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-box.left)/box.width-1,1-2*(e.clientY-box.top)/box.height),camera);
    return ray.intersectObjects(content.children.filter(o=>o.visible),true)[0];
  }
  // OrbitControls shrinks every step against a fixed pivot. In a walk-through
  // the pivot can be in empty space, well in front of the actual machine.
  const navRay=new T.Raycaster(), forward=new T.Vector3();
  let anchor=null, rightDown=false, flight=0, flightKey="", lastFlight=0;
  function aim(e){
    camera.updateMatrixWorld();
    camera.getWorldDirection(forward);
    const rect=canvas.getBoundingClientRect();
    navRay.setFromCamera(new T.Vector2(2*(e.clientX-rect.left)/rect.width-1,1-2*(e.clientY-rect.top)/rect.height),camera);
    const dir=navRay.ray.direction;
    // Reuse the hit along a stationary cursor ray during a wheel burst.
    if(!anchor || e.timeStamp-anchor.time>240 || !anchor.position.equals(camera.position) ||
        anchor.direction.distanceToSquared(dir)>1e-14){
      const hit=intersect(navRay);
      anchor={time:e.timeStamp,position:camera.position.clone(),direction:dir.clone(),point:hit?.point};
    }
    return anchor.point?.distanceTo(camera.position);
  }
  function setPivot(depth){
    orbit.target.copy(camera.position).addScaledVector(forward,Math.max(.01,depth));
    orbit.update();
    render();
  }
  function wheel(e){
    if(!e.deltaY)return;
    e.preventDefault();e.stopImmediatePropagation();
    if(!orbit.enabled||!orbit.enableZoom||movie||canvas.closest("[inert]"))return;
    const pixels=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?canvas.clientHeight:1);
    const ticks=T.MathUtils.clamp(-pixels*(e.ctrlKey?4:1)/100,-3,3);
    const distance=aim(e), dir=navRay.ray.direction;
    const projection=dir.dot(forward);
    const radius=camera.position.distanceTo(orbit.target);
    const free=rightDown || (e.buttons&2);
    const remaining=distance??Math.max(radius,1)/projection;
    // A constant travel step with the right button held lets us pass an
    // enclosure or floor. Normal zoom stops 15 mm short of the picked face.
    const step=free?ticks*.45:remaining*(1-Math.exp(-.16*ticks));
    const move=free||distance==null||step<0?step:Math.min(step,Math.max(0,distance-.015));
    if(!Number.isFinite(move)||remaining-move>1e8)return;
    camera.position.addScaledVector(dir,move);
    setPivot(free?Math.max(1,radius):(remaining-move)*projection);
    if(free)anchor=null;
    else anchor.position.copy(camera.position);
  }
  function stopFlight(){
    rightDown=false;flightKey="";cancelAnimationFrame(flight);flight=0;
  }
  function fly(now){
    flight=0;
    if(!rightDown||!flightKey||!orbit.enabled||movie||canvas.closest("[inert]"))return;
    const dt=Math.min(.05,Math.max(0,(now-lastFlight)/1000));lastFlight=now;
    camera.getWorldDirection(forward);
    const step=(flightKey==="KeyW"?1:-1)*3*dt;
    camera.position.addScaledVector(forward,step);
    orbit.target.addScaledVector(forward,step);
    orbit.update();render();
    flight=requestAnimationFrame(fly);
  }
  function travel(e){
    if(!rightDown || !["KeyW","KeyS"].includes(e.code) || e.ctrlKey || e.altKey || e.metaKey ||
        e.target.closest?.("input,textarea,[contenteditable=true]"))return;
    e.preventDefault();flightKey=e.code;
    if(!flight){lastFlight=performance.now();flight=requestAnimationFrame(fly);}
  }
  function stopKey(e){if(e.code===flightKey)flightKey="";}
  canvas.addEventListener("pointerdown",e=>{
    anchor=null;
    if(e.button!==2 || !orbit.enabled || movie)return;
    rightDown=true;
    const distance=aim(e);
    setPivot(distance==null?Math.max(1,camera.position.distanceTo(orbit.target)):distance*navRay.ray.direction.dot(forward));
  },true);
  canvas.addEventListener("pointerup",stopFlight);
  canvas.addEventListener("pointercancel",stopFlight);
  canvas.addEventListener("lostpointercapture",stopFlight);
  window.addEventListener("blur",stopFlight);
  window.addEventListener("keydown",travel);
  window.addEventListener("keyup",stopKey);
  canvas.addEventListener("dblclick", e=>{
    if(!document.body.classList.contains("route-mode")){
      if(photoMode||measure||lightingOpen||decalPick)return;
      let obj=modelHit(e)?.object;
      while(obj && obj.parent!==content)obj=obj.parent;
      if(obj)bench?.enterHit?.(obj.userData.instance);
      return;
    }
    const hit=modelHit(e);
    if(hit){orbit.target.copy(hit.point);orbit.update();render();}
  });
  // A returning orbit drag or a pinch can finish at its starting pixel.
  function moved(e){
    return !start||e.pointerId!==start.id||Math.hypot(e.clientX-start.x,e.clientY-start.y)>4;
  }
  canvas.addEventListener("pointerdown", e => {
    gizmoDrag=false;
    start=e.isPrimary&&e.button===0?{id:e.pointerId,x:e.clientX,y:e.clientY}:null;
  }, true);
  canvas.addEventListener("pointermove",e=>{if(start&&moved(e))start=null;});
  canvas.addEventListener("pointercancel",()=>{start=null;});
  canvas.addEventListener("pointerup", e => {
    const pick=!photoMode&&!gizmoDrag&&e.button===0&&!moved(e);
    start=null;
    if(!pick||document.body.classList.contains("route-mode"))return;
    const hit=modelHit(e);
    if(placingLamp){const p=lightSurface(ray,hit);if(p)lamps.pointAt(p);bench.placed(!!p);return;}
    if(decalPick){
      if(!hit?.face)return;
      let group=hit.object;
      while(group.parent && group.parent!==content)group=group.parent;
      if(group.userData.instance!==decalPick.id)return;
      const n=hit.face.normal.clone().applyNormalMatrix(hit.object.normalMatrix.clone().getNormalMatrix(hit.object.matrixWorld));
      const up=new T.Vector3(0,1,0);
      if(Math.abs(up.dot(n))>.98)up.set(0,0,-1);
      const right=up.clone().cross(n).normalize(),vertical=n.clone().cross(right).normalize();
      const {mark,done}=decalPick,offset=hit.point.clone().addScaledVector(n,Math.max(.0001,mark.width*.0005));
      const coords=[[ -1,1 ],[1,1],[-1,-1],[1,-1]].flatMap(([x,y])=>
        group.worldToLocal(offset.clone().addScaledVector(right,x*mark.width/2).addScaledVector(vertical,y*mark.width/mark.aspect/2)).toArray());
      decalPick=null;done({...mark,coords});return;
    }
    if(measure){
      if(!hit)return;
      if(!firstPoint){
        clearLine();firstPoint=hit.point.clone();measure("已选起点，再点一个模型表面");
      }else{
        const geometry=new T.BufferGeometry().setFromPoints([firstPoint,hit.point]);
        line=new T.Line(geometry,new T.LineBasicMaterial({color:0xff6214,depthTest:false}));
        line.renderOrder=999;scene.add(line);
        measure(firstPoint.distanceTo(hit.point).toFixed(3)+" 米");firstPoint=null;
      }
      render();return;
    }
    let obj=hit?.object;
    while(obj && obj.parent!==content) obj=obj.parent;
    if(!lightingOpen)onSelect(obj?.userData.instance??null);
  });
  let batching=false;
  const originals=new Map();
  const loadingMarks=new Set();
  function releaseMarks(layer){
    for(const mesh of layer.children){mesh.geometry.dispose();mesh.material.map?.dispose();mesh.material.dispose();}
    layer.clear();
  }
  function syncMarks(group, marks=[]){
    if(group.userData.markSource===marks || (!marks.length && !group.userData.markLayer))return;
    group.userData.markSource=marks;
    let layer=group.userData.markLayer;
    if(!layer){layer=new T.Group();group.userData.markLayer=layer;group.add(layer);}
    releaseMarks(layer);
    for(const mark of marks){
      if(!mark || typeof mark.image!=="string" || !/^data:image\/(webp|png|jpeg);base64,/.test(mark.image))continue;
      if(!Array.isArray(mark.coords)||mark.coords.length!==12||!mark.coords.every(Number.isFinite))continue;
      const g=new T.PlaneGeometry(1,1);g.setAttribute("position",new T.Float32BufferAttribute(mark.coords,3));g.computeVertexNormals();
      const mat=new T.MeshStandardMaterial({transparent:true,alphaTest:.08,roughness:.9,polygonOffset:true,polygonOffsetFactor:-2});
      const mesh=new T.Mesh(g,mat);mesh.visible=false;mesh.raycast=()=>{};layer.add(mesh);
      const task=rasterImage(mark.image).then(image=>{
        if(disposed || mesh.parent!==layer)return;
        mat.map=new T.CanvasTexture(image);mat.map.colorSpace=T.SRGBColorSpace;mat.map.anisotropy=anisotropy;
        mat.needsUpdate=true;mesh.visible=true;render();
      }).catch(()=>{}).finally(()=>loadingMarks.delete(task));
      loadingMarks.add(task);
    }
  }
  function apply(item) {
    const obj=byId.get(item.id);
    if(!obj)return;
    boundsDirty=true;
    obj.position.fromArray(item.position);
    obj.rotation.set(...item.rotation.map(T.MathUtils.degToRad));
    obj.scale.fromArray(item.scale);
    syncMarks(obj,item.decals);
    if(!batching)render();
  }
  return {
    setFloor,
    lamps,
    addLamp(type){const part=byId.get(selectedId),target=part?.visible?new T.Box3().setFromObject(part).getCenter(new T.Vector3()):orbit.target;
      if(type==="duo")lamps.setup(target,camera.position);else lamps.add(type,target,camera.position);},
    frameLights(){const lamp=lamps.active;if(lamp)frameBox(new T.Box3().setFromPoints([new T.Vector3(...lamp.target),bench.lampPosition(T,lamp)]));},
    focusSelected(){
      if(assembly)return frameBox(assemblyBounds(assembly.items,true));
      const obj=byId.get(selectedId);if(obj?.visible)frameBox(new T.Box3().setFromObject(obj),obj);
    },
    assemblyCenter(items){return assemblyBounds(items,false).getCenter(new T.Vector3()).toArray();},
    poseAssembly,
    lightingMode(on){
      if(on && !lightingOpen && !lamps.shaderRevision){
        cancelAnimationFrame(warmFrame);
        if(staging)lamps.prepare();
        else warmFrame=requestAnimationFrame(()=>{warmFrame=requestAnimationFrame(prepareLighting);});
      }
      lightingOpen=on;updateSelection();
    },
    placeLamp(on){placingLamp=on;host.classList.toggle("placing",on);render();},
    environment(mode,value){ambience=mode;strength=value/100;balance();},
    readySurfaces(){return Promise.all([...loadingMarks,readyLighting()]);},
    async presentFirstFrame(report){
      await Promise.all([...loadingMarks]);
      updateBounds();
      await compileLighting(report,"准备场景材质");
      compiledLights=lamps?.shaderRevision||0;
      report("绘制首帧");
      drawScene();
      staging=false;
    },
    previewSize(width){previewWidth=width;resizePending=true;render();},
    snap(step){transform.setTranslationSnap(step||null);transform.setRotationSnap(step?Math.PI/12:null);},
    pickDecal(id,mark,done){decalPick=mark?{id,mark,done}:null;if(mark)transform.detach();},
    floorOffset(id){const obj=byId.get(id);if(!obj)return null;const box=new T.Box3().setFromObject(obj.children[0],true);return box.isEmpty()?null:-box.min.y;},
    observe(callback){observed=callback;if(callback)callback(stats());},
    kind:gpu?"gpu":"gl",
    tourMapSource(){
      updateBounds();
      return {renderer,scene,bounds,camera:key.shadow.camera.clone(),viewCamera:camera,orbit};
    },
    cameraState(){return {position:camera.position.toArray(),target:orbit.target.toArray()};},
    restoreCamera(state){camera.position.fromArray(state.position);orbit.target.fromArray(state.target);orbit.update();render();},
    photoInput(){
      updateClipPlanes();
      const objects=[];
      for(const [id,group] of byId){
        if(!group.visible)continue;
        const source=T.clone(originals.get(id));
        const wrapper=new T.Group();
        wrapper.position.copy(group.position);wrapper.quaternion.copy(group.quaternion);wrapper.scale.copy(group.scale);
        wrapper.add(source);if(group.userData.markLayer)wrapper.add(group.userData.markLayer.clone());objects.push(wrapper);
      }
      const shot=camera.clone();shot.aspect=16/9;shot.updateProjectionMatrix();
      return {objects,camera:shot,lights:lamps?.photoLights()||[],strength,floor:ground.material===shadowFloor?null:ground.clone(),background:scene.background,target:orbit.target.clone()};
    },
    async startMovie(width,height){
      await this.readySurfaces();movie=true;
      const restore=()=>{
        movie=false;renderer.setDrawingBufferSize(host.clientWidth,host.clientHeight,fullRatio());
        camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();render();
      };
      try{renderer.setDrawingBufferSize(width,height,1);camera.aspect=width/height;camera.updateProjectionMatrix();return restore;}
      catch(error){restore();throw error;}
    },
    movieFrame(state,ctx){
      camera.position.fromArray(state.position);orbit.target.fromArray(state.target);orbit.update();
      updateClipPlanes();renderer.render(scene,camera);ctx.drawImage(canvas,0,0);
    },
    quickPhoto(width=1280){
      const height=width*9/16,prevAspect=camera.aspect,image=document.createElement("canvas");
      image.width=width;image.height=height;
      try{
        renderer.setDrawingBufferSize(width,height,1);camera.aspect=16/9;camera.updateProjectionMatrix();
        updateClipPlanes();renderer.render(scene,camera);image.getContext("2d").drawImage(canvas,0,0);
      }finally{
        camera.aspect=prevAspect;camera.updateProjectionMatrix();
        renderer.setDrawingBufferSize(host.clientWidth,host.clientHeight,fullRatio());render();
      }
      return new Promise((resolve,reject)=>image.toBlob(blob=>blob?resolve(blob):reject(Error("未能生成图片")),"image/png"));
    },
    async dispose(){
      stopFlight();
      window.removeEventListener("blur",stopFlight);
      window.removeEventListener("keydown",travel);
      window.removeEventListener("keyup",stopKey);
      disposed=true;cancelAnimationFrame(warmFrame);resize.disconnect();cancelAnimationFrame(pendingFrame);observed=null;
      if(reportingLights)pipeline.lightingProgress?.(null);
      if(lightingCompile)await lightingCompile;
      canvas.removeEventListener("webglcontextrestored",restored);
      drawing.dispose();
      lamps?.dispose();lampHandles?.dispose();skyMap?.dispose();
      transform.detach();transform.dispose();orbit.dispose();clearLine();
      outline.geometry.dispose();
      const geometries=new Set(),mats=new Set(),textures=new Set();
      function collect(root){root.traverse(o=>{
        if(o.geometry)geometries.add(o.geometry);
        for(const m of [].concat(o.material||[])){mats.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v);}
      });}
      collect(scene);
      for(const src of originals.values())collect(src);
      for(const v of [...geometries,...mats,...textures])v.dispose();
      solidFloor.dispose();shadowFloor.dispose();environment.dispose();key.shadow.dispose();renderer.dispose();if(!gpu)renderer.forceContextLoss();canvas.remove();
    },
    shadows(enabled){
      key.castShadow=enabled;applyShadows();
      boundsDirty=true;
      scene.add(key.target);
      key.shadow.mapSize.set(2048,2048);

      render();
    },
    async populate(items, failed, progress) {
      let next=0,completed=0;
      progress?.(0,items.length);
      const worker=async()=>{
        while(next<items.length){
          const item=items[next++];
          try{await this.add(item);}catch(error){failed(item,error);}
          progress?.(++completed,items.length);
        }
      };
      batching=true;
      try{await Promise.all(Array.from({length:Math.min(4,items.length)},worker));}
      finally{batching=false;render();}
    },
    async add(item) {
      const url=fileUrl(item);
      if(!sources.has(url)) sources.set(url,(async()=>{
        const response=await fetch(url);
        if(!response.ok) throw Error("无法读取模型文件（"+response.status+"）");
        const parsed=await loader.parseAsync(await response.arrayBuffer(),"");
        drawing.register(parsed.scene);
        parsed.scene.traverse(obj=>{
          if(!obj.isMesh)return;
          const materials=Array.isArray(obj.material)?obj.material:[obj.material];
          for(const material of materials)if(material.map)material.map.anisotropy=anisotropy;
        });
        return parsed.scene;
      })().catch(e=>{sources.delete(url);throw e;}));
      const source=await sources.get(url);
      const obj=new T.Group();
      obj.userData.instance=item.id;
      originals.set(item.id,source);
      // Clone the instance hierarchy while sharing the authored geometry and materials.
      obj.add(T.clone(source));
      if(key.castShadow||localShadows)obj.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
      content.add(obj);
      drawing.topologyChanged();
      byId.set(item.id,obj);
      apply(item);
    },
    apply,
    show(id,enabled){const o=byId.get(id);if(o && o.visible!==enabled){o.visible=enabled;boundsDirty=true;}render();},
    uniform(value){uniform=value;},
    showGrid(visible){grid.visible=visible;render();},
    photo(enabled){
      photoMode=enabled;lamps?.clean(enabled);updateSelection();
      if(enabled)transform.detach();
      if(line)line.visible=!enabled;
      render();
    },
    background(color){originalBackground.set(color);balance();},
    backgroundColor(){return "#"+originalBackground.getHexString();},
    lighting(mode){
      preset=mode;
      lightDirection.set(mode==="side"?-8:-4,mode==="side"?3:8,5);
      if(key.castShadow)this.shadows(true);
      else key.position.copy(key.target.position).add(lightDirection);
      balance();
    },
    measure(callback){measure=callback;clearLine();if(callback)transform.detach();render();},
    select(id,movable=id,group=null){selectedId=id;movableId=movable;assembly=group;updateSelection();},
    mode(value){transform.setMode(value);sizeTransform();},
    remove(id){
      boundsDirty=true;transform.detach();
      const group=byId.get(id);
      if(group){
        if(group.userData.markLayer)releaseMarks(group.userData.markLayer);
        content.remove(group);drawing.topologyChanged();
      }
      byId.delete(id);originals.delete(id);render();
    },
    fit(){
      const box=new T.Box3();for(const obj of content.children)if(obj.visible)box.expandByObject(obj);
      if(box.isEmpty()) return;
      const center=box.getCenter(new T.Vector3());
      const size=Math.max(box.getSize(new T.Vector3()).length(),0.01);
      const distance=size*1.65/Math.min(1,camera.aspect);
      camera.position.copy(center).addScaledVector(new T.Vector3(1,.75,1.25).normalize(),distance);
      orbit.target.copy(center);
      camera.updateProjectionMatrix();orbit.update();render();
    },
    async cover(){
      await this.readySurfaces();
      const visible=handles.visible, concealed=content.children.filter(o=>!o.visible);
      for(const obj of concealed)obj.visible=true;
      if(line)line.visible=false;
      const hadSelection=selection?.visible;if(selection)selection.visible=false;lamps?.clean(true);
      const image=document.createElement("canvas");
      try{
        handles.visible=false;boundsDirty=true;updateClipPlanes();
        renderer.render(scene,camera);
        image.width=Math.min(canvas.width,900);image.height=Math.max(1,Math.round(canvas.height*image.width/canvas.width));
        image.getContext("2d").drawImage(canvas,0,0,image.width,image.height);
      }finally{
        for(const obj of concealed)obj.visible=false;
        if(line)line.visible=true;
        if(selection)selection.visible=hadSelection;lamps?.clean(photoMode);handles.visible=visible;boundsDirty=true;render();
      }
      return new Promise(resolve=>image.toBlob(resolve,"image/png"));
    }
  };
}
