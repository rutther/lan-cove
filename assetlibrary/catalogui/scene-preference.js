const key="lancove.scene.raster";
export const backends={auto:"自动测速",gpu:"WebGPU",gl:"WebGL 2"};
export function defaultBackend(){
  try{const value=localStorage.getItem(key);if(Object.hasOwn(backends,value))return value;}catch{}
  return "auto";
}
export function saveBackend(value){
  if(!Object.hasOwn(backends,value))return;
  localStorage.setItem(key,value);
}
const form=document.querySelector("#raster-preference");
if(form){
  form.elements.backend.value=defaultBackend();
  form.onchange=()=>{
    try{saveBackend(form.elements.backend.value);document.querySelector("#pref-status").textContent="已保存，下次打开场景时生效。";}
    catch{document.querySelector("#pref-status").textContent="浏览器禁止保存偏好。";}
  };
}