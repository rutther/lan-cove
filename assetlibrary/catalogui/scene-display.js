import {backends,defaultBackend,saveBackend} from "./scene-preference.js";
import {inspectEngines,cachedBenchmark} from "./scene-renderer.js";
const form=document.querySelector("#raster-preference");
const feedback=document.querySelector("#pref-status");
const test=document.querySelector("#test-raster");
const output=document.querySelector("#raster-result");
form.elements.backend.value=defaultBackend();
form.onchange=()=>{
  try{saveBackend(form.elements.backend.value);feedback.textContent="已保存，下次打开场景时生效。";}
  catch{feedback.textContent="浏览器禁止保存偏好。";}
};
async function inspect(measure){
  test.disabled=true;
  output.textContent=measure?"正在运行测试场景…":"正在检测本设备…";
  try{
    const {results,preferred}=await inspectEngines(measure);
    const rows=document.querySelector("#raster-results");
    rows.replaceChildren();
    for(const {kind,ms,error} of results){
      const name=document.createElement("dt"),value=document.createElement("dd");
      name.textContent=backends[kind];
      if(error)value.textContent=error;
      else if(ms!==null)value.textContent=ms.toFixed(2)+" ms / frame";
      else value.textContent="此设备可用";
      rows.append(name,value);form.querySelector('[value="'+kind+'"]').disabled=!!error;
    }
    if(!preferred)output.textContent="此浏览器没有可用的三维渲染引擎";
    else {
      const available=results.filter(r=>!r.error);
      const choice=measure || available.length===1 ? preferred : cachedBenchmark();
      output.textContent=choice ? "自动模式推荐 "+backends[choice] : "尚无有效测速结果。自动模式将在打开场景时测速。";
    }
  }catch(error){output.textContent=error.message;}
  finally{test.disabled=false;}
}
test.onclick=()=>inspect(true);
inspect(false);

