import * as T from "./vendor/scene-three.min.js";
import {createSceneView} from "./scene-viewport.js";

export function createView(host,onSelect,onTransform,fileUrl){
  return createSceneView(host,onSelect,onTransform,fileUrl,{T,kind:"gl"});
}
