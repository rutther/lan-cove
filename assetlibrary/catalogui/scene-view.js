import * as T from "./vendor/scene-three.min.js";

export function createView(host, onSelect, onTransform) {
  const scene = new T.Scene();
  const dark = document.documentElement.dataset.scheme === "dark";
  scene.background = new T.Color(dark ? 0x191919 : 0xf1f2f3);
  const camera = new T.PerspectiveCamera(40, 1, 0.002, 10000);
  camera.position.set(5, 4, 6);
  const renderer = new T.WebGLRenderer({antialias:true, alpha:false});
  const studio = new T.RoomEnvironment();
  const pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(studio, 0.04).texture;
  scene.environmentIntensity = 0.85;
  studio.dispose();
  pmrem.dispose();
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  host.append(renderer.domElement);
  const orbit = new T.OrbitControls(camera, renderer.domElement);
  const transform = new T.TransformControls(camera, renderer.domElement);
  const handles = transform.getHelper();
  scene.add(handles, new T.HemisphereLight(0xffffff, 0x9999a5, 2.1));
  const key = new T.DirectionalLight(0xfff4df, 2.6);
  key.position.set(4, 8, 5);
  scene.add(key);
  const grid = new T.GridHelper(20, 40, 0x858c92, dark ? 0x393939 : 0xd1d4d7);
  scene.add(grid);
  const content = new T.Group();
  scene.add(content);
  const byId = new Map(), sources = new Map();
  const manager = new T.LoadingManager();
  manager.setURLModifier(uri => {
    if (/^(blob:|data:)/.test(uri)) return uri;
    throw Error("此模型依赖外部文件，请导出内嵌资源的 GLB。");
  });
  const loader = new T.GLTFLoader(manager);
  const ray = new T.Raycaster();
  const render = () => renderer.render(scene, camera);
  const resize = new ResizeObserver(() => {
    if (!host.clientWidth || !host.clientHeight) return;
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    render();
  });
  resize.observe(host);
  orbit.addEventListener("change", render);
  transform.addEventListener("change", render);
  let gizmoDrag = false, start;
  transform.addEventListener("dragging-changed", e => {
    orbit.enabled = !e.value;
    if (e.value) gizmoDrag = true;
  });
  transform.addEventListener("objectChange", () => {
    const obj = transform.object;
    onTransform(obj.userData.instance, {
      position:obj.position.toArray(), rotation:[obj.rotation.x,obj.rotation.y,obj.rotation.z].map(T.MathUtils.radToDeg),
      scale:obj.scale.toArray()
    });
  });
  const canvas = renderer.domElement;
  canvas.addEventListener("pointerdown", e => {gizmoDrag=false;start=[e.clientX,e.clientY];}, true);
  canvas.addEventListener("pointerup", e => {
    if (!start || gizmoDrag || e.button!==0 || Math.hypot(e.clientX-start[0],e.clientY-start[1])>4) return;
    const box = canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-box.left)/box.width-1,1-2*(e.clientY-box.top)/box.height), camera);
    let obj=ray.intersectObjects(content.children,true)[0]?.object;
    while(obj && obj.parent!==content) obj=obj.parent;
    if(obj) onSelect(obj.userData.instance);
  });
  function apply(item) {
    const obj=byId.get(item.id);
    obj.position.fromArray(item.position);
    obj.rotation.set(...item.rotation.map(T.MathUtils.degToRad));
    obj.scale.fromArray(item.scale);
    render();
  }
  return {
    async add(item) {
      const url="/api/v1/versions/"+encodeURIComponent(item.version)+"/files/"+item.ordinal+"?inline=1";
      if(!sources.has(url)) sources.set(url,(async()=>{
        const response=await fetch(url);
        if(!response.ok) throw Error("无法读取模型文件（"+response.status+"）");
        const parsed=await loader.parseAsync(await response.arrayBuffer(),"");
        return parsed.scene;
      })().catch(e=>{sources.delete(url);throw e;}));
      const source=await sources.get(url);
      const obj=new T.Group();
      obj.userData.instance=item.id;
      obj.add(T.clone(source));
      content.add(obj);
      byId.set(item.id,obj);
      apply(item);
    },
    apply,
    select(id){transform.detach();if(byId.has(id)) transform.attach(byId.get(id));render();},
    mode(value){transform.setMode(value);},
    remove(id){transform.detach();content.remove(byId.get(id));byId.delete(id);render();},
    fit(){
      const box=new T.Box3().setFromObject(content);
      if(box.isEmpty()) return;
      const center=box.getCenter(new T.Vector3());
      const size=Math.max(box.getSize(new T.Vector3()).length(),0.01);
      const distance=size*1.65/Math.min(1,camera.aspect);
      camera.position.copy(center).addScaledVector(new T.Vector3(1,.75,1.25).normalize(),distance);
      orbit.target.copy(center);
      camera.near=distance/2000;camera.far=distance*300;
      camera.updateProjectionMatrix();orbit.update();render();
    },
    async cover(){
      const visible=handles.visible;
      handles.visible=false;
      render();
      const image=document.createElement("canvas");
      image.width=Math.min(canvas.width,900);image.height=Math.max(1,Math.round(canvas.height*image.width/canvas.width));
      image.getContext("2d").drawImage(canvas,0,0,image.width,image.height);
      handles.visible=visible;render();
      return new Promise(resolve=>image.toBlob(resolve,"image/png"));
    }
  };
}
