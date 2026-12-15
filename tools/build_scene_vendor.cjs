/* From the project root:
   npm install --prefix build/scene-toolchain three@0.180.0 esbuild@0.27.4
   node tools/build_scene_vendor.cjs */
const fs = require("node:fs");
const path = require("node:path");
const modules = path.resolve("build/scene-toolchain/node_modules");
const esbuild = require(path.join(modules, "esbuild"));
const vendor = path.resolve("assetlibrary/catalogui/vendor");
esbuild.buildSync({
  stdin: {resolveDir: path.dirname(modules), contents: [
    'export {BoxHelper,InstancedMesh,Plane,LineSegments,LineDashedMaterial,RectAreaLight,SpotLight,PointLight,CanvasTexture,SRGBColorSpace,RepeatWrapping,MeshStandardMaterial,Mesh,PlaneGeometry,ShadowMaterial,PCFSoftShadowMap,Line,LineBasicMaterial,ACESFilmicToneMapping,Scene,Group,Box3,BufferGeometry,Float32BufferAttribute,MeshLambertMaterial,Vector2,Vector3,PerspectiveCamera,WebGLRenderer,PMREMGenerator,Color,HemisphereLight,DirectionalLight,GridHelper,Raycaster,LoadingManager,MathUtils} from "three";',
    'export {RectAreaLightUniformsLib} from "three/addons/lights/RectAreaLightUniformsLib.js";',
    'export {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";',
    'export {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";',
    'export {OrbitControls} from "three/addons/controls/OrbitControls.js";',
    'export {TransformControls} from "three/addons/controls/TransformControls.js";',
    'export {clone} from "three/addons/utils/SkeletonUtils.js";'
  ].join("\n")},
  bundle: true, minify: true, format: "esm", target:"es2021", legalComments:"inline",
  outfile: path.join(vendor, "scene-three.min.js")
});
fs.copyFileSync(path.join(modules, "three/LICENSE"), path.join(vendor, "scene-three.LICENSE"));
