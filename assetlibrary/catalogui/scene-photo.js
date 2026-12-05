// Some models store lettering as opaque textured sheets immediately above an untextured shell.
// Adjust only verified overlays in the transient photo scene. Preserve all authored library meshes.
export function separatePrintLayers(root,T){
  root.updateMatrixWorld(true);
  const meshes=[];root.traverse(o=>{if(o.isMesh&&!o.isSkinnedMesh&&!o.morphTargetInfluences?.length)meshes.push(o);});
  const solids=meshes.filter(o=>o.material&&!Array.isArray(o.material)&&!o.material.map&&!o.material.transparent);
  if(!solids.length)return [];
  const owned=[],ray=new T.Raycaster(),a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3(),normal=new T.Vector3();
  const margin=.0002;
  for(const mesh of meshes){
    const g=mesh.geometry,pos=g?.attributes.position,n=g?.attributes.normal;
    const material=mesh.material;
    if(!material?.map||material.transparent||material.opacity<1||material.transmission>0||!pos||!n||!g.attributes.uv)continue;
    const size=g.index?.count||pos.count;
    function index(i){return g.index?g.index.getX(i):i;}
    function vertex(target,i){return target.fromBufferAttribute(pos,index(i)).applyMatrix4(mesh.matrixWorld);}
    const normalMatrix=mesh.normalMatrix.clone().getNormalMatrix(mesh.matrixWorld);
    let backed=true;
    for(const fraction of [.17,.51,.83]){
      const i=3*Math.floor(Math.floor(size/3)*fraction);
      vertex(a,i);vertex(b,i+1);vertex(c,i+2);
      const center=a.clone().add(b).add(c).multiplyScalar(1/3);
      normal.subVectors(b,a).cross(c.sub(a)).normalize();if(normal.lengthSq()<.5){backed=false;break;}
      ray.set(center.addScaledVector(normal,.0006),normal.clone().negate());ray.near=0;ray.far=.0012;
      const hit=ray.intersectObjects(solids,false)[0];
      if(!hit||hit.distance<.00045||!hit.face){backed=false;break;}
      const mateNormal=hit.face.normal.clone().applyNormalMatrix(hit.object.normalMatrix.clone().getNormalMatrix(hit.object.matrixWorld));
      if(Math.abs(mateNormal.dot(normal))<.97){backed=false;break;}
    }
    if(!backed)continue;
    const copy=g.clone(),out=copy.attributes.position;
    for(let i=0;i<pos.count;i++){
      a.fromBufferAttribute(pos,i).applyMatrix4(mesh.matrixWorld);
      normal.fromBufferAttribute(n,i).applyNormalMatrix(normalMatrix);
      const v=mesh.worldToLocal(a.addScaledVector(normal,margin));out.setXYZ(i,v.x,v.y,v.z);
    }
    out.needsUpdate=true;copy.computeBoundingBox();copy.computeBoundingSphere();mesh.geometry=copy;owned.push(copy);
  }
  return owned;
}

export async function tracePhoto(input,{samples,longEdge,preset,signal,progress}){
  const [T,P]=await Promise.all([import("./vendor/scene-gpu.js"),import("./vendor/scene-tracer.js")]);
  signal.throwIfAborted();
  const renderer=new T.WebGPURenderer({antialias:false,powerPreference:"high-performance"});
  const scene=new T.Scene(),camera=input.camera,owned=[];
  let tracer;
  try{
    await renderer.init();
    if(!renderer.backend.isWebGPUBackend)throw Error("当前浏览器未提供 WebGPU");
    signal.throwIfAborted();
    let lost=false;renderer.backend.device.lost.then(()=>{lost=true;});
    const ratio=camera.aspect;
    renderer.setSize(Math.max(1,Math.round(longEdge*Math.min(1,ratio))),Math.max(1,Math.round(longEdge/Math.max(1,ratio))),false);
    renderer.toneMapping=T.ACESFilmicToneMapping;
    scene.background=input.background;
    const bounds=new T.Box3();
    for(const obj of input.objects){scene.add(obj);owned.push(...separatePrintLayers(obj,T));bounds.expandByObject(obj);}
    if(bounds.isEmpty())throw Error("当前视图没有可拍摄的部件");
    const center=bounds.getCenter(new T.Vector3()),span=Math.max(.01,bounds.getSize(new T.Vector3()).length());
    const floor=input.floor || new T.Mesh(new T.PlaneGeometry(span*15,span*15),new P.MeshStandardMaterial({color:0x919598,roughness:.54,metalness:.12}));
    if(!input.floor){floor.rotation.x=-Math.PI/2;floor.position.set(center.x,bounds.min.y-span*.00015,center.z);owned.push(floor.geometry,floor.material);}
    scene.add(floor);
    const env=new P.DataTexture(new Uint16Array(16*8*4).fill(P.DataUtils.toHalfFloat((preset==="flat"?.65:.30)*(input.strength??1))),16,8,P.RGBAFormat,P.HalfFloatType);
    env.mapping=P.EquirectangularReflectionMapping;env.needsUpdate=true;scene.environment=env;owned.push(env);
    for(const [x,y,z,w,h,intensity] of [[-.4,.9,.65,.65,.25,17],[.65,.7,-.3,.3,.6,10],[-.6,.45,-.65,.5,.18,8]]){
      const light=new P.RectAreaLight(0xffffff,(preset==="flat"?intensity*.55:intensity)*(input.strength??1),w*span,h*span);
      light.position.set(x,preset==="side"?y*.5:y,z).multiplyScalar(span).add(center);light.lookAt(center);scene.add(light);
    }
    for(const light of input.lights||[]){scene.add(light);if(light.target)scene.add(light.target);}
    camera.updateProjectionMatrix();camera.updateMatrixWorld();scene.updateMatrixWorld(true);
    tracer=new P.WebGPUPathTracer(renderer);tracer.adaptiveFrameBudget=false;tracer.maxBounces=5;tracer.maxSamples=samples;tracer.renderDelay=0;
    tracer.addEventListener("progress",e=>progress(e.stage,e.progress));
    await tracer.setScene(scene,camera);
    while(!tracer.complete){
      signal.throwIfAborted();if(lost)throw Error("GPU 连接中断，请重新拍摄或选择快速照片");
      tracer.renderSample();
      await renderer.backend.device.queue.onSubmittedWorkDone();
      if(!tracer.complete)await new Promise(requestAnimationFrame);
    }
    signal.throwIfAborted();
    // WebGPU canvas textures expire at presentation. Draw the final accumulated frame and copy immediately.
    tracer.renderSample();
    const canvas=document.createElement("canvas");canvas.width=renderer.domElement.width;canvas.height=renderer.domElement.height;
    canvas.getContext("2d").drawImage(renderer.domElement,0,0);
    return await new Promise((ok,fail)=>canvas.toBlob(blob=>blob?ok(blob):fail(Error("未能生成照片")),"image/png"));
  }finally{tracer?.dispose();for(const resource of owned)resource.dispose();renderer.dispose();}
}