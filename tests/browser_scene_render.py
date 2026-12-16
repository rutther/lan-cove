"""Exercise rendering caches, original picking and offline packaging with a disposable library."""
import argparse
import io
import logging
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from browser_scene_transfer import service, seed


CHECK = """async ({model,backend})=>{
  const check=(ok,msg)=>{if(!ok)throw Error(msg);};
  const {createSceneView}=await import("/library-ui/scene-viewport.js");
  const {openRaster}=await import("/library-ui/scene-renderer.js");
  const {previewLights,lampPosition}=await import("/library-ui/scene-lights.js");
  const engine=await openRaster(backend);
  check(engine.kind===backend,engine.notice||"wrong renderer");
  const {T}=engine;
  const items=Array.from({length:40},(_,i)=>({...model,id:"pump-"+i,
    position:[i%8,0,Math.floor(i/8)],rotation:[0,0,0],scale:[1,1,1]}));
  const workbench={previewLights,lampPosition,lightHandles:()=>({draw(){},dispose(){}})};
  const view=createSceneView(document.querySelector("main"),()=>{},()=>{},undefined,
    {...engine,workbench,deferFirstFrame:true});
  try{
    await view.populate(items,(_,err)=>{throw err;});
    view.fit();view.shadows(true);
    await view.presentFirstFrame(()=>{});
    const {scene}=view.tourMapSource();
    const key=scene.children.find(o=>o.isDirectionalLight);
    const content=scene.children.find(o=>o.children[0]?.userData?.instance==="pump-0");
    const batches=()=>scene.children.filter(o=>o.isInstancedMesh);
    const count=()=>batches().reduce((n,b)=>n+b.count,0);
    const n=count();
    check(n>=40,"no instancing");
    const state=view.cameraState();
    // WebGPU advances its shadow frame id once per browser animation frame.
    const draw=async()=>{
      await new Promise(requestAnimationFrame);
      view.movieFrame(state,{drawImage(){}});
    };
    // The old pivot lies 1 mm ahead, but the visible device is 8 m away.
    const face=new T.Mesh(new T.PlaneGeometry(4,4),new T.MeshLambertMaterial());
    face.position.set(15,2,10);content.add(face);content.updateMatrixWorld(true);
    view.restoreCamera({position:[15,2,18],target:[15,2,17.999]});
    const canvas=view.tourMapSource().renderer.domElement,rect=canvas.getBoundingClientRect();
    const wheel=(deltaY,buttons=0)=>canvas.dispatchEvent(new WheelEvent("wheel",{
      deltaY,buttons,bubbles:true,cancelable:true,clientX:rect.left+rect.width/2,clientY:rect.top+rect.height/2}));
    wheel(-100);
    check(view.cameraState().position[2]<17,"stuck at empty pivot "+JSON.stringify(view.cameraState()));
    for(let i=0;i<60;i++)wheel(-100);
    const gap=view.cameraState().position[2]-10;
    check(gap>.014 && gap<.016,"surface clearance "+gap);
    wheel(100);check(view.cameraState().position[2]>10+gap,"cannot back out");
    wheel(-100,2);check(view.cameraState().position[2]<10,"cannot pass enclosure");
    content.remove(face);face.geometry.dispose();face.material.dispose();
    view.restoreCamera(state);
    await view.startMovie(768,432);
    let refreshed=0;
    const original=key.shadow.updateMatrices;
    key.shadow.updateMatrices=function(...args){refreshed++;return original.apply(this,args);};
    await draw();await draw();check(refreshed===0,"static shadow updated");
    const mesh=content.children[0].getObjectByProperty("isMesh",true);
    check(!mesh.visible,"original mesh drawn twice");
    const pos=mesh.geometry.attributes.position;
    const idx=mesh.geometry.index;
    const vert=i=>new T.Vector3().fromBufferAttribute(pos,idx?idx.getX(i):i).applyMatrix4(mesh.matrixWorld);
    const a=vert(0),b=vert(1),c=vert(2);
    const normal=b.clone().sub(a).cross(c.clone().sub(a)).normalize();
    const target=a.add(b).add(c).multiplyScalar(1/3);
    const ray=new T.Raycaster(target.addScaledVector(normal,.01),normal.negate());
    check(ray.intersectObject(content.children[0],true).some(h=>h.object===mesh),"instance picking lost");
    view.show(items[0].id,false);await draw();await draw();
    check(count()===n-n/40 && refreshed===1,"hide "+[count(),n,refreshed,key.shadow.needsUpdate]);
    const cover=await view.cover();
    check(cover.size>500,"missing cover");
    await draw();check(count()===n-n/40,"cover did not restore visibility");
    view.show(items[0].id,true);await draw();
    const prev=refreshed;
    view.apply({...items[0],position:[100,0,0]});await draw();await draw();
    check(refreshed===prev+1 && batches().some(o=>o.boundingSphere.center.x>25),"move");
    view.apply(items[0]);await draw();
    check(batches().every(o=>o.boundingSphere.center.x<25),"restore position");
    view.remove(items[0].id);await draw();
    check(count()===n-n/40,"remove");
    await view.add(items[0]);await draw();
    check(count()===n && view.photoInput().objects.length===40,"add or photo source");
    view.addLamp("spot");view.lamps.edit({shadow:true});await view.readySurfaces();await draw();
    const spot=scene.getObjectsByProperty("isSpotLight",true).find(o=>o.castShadow);
    check(spot && !spot.shadow.autoUpdate,"spotlight");
    view.lamps.toggle(view.lamps.active.id);
    check(!spot.castShadow && !spot.intensity,"disabled spotlight still casts shadows");
    view.lamps.toggle(view.lamps.active.id);
    check(spot.castShadow && spot.shadow.needsUpdate,"spotlight restore");
    await view.readySurfaces();await draw();
    // Simulate a small valve behind a cover. Focusing should move the camera,
    // keep the cover visible, and leave the angle alone when nothing blocks it.
    const part=content.children.find(o=>o.userData.instance==="pump-0");
    const center=new T.Vector3(40,5,40);
    part.position.copy(center);
    part.scale.setScalar(.0001);
    const disk=new T.Mesh(new T.PlaneGeometry(1000,1000),new T.MeshLambertMaterial({side:2}));
    part.add(disk);
    const shield=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshLambertMaterial());
    shield.position.copy(center);shield.position.z+=.12;
    content.add(shield);
    content.updateMatrixWorld(true);
    view.select("pump-0",null);
    const approach={target:center.toArray(),position:[40,5,43]};
    view.restoreCamera(approach);
    view.focusSelected();
    let pose=view.cameraState();
    check(pose.position[2]<center.z && shield.visible,"part still behind enclosure");
    shield.rotation.y=Math.PI;
    shield.updateMatrixWorld(true);
    view.restoreCamera(approach);
    view.focusSelected();
    check(view.cameraState().position[2]<center.z,"camera inside the shell");
    content.remove(shield);
    view.restoreCamera(approach);
    view.focusSelected();
    pose=view.cameraState();
    check(pose.position[2]>center.z && Math.abs(pose.position[0]-center.x)<.001,"clear view rotated");
    part.remove(disk);
    disk.geometry.dispose();disk.material.dispose();shield.geometry.dispose();shield.material.dispose();
    return {backend,n,refreshed};
  }finally{await view.dispose();}
}"""


def run(args):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with TemporaryDirectory() as tmp, ExitStack() as stack, sync_playwright() as pw:
        root = Path(tmp)
        app, url = service(root/"test", stack)
        _, _, scene, _, manifest = seed(app)
        browser = pw.chromium.launch(executable_path=args.chrome, args=["--enable-gpu"])
        errors = []
        page = browser.new_page()
        page.on("pageerror", lambda e: (print(str(e)),errors.append(str(e))))
        page.on("console", lambda m: errors.append((m.location,m.text[:300])) if m.type == "error" else None)
        page.route(url+"/check",lambda route: route.fulfill(content_type="text/html",body=
            '<!doctype html><link rel="icon" href="data:,"><main style="width:768px;height:432px"></main>'))
        page.goto(url+"/check")
        for engine in args.engines.split(","):
            print(page.evaluate(CHECK, dict(model=manifest["instances"][0], backend=engine)))
        with app.test_client().get("/api/v1/versions/"+scene["version"]+"/scene-package") as res:
            assert res.status_code == 200
            with ZipFile(io.BytesIO(res.data)) as package:
                package.extractall(root/"offline")
        page.goto((root/"offline/打开场景.html").as_uri())
        page.locator("#choose input").set_input_files(root/"offline/models")
        expect(page.get_by_role("status")).to_contain_text("2 / 2")
        page.evaluate("() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        assert not errors, errors
        print("PASS offline scene package")
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chrome")
    parser.add_argument("--engines", default="gl")
    run(parser.parse_args())
