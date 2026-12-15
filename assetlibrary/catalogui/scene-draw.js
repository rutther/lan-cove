// WebGL draws the opaque scene twice when a physical material transmits light.
// The linear background and the displayed frame have different program keys.
// Keep their bindings separate. Only the loader's immutable opaque surfaces
// participate, never the floor, decals, custom shaders or shadow materials.
function transmissionMaterials(renderer, scene) {
  const eligible = new WeakSet(), copies = new Map();
  const direct = renderer.renderBufferDirect;
  function release({target}) {
    target.removeEventListener("dispose", release);
    copies.get(target).material.dispose();
    copies.delete(target);
  }
  function linear(source) {
    let entry = copies.get(source);
    if (!entry) {
      entry = {material:source.clone(), version:source.version};
      copies.set(source, entry);
      source.addEventListener("dispose", release);
    } else if (entry.version !== source.version) {
      entry.material.copy(source);
      entry.material.needsUpdate = true;
      entry.version = source.version;
    }
    return entry.material;
  }
  // This viewport only draws its own scene to a mipmapped 2D target
  // for transmission. PMREM, shadow and screen draws retain their originals.
  renderer.renderBufferDirect = function(camera, world, geometry, material, object, group) {
    const target = this.getRenderTarget();
    if (world === scene && target?.texture.generateMipmaps && !target.isWebGLCubeRenderTarget &&
        eligible.has(material) && !material.transparent && !material.transmission) {
      material = linear(material);
    }
    return direct.call(this,camera,world,geometry,material,object,group);
  };
  return {
    register(root) {
      root.traverse(o => {
        if (!o.isMesh) return;
        for (const m of [].concat(o.material)) {
          if (m.isMeshStandardMaterial && !m.isShaderMaterial && !m.transparent && !m.transmission) eligible.add(m);
        }
      });
    },
    dispose() {
      renderer.renderBufferDirect = direct;
      for (const target of copies.keys()) release({target});
    }
  };
}

// Instance shaders require a non-reflected orthogonal basis. Fall back to
// the source mesh for shear (e.g. a rotated child under nonuniform scale).
function canInstance(matrix) {
  if (!(matrix.determinant() > 0)) return false;
  const e = matrix.elements;
  const dot = (a,b) => e[a]*e[b]+e[a+1]*e[b+1]+e[a+2]*e[b+2];
  const orthogonal = (a,b) => Math.abs(dot(a,b)) <= 1e-6*Math.sqrt(dot(a,a)*dot(b,b));
  return orthogonal(0,4) && orthogonal(4,8) && orthogonal(0,8);
}

// Keep nearby repeats together so an interior camera need not draw a whole
// warehouse of identical units when only one bay is in view.
function partition(items, emit) {
  if (items.length <= 16) return emit(items);
  const span = [12,13,14].map(i => {
    let lo=Infinity, hi=-Infinity;
    for (const {mesh} of items) {
      const v=mesh.matrixWorld.elements[i];
      lo=Math.min(lo,v); hi=Math.max(hi,v);
    }
    return hi-lo;
  });
  const axis = 12 + span.indexOf(Math.max(...span));
  items.sort((a,b) => a.mesh.matrixWorld.elements[axis]-b.mesh.matrixWorld.elements[axis]);
  const mid = Math.floor(items.length/2);
  partition(items.slice(0,mid),emit);
  partition(items.slice(mid),emit);
}

export function sceneDraw(T, renderer, scene, content) {
  const transmission = renderer.isWebGLRenderer ? transmissionMaterials(renderer,scene) : null;
  const batches = [];
  let changed = true;

  function clear() {
    for (const {batch,items} of batches) {
      for (const {mesh} of items) mesh.visible=true;
      scene.remove(batch);
      batch.dispose();
    }
    batches.length=0;
  }
  function create(items) {
    const {mesh} = items[0];
    const batch = new T.InstancedMesh(mesh.geometry,mesh.material,items.length);
    batch.renderOrder=mesh.renderOrder;
    batch.layers.mask=mesh.layers.mask;
    batch.frustumCulled=mesh.frustumCulled;
    scene.add(batch);
    batches.push({batch,items});
  }
  function rebuild() {
    clear();
    changed=false;
    const groups=new Map();
    let saved=0;
    for (const root of content.children) {
      // The first child is the GLB. Per-instance marks are a separate layer.
      root.children[0].traverseVisible(mesh => {
        const m=mesh.material;
        if (!mesh.isMesh || mesh.isSkinnedMesh || mesh.isInstancedMesh || mesh.morphTargetInfluences ||
            !m.isMeshStandardMaterial || m.transparent || m.transmission || m.alphaTest || !m.visible) return;
        const key=[mesh.geometry.id,m.id,mesh.layers.mask,mesh.renderOrder,mesh.frustumCulled].join("/");
        let list=groups.get(key);
        if (!list) groups.set(key,list=[]);
        if (list.length) saved++;
        list.push({root,mesh});
      });
    }
    // Avoid instance buffers and extra programs for tiny savings.
    if (saved < 32) return;
    for (const items of groups.values()) if (items.length>1) partition(items,create);
  }
  function sync() {
    if (!changed && !batches.length) return;
    content.updateMatrixWorld(true);
    if (changed) rebuild();
    for (const {batch,items} of batches) {
      let count=0;
      for (const {root,mesh} of items) {
        // Three raycasts the original hierarchy regardless of draw visibility.
        // This keeps the original id, local hit point, bounds and decal target.
        mesh.visible=!canInstance(mesh.matrixWorld);
        if (root.visible && !mesh.visible) batch.setMatrixAt(count++,mesh.matrixWorld);
      }
      batch.visible=count>0;
      batch.count=count;
      batch.castShadow=items[0].mesh.castShadow;
      batch.receiveShadow=items[0].mesh.receiveShadow;
      if (count) {
        batch.instanceMatrix.needsUpdate=true;
        batch.computeBoundingSphere();
      }
    }
  }
  return {
    sync,
    register(root) { transmission?.register(root); },
    topologyChanged() { changed=true; },
    dispose() { clear(); transmission?.dispose(); }
  };
}
