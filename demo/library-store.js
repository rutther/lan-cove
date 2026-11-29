import {starterAssets, legacyAssets} from "./library-data.js";

function result(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

function done(tx) {
  return new Promise((resolve, reject) => {
    tx.oncomplete = resolve;
    tx.onabort = () => reject(tx.error || new Error("保存中断，请再试一次。"));
    tx.onerror = () => {}; // The abort event supplies the final transaction error.
  });
}

let db;
async function write(stores, mutate) {
  const tx = db.transaction(stores, "readwrite");
  const end = done(tx);
  try {
    const value = await mutate(tx);
    await end;
    return value;
  } catch (err) {
    try { tx.abort(); } catch {}
    await end.catch(() => {});
    throw err;
  }
}

export async function openLibrary() {
  const request = indexedDB.open("asset-team.library", 1);
  request.onupgradeneeded = () => {
    const conn = request.result;
    conn.createObjectStore("groups", {keyPath:"id"});
    conn.createObjectStore("assets", {keyPath:["groupId","id"]});
    conn.createObjectStore("blobs");
    conn.createObjectStore("settings");
  };
  db = await result(request);
  db.onversionchange = () => db.close();
  const alreadySeeded = await result(db.transaction("settings").objectStore("settings").get("examples-1"));
  const seeds = alreadySeeded ? null : await starterAssets();
  const previous = legacyAssets();
  await write(["groups","assets","settings"], async tx => {
    const gs = tx.objectStore("groups"), assets = tx.objectStore("assets"), settings = tx.objectStore("settings");
    if (seeds && !await result(settings.get("examples-1"))) {
      for (const group of seeds.groups) gs.put(group);
      for (const asset of seeds.assets) assets.put(asset);
      settings.put(true, "examples-1");
    }
    for (const item of previous) {
      if (!await result(gs.getKey(item.group.id))) gs.put(item.group);
      for (const asset of item.assets) {
        if (!await result(assets.getKey([asset.groupId,asset.id]))) assets.put(asset);
      }
    }
  });
}

export async function inventory() {
  const tx = db.transaction(["groups","assets"]);
  const [groups,assets] = await Promise.all([result(tx.objectStore("groups").getAll()), result(tx.objectStore("assets").getAll())]);
  assets.sort((a,b) => (b.changed || 0) - (a.changed || 0) || (a.order ?? 100) - (b.order ?? 100) || a.name.localeCompare(b.name,"zh-CN"));
  groups.sort((a,b) => a.name.localeCompare(b.name,"zh-CN"));
  return {groups,assets};
}

export const readBlob = key => result(db.transaction("blobs").objectStore("blobs").get(key));
const uid = () => crypto.randomUUID();

export function createGroup(value) {
  const name = value.trim();
  if (!name) throw new Error("请填写资产组名称。");
  return write(["groups"], async tx => {
    const gs = tx.objectStore("groups");
    const groups = await result(gs.getAll());
    if (groups.some(g => g.name.trim().toLocaleLowerCase() === name.toLocaleLowerCase())) throw new Error("已有同名资产组，请换一个名称。");
    const id = uid();
    gs.add({id,name});
    return id;
  });
}

function addFiles(tx, asset, files) {
  for (const file of files) {
    const key = uid();
    tx.objectStore("blobs").add(file, key);
    asset.files.push({id:key, blobKey:key, name:file.name, bytes:file.size, type:file.type});
  }
}

export function createAsset(groupId, value, description, files) {
  const name = value.trim();
  if (!name) throw new Error("请填写资产名称。");
  return write(["groups","assets","blobs"], async tx => {
    if (!await result(tx.objectStore("groups").getKey(groupId))) throw new Error("请选择已有的资产组。");
    const asset = {id:uid(), groupId, name, description:description.trim(), files:[], source:"本机创建", changed:Date.now()};
    addFiles(tx, asset, files);
    tx.objectStore("assets").add(asset);
    return asset;
  });
}

export function editAsset(groupId, id, update) {
  return write(["assets","blobs"], async tx => {
    const store = tx.objectStore("assets");
    const asset = await result(store.get([groupId,id]));
    if (!asset) throw new Error("未找到这件资产。");
    if (update.poster) {
      if (!asset.posterKey) {
        asset.posterKey = uid();
        tx.objectStore("blobs").add(update.poster,asset.posterKey);
        store.put(asset);
      }
      return asset;
    }
    if (update.name !== undefined) {
      if (!update.name.trim()) throw new Error("请填写资产名称。");
      asset.name = update.name.trim();
      asset.description = update.description.trim();
    }
    if (update.files) addFiles(tx, asset, update.files);
    if (update.associate) {
      const item = asset.files.find(f => f.id === update.associate.id);
      if (!item?.legacy) throw new Error("这份文件已经关联，请重新打开资产。");
      const key = uid();
      tx.objectStore("blobs").add(update.associate.file,key);
      Object.assign(item,{blobKey:key,bytes:update.associate.file.size,type:update.associate.file.type,legacy:false});
    }
    asset.changed = Date.now();
    store.put(asset);
    return asset;
  });
}
