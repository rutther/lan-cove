// Cluster vertices only for the working preview. Keep the original mesh for detailed viewing and export.
function reduceGeometry(geometry,T){
  const pos=geometry.getAttribute("position"),index=geometry.index;
  if(!pos || pos.count<2400 || geometry.groups.length || geometry.getAttribute("skinIndex"))return geometry;
  if(!geometry.boundingBox)geometry.computeBoundingBox();
  const bounds=geometry.boundingBox,size=bounds.getSize(new T.Vector3());
  const divisions=18, cells=new Map(), remap=new Uint32Array(pos.count), representatives=[];
  const cell=(n,min,span)=>Math.min(divisions-1,Math.floor((n-min)*divisions/(span||1)));
  for(let i=0;i<pos.count;i++){
    const x=cell(pos.getX(i),bounds.min.x,size.x),y=cell(pos.getY(i),bounds.min.y,size.y);
    const z=cell(pos.getZ(i),bounds.min.z,size.z),key=(x*divisions+y)*divisions+z;
    if(!cells.has(key)){cells.set(key,representatives.length);representatives.push(i);}
    remap[i]=cells.get(key);
  }
  const indices=[],n=index?index.count:pos.count;
  for(let i=0;i+2<n;i+=3){
    const a=remap[index?index.getX(i):i],b=remap[index?index.getX(i+1):i+1],c=remap[index?index.getX(i+2):i+2];
    if(a!==b && b!==c && a!==c)indices.push(a,b,c);
  }
  if(!indices.length || indices.length>n*.8)return geometry;
  const lod=new T.BufferGeometry();
  for(const name of ["position","uv","color"]){
    const attr=geometry.getAttribute(name);
    if(!attr)continue;
    const values=new Float32Array(representatives.length*attr.itemSize);
    for(const [j,i] of representatives.entries())
      for(let k=0;k<attr.itemSize;k++)values[j*attr.itemSize+k]=attr.getComponent(i,k);
    lod.setAttribute(name,new T.Float32BufferAttribute(values,attr.itemSize));
  }
  lod.setIndex(indices);lod.computeVertexNormals();
  return lod;
}

export function createSceneView(host, onSelect, onTransform, fileUrl = item => "/api/v1/versions/"+encodeURIComponent(item.version)+"/files/"+item.ordinal+"?inline=1", pipeline) {
  const T=pipeline.T;
  const scene = new T.Scene();
  const dark = document.documentElement.dataset.scheme === "dark";
  scene.background = new T.Color(dark ? 0x788089 : 0xdce1e5);
  const camera = new T.PerspectiveCamera(40, 1, 0.002, 10000);
  camera.position.set(5, 4, 6);
  const renderer = pipeline.renderer || new T.WebGLRenderer({antialias:true, alpha:false,powerPreference:"high-performance"});
  const gpu=pipeline.kind==="gpu";
  renderer.shadowMap.type=gpu?T.PCFShadowMap:T.PCFSoftShadowMap;
  const studio = new T.RoomEnvironment();
  const pmrem = new T.PMREMGenerator(renderer);
  const environment=pmrem.fromScene(studio,0.04);
  scene.environment=environment.texture;
  scene.environmentIntensity = 0.85;
  studio.dispose();
  pmrem.dispose();
  let previewWidth=1280;
  const fullRatio=()=>Math.min(previewWidth/Math.max(1,host.clientWidth),previewWidth*9/16/Math.max(1,host.clientHeight));
  renderer.setPixelRatio(fullRatio());
  host.append(renderer.domElement);
  const orbit = new T.OrbitControls(camera, renderer.domElement);
  const transform = new T.TransformControls(camera, renderer.domElement);
  const handles = transform.getHelper();
  const sky=new T.HemisphereLight(0xffffff,0x777b82,.6);
  renderer.toneMapping=T.ACESFilmicToneMapping;
  scene.add(handles,sky);
  const key = new T.DirectionalLight(0xfff6e9, 2.8);
  const lightDirection=new T.Vector3(-4,8,5);
  key.position.copy(lightDirection);
  scene.add(key);
  const grid = new T.GridHelper(120, 120, 0x858c92, dark ? 0x393939 : 0xd1d4d7);
  scene.add(grid);
  const content = new T.Group();
  scene.add(content);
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
  const draw=()=>{pendingFrame=0;if(movie)return;updateClipPlanes();renderer.render(scene,camera);lampHandles?.draw();if(observed)observed(stats());};
  const render=()=>{if(!movie && !disposed && !pendingFrame)pendingFrame=requestAnimationFrame(draw);};
  const resize = new ResizeObserver(() => {
    if (movie || !host.clientWidth || !host.clientHeight) return;
    renderer.setDrawingBufferSize(host.clientWidth,host.clientHeight,fullRatio());
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    render();
  });
  resize.observe(host);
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
  const canvas = renderer.domElement;
  let lightingOpen=false,placingLamp=false,selectedId=null,movableId=null,warmFrame=0;
  function prepareLighting(){
    if(!lightingOpen || disposed || !lamps)return;
    lamps.prepare();
    // Show the panel before asking the driver to compile the lighting variation.
    renderer.compileAsync(scene,camera).then(render).catch(()=>{if(!disposed)render();});
  }
  const bench=pipeline.workbench;
  function applyShadows(){
    const enabled=key.castShadow||localShadows;
    renderer.shadowMap.enabled=enabled;
    content.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=enabled;});
    boundsDirty=true;
  }
  const lamps=bench?.previewLights(T,scene,render,(on,dirty)=>{
    if(localShadows!==on){localShadows=on;applyShadows();}
    if(dirty)renderer.shadowMap.needsUpdate=true;
  });
  function lightSurface(pickRay,hit){
    updateBounds();
    const near=hit?.point??pickRay.ray.intersectPlane(new T.Plane(new T.Vector3(0,1,0),-ground.position.y),new T.Vector3());
    return near && near.distanceTo(center)<Math.max(10,extent.length()*2)?near:null;
  }
  function intersect(pickRay){return pickRay.intersectObjects(content.children.filter(o=>o.visible),true)[0];}
  if(lamps)lampHandles=bench.lightHandles(T,host,camera,lamps,r=>lightSurface(r,intersect(r)),bench.refresh);
  const selection=bench?new T.BoxHelper(undefined,0x3879ff):null;
  if(selection){selection.visible=false;scene.add(selection);}
  function updateSelection(){
    transform.detach();
    const obj=byId.get(selectedId), show=!!obj?.visible && !photoMode && !lightingOpen && !measure;
    if(selection){selection.visible=show;if(show)selection.setFromObject(obj);}
    if(show && movableId===selectedId)transform.attach(obj);
    render();
  }
  function frameBox(box){
    if(box.isEmpty())return;
    const heading=camera.position.clone().sub(orbit.target).normalize();
    box.getCenter(orbit.target);
    const distance=Math.max(.5,box.getSize(new T.Vector3()).length())*.65/Math.tan(camera.fov*Math.PI/360);
    camera.position.copy(orbit.target).addScaledVector(heading,distance/Math.min(1,camera.aspect));orbit.update();render();
  }
  function modelHit(e){
    const box=canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-box.left)/box.width-1,1-2*(e.clientY-box.top)/box.height),camera);
    return ray.intersectObjects(content.children.filter(o=>o.visible),true)[0];
  }
  canvas.addEventListener("dblclick", e=>{
    if(!document.body.classList.contains("route-mode"))return;
    const hit=modelHit(e);
    if(hit){orbit.target.copy(hit.point);orbit.update();render();}
  });
  canvas.addEventListener("pointerdown", e => {gizmoDrag=false;start=[e.clientX,e.clientY];}, true);
  canvas.addEventListener("pointerup", e => {
    if (photoMode || !start || gizmoDrag || e.button!==0 || Math.hypot(e.clientX-start[0],e.clientY-start[1])>4) return;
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
    if(obj) onSelect(obj.userData.instance);
  });
  let batching=false, lightweight=false;
  const originals=new Map(), proxies=new WeakMap(), reduced=new WeakMap();
  function simplified(source){
    if(proxies.has(source))return proxies.get(source);
    const proxy=source.clone(true);
    proxy.traverse(mesh=>{
      if(!mesh.isMesh || mesh.isSkinnedMesh || mesh.morphTargetInfluences?.length || Array.isArray(mesh.material))return;
      let geometry=mesh.geometry;
      if(!reduced.has(geometry))reduced.set(geometry,reduceGeometry(geometry,T));
      mesh.geometry=reduced.get(geometry);
    });
    proxies.set(source,proxy);
    return proxy;
  }
  function representation(source){
    return lightweight?simplified(source).clone():T.clone(source);
  }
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
    focusSelected(){const obj=byId.get(selectedId);if(obj?.visible)frameBox(new T.Box3().setFromObject(obj));},
    lightingMode(on){
      if(on && !lightingOpen && !lamps.shaderRevision){
        cancelAnimationFrame(warmFrame);
        warmFrame=requestAnimationFrame(()=>{warmFrame=requestAnimationFrame(prepareLighting);});
      }
      lightingOpen=on;updateSelection();
    },
    placeLamp(on){placingLamp=on;host.classList.toggle("placing",on);render();},
    environment(mode,value){ambience=mode;strength=value/100;balance();},
    readySurfaces(){return Promise.all([...loadingMarks]);},
    previewSize(width){previewWidth=width;renderer.setDrawingBufferSize(host.clientWidth,host.clientHeight,fullRatio());render();},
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
    dispose(){
      disposed=true;cancelAnimationFrame(warmFrame);lamps?.dispose();lampHandles?.dispose();skyMap?.dispose();resize.disconnect();cancelAnimationFrame(pendingFrame);observed=null;
      transform.detach();transform.dispose();orbit.dispose();clearLine();
      const geometries=new Set(),mats=new Set(),textures=new Set();
      function collect(root){root.traverse(o=>{
        if(o.geometry)geometries.add(o.geometry);
        for(const m of [].concat(o.material||[])){mats.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v);}
      });}
      collect(scene);
      for(const src of originals.values()){collect(src);if(proxies.has(src))collect(proxies.get(src));}
      for(const v of [...geometries,...mats,...textures])v.dispose();
      solidFloor.dispose();shadowFloor.dispose();environment.dispose();key.shadow.dispose();renderer.dispose();if(!gpu)renderer.forceContextLoss();canvas.remove();
    },
    lightweight(){return lightweight;},
    detailMode(light){
      if(light===lightweight)return;
      lightweight=light;
      for(const [id,group] of byId){
        group.remove(group.children[0]);const model=representation(originals.get(id));group.add(model);
        const layer=group.userData.markLayer;if(layer){group.remove(layer);group.add(layer);}
        if(key.castShadow||localShadows)group.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
      }
      render();
    },
    shadows(enabled){
      key.castShadow=enabled;applyShadows();
      boundsDirty=true;
      scene.add(key.target);
      key.shadow.mapSize.set(2048,2048);

      render();
    },
    async populate(items, failed) {
      lightweight=items.length>=150;
      let next=0;
      const worker=async()=>{
        while(next<items.length){
          const item=items[next++];
          try{await this.add(item);}catch(error){failed(item,error);}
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
      obj.add(representation(source));
      if(key.castShadow||localShadows)obj.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true;});
      content.add(obj);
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
    select(id,movable=id){selectedId=id;movableId=movable;updateSelection();},
    mode(value){transform.setMode(value);},
    remove(id){boundsDirty=true;transform.detach();if(byId.has(id)){const group=byId.get(id);if(group.userData.markLayer)releaseMarks(group.userData.markLayer);content.remove(group);}byId.delete(id);originals.delete(id);render();},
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
      handles.visible=false;boundsDirty=true;updateClipPlanes();
      renderer.render(scene,camera);
      const image=document.createElement("canvas");
      image.width=Math.min(canvas.width,900);image.height=Math.max(1,Math.round(canvas.height*image.width/canvas.width));
      image.getContext("2d").drawImage(canvas,0,0,image.width,image.height);
      for(const obj of concealed)obj.visible=false;
      if(line)line.visible=true;
      if(selection)selection.visible=hadSelection;lamps?.clean(photoMode);handles.visible=visible;boundsDirty=true;render();
      return new Promise(resolve=>image.toBlob(resolve,"image/png"));
    }
  };
}
