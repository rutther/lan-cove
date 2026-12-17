import {backends} from "./scene-preference.js";
const cacheKey="lancove.raster-benchmark.2";

async function start(kind){
  const gpu=kind==="gpu";
  if(gpu&&(!isSecureContext||!navigator.gpu))throw Error("此页面无法使用 WebGPU，请通过本机或受信任的 HTTPS 访问");
  const T=await (gpu?import("./vendor/scene-gpu.js"):import("./vendor/scene-three.min.js"));
  // Close camera work and sub-millimetre print layers share the same factory-scale view.
  const options={antialias:true,alpha:false,logarithmicDepthBuffer:true,powerPreference:"high-performance"};
  const renderer=gpu?new T.WebGPURenderer(options):new T.WebGLRenderer(options);
  try{
    if(gpu){
      await renderer.init();
      if(!renderer.backend.isWebGPUBackend)throw Error("浏览器未能初始化 WebGPU 设备");
    }
    return {T,renderer,kind};
  }catch(error){release(renderer);throw error;}
}
function release(r){
  try{if(r.isWebGLRenderer)r.forceContextLoss();r.dispose();}catch{}
}
// Compare warmed, completed batches at the same resolution. Do not benchmark the display refresh rate.
async function score({T,renderer:r,kind}){
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,1.5,.1,50);
  const geometry=new T.PlaneGeometry(.65,.65,12,12),material=new T.MeshLambertMaterial({color:0x6395ab});
  for(let i=0;i<36;i++){const mesh=new T.Mesh(geometry,material);mesh.position.set(i%6-2.5,Math.floor(i/6)-2.5,0);scene.add(mesh);}
  scene.add(new T.HemisphereLight(0xffffff,0x505060,1.3));camera.position.z=8;
  r.setSize(480,320,false);
  const pixel=new Uint8Array(4);
  async function flush(){
    if(kind==="gpu")await r.backend.device.queue.onSubmittedWorkDone();
    else{const gl=r.getContext();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);}
  }
  try{
    await r.compileAsync(scene,camera);
    const times=[];
    for(let batch=0;batch<4;batch++){
      const start=performance.now();
      for(let i=0;i<12;i++){scene.rotation.y=i*.02;r.render(scene,camera);}
      await flush();if(batch)times.push((performance.now()-start)/12);
    }
    return times.sort((a,b)=>a-b)[1];
  }finally{geometry.dispose();material.dispose();}
}
export function cachedBenchmark(){
  try{
    const saved=JSON.parse(localStorage.getItem(cacheKey));
    if(saved && ["gl","gpu"].includes(saved.kind) && saved.agent===navigator.userAgent &&
       Date.now()-saved.time<604800000)return saved.kind;
  }catch{}
  return null;
}
async function automatic(){
  if(!isSecureContext||!navigator.gpu)return start("gl");
  const cached=cachedBenchmark();
  if(cached)try{return await start(cached);}catch{}
  const {best}=await compareEngines(true);
  if(!best)throw Error("此浏览器没有可用的三维渲染引擎");
  return best;
}
async function compareEngines(measure){
  const candidates=[],results=[];
  for(const kind of ["gpu","gl"]){
    let entry;
    try{
      entry=await start(kind);
      const ms=measure?await score(entry):null;
      candidates.push({...entry,ms});results.push({kind,ms});
    }catch(error){
      if(entry)release(entry.renderer);
      results.push({kind,error:error.message || "引擎初始化失败"});
    }
  }
  if(measure)candidates.sort((a,b)=>a.ms-b.ms);
  for(const other of candidates.slice(1))release(other.renderer);
  const best=candidates[0];
  if(measure && candidates.length===2){
    try{localStorage.setItem(cacheKey,JSON.stringify({kind:best.kind,time:Date.now(),agent:navigator.userAgent}));}catch{}
  }
  return {best,results};
}
export async function inspectEngines(measure=false){
  const {best,results}=await compareEngines(measure);
  if(best)release(best.renderer);
  return {preferred:best?.kind,results};
}
export async function openRaster(preference){
  if(preference==="auto")return automatic();
  try{return await start(preference);}
  catch(error){
    const other=preference==="gpu"?"gl":"gpu";
    const result=await start(other);
    result.notice=backends[preference]+" 不可用，已使用 "+backends[other];return result;
  }
}
