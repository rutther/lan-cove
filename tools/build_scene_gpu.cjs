/* npm install --prefix build/scene-gpu-toolchain three@0.187.0 three-gpu-pathtracer@0.0.30 three-mesh-bvh@0.10.0
   npm install --prefix build/scene-toolchain esbuild@0.27.4
   node tools/build_scene_gpu.cjs */
const fs = require("node:fs");
const path = require("node:path");
const esbuild = require(path.resolve("build/scene-toolchain/node_modules/esbuild"));
const base = path.resolve("build/scene-gpu-toolchain");
const output = path.resolve("assetlibrary/catalogui/vendor");
const entries = {
  "scene-gpu": [
    'export {WebGPURenderer,PMREMGenerator,RectAreaLightNode,BoxHelper,InstancedMesh,Plane,LineSegments,LineDashedMaterial,RectAreaLight,SpotLight,PointLight,CanvasTexture,SRGBColorSpace,RepeatWrapping,MeshStandardMaterial,Mesh,PlaneGeometry,ShadowMaterial,PCFShadowMap,Line,LineBasicMaterial,ACESFilmicToneMapping,Scene,Group,Box3,BufferGeometry,Float32BufferAttribute,MeshLambertMaterial,Vector2,Vector3,PerspectiveCamera,Color,HemisphereLight,DirectionalLight,GridHelper,Raycaster,LoadingManager,MathUtils} from "three/webgpu";',
    'export {RectAreaLightTexturesLib} from "three/addons/lights/RectAreaLightTexturesLib.js";',
    'export {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";',
    'export {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";',
    'export {OrbitControls} from "three/addons/controls/OrbitControls.js";',
    'export {TransformControls} from "three/addons/controls/TransformControls.js";',
    'export {clone} from "three/addons/utils/SkeletonUtils.js";'
  ],
  "scene-tracer": [
    'export {WebGPUPathTracer} from "three-gpu-pathtracer/webgpu";',
    'export {MeshStandardMaterial,RectAreaLight,DataTexture,RGBAFormat,HalfFloatType,DataUtils,EquirectangularReflectionMapping} from "three/webgpu";'
  ]
};
for (const [name, lines] of Object.entries(entries)) fs.writeFileSync(path.join(base,name+".js"),lines.join("\n"));
esbuild.buildSync({entryPoints:Object.keys(entries).map(k=>path.join(base,k+".js")),
  splitting:true,chunkNames:"scene-shared-[hash]",bundle:true,minify:true,format:"esm",target:"es2021",outdir:output,legalComments:"inline"});
for (const name of ["three","three-gpu-pathtracer","three-mesh-bvh"]) {
  const license = fs.readdirSync(path.join(base,"node_modules",name)).find(file=>/^license(\.|$)/i.test(file));
  fs.copyFileSync(path.join(base,"node_modules",name,license),path.join(output,name+".LICENSE"));
}