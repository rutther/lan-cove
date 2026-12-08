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
