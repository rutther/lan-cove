const machineRoot = "../assetlibrary/demo/";
const mediaRoot = "media/";
const waterRoot = mediaRoot + "water-project/";

export function fileKind(name) {
  const ext = name.split(".").pop().toLowerCase();
  if (ext === "glb") return "model";
  if (["png", "jpg", "jpeg", "webp", "gif", "avif", "bmp", "svg"].includes(ext)) return "image";
  if (["mp4", "webm", "ogv", "mov"].includes(ext)) return "video";
  if (["mp3", "wav", "ogg", "m4a", "flac"].includes(ext)) return "audio";
  if (["txt", "md", "csv", "json", "js", "mjs", "py", "html", "css", "xml", "yaml", "yml", "srt"].includes(ext)) return "text";
  return "file";
}

export const kindNames = {model:"3D 模型", image:"图片", video:"视频", audio:"音频", text:"文本", file:"其他文件", empty:"暂无文件"};

function sampleFile(directory, name, bytes, label) {
  return {id:name, name, bytes, label, src:directory + name};
}

function machine(id, name, slug, modelBytes, imageBytes, description, order) {
  return {
    groupId:"mechanics", id, name, description, order,
    cover:machineRoot + slug + ".png", source:"软件自带示例",
    files:[
      sampleFile(machineRoot, slug + ".glb", modelBytes, "三维模型"),
      sampleFile(machineRoot, slug + ".png", imageBytes, "模型渲染图")
    ]
  };
}

const machines = [
  machine("roller", "滚筒输送机", "conveyor-2", 1447480, 414868, "16 根滚筒、侧梁、支脚和驱动装置组成的输送段。", 0),
  machine("actuator", "气动执行器", "cylinder", 980556, 409104, "可查看端盖、缸筒和伸出的活塞杆。", 1),
  machine("sensor", "光电传感器", "sensor", 395860, 367584, "带安装支架、接线口和两个光学窗口的设备模型。", 2)
];

function waterFiles() {
  return [
    sampleFile(waterRoot, "conveyor-v1.glb", 4206364, "输送机模型"),
    sampleFile(waterRoot, "bottle-v1.glb", 476360, "瓶体模型"),
    sampleFile(waterRoot, "buffer-motion.mjs", 2808, "挡停与放行动作脚本"),
    sampleFile(waterRoot, "conveyor-v1.blend", 280925, "Blender 源文件")
  ];
}

export async function starterAssets() {
  let hasLocalModels = false;
  try {
    const check = await fetch(waterRoot + "conveyor-v1.glb", {method:"HEAD"});
    hasLocalModels = check.ok && Number(check.headers.get("Content-Length")) === 4206364;
  } catch { /* The software's own model examples work without this local project. */ }
  const whole = sampleFile(mediaRoot, "assembly.jpg", 41987, "整机全景");
  const water = {
    groupId:"water", id:"buffer", name:"积放输送机", order:3, source:"本机水厂示教工程",
    description:"水厂输送线的整机、瓶体与出口挡停机构。", cover:whole.src,
    files:hasLocalModels ? [...waterFiles(), whole] : [whole]
  };
  return {groups:[{id:"mechanics",name:"机械部件"}, {id:"water",name:"水厂扩产"}], assets:[
    ...machines, water,
    {groupId:"water",id:"gate-photo",name:"出口挡杆近景",order:4,source:water.source,cover:"media/gate.jpg",
      description:"从整机上单独观察出口挡杆的位置。",files:[sampleFile(mediaRoot,"gate.jpg",77065,"挡杆局部图")]},
    {groupId:"water",id:"gate-film",name:"瓶流挡停与放行",order:5,source:water.source,cover:"media/held.jpg",
      description:"4 秒动作片段，挡杆打开后，积放的瓶子先后通过。",files:[sampleFile(mediaRoot,"outfeed.mp4",327334,"动作视频")]}
  ]};
}

export function legacyAssets(data) {
  if(data===undefined){
    try { data = JSON.parse(localStorage.getItem("asset-team.direction-demo.1")); } catch { return []; }
  }
  if (!Array.isArray(data?.groups)) return [];
  return data.groups.filter(g => g?.id && g?.name).map(g => ({
    group:{id:g.id, name:g.name},
    assets:(Array.isArray(g.packs) ? g.packs : []).filter(p => p?.id && p?.name).map(p => ({
      groupId:g.id, id:p.id, name:p.name, description:p.description || "", source:"此前登记",
      files:(Array.isArray(p.entries) ? p.entries : []).filter(f=>f?.file).map(f => ({id:f.id, name:f.file, label:f.label, bytes:f.bytes, sha256:f.sha256,
        node:f.kind === "节点", model:f.model, kind:f.kind, legacy:true})).filter(f => f.name)
    }))
  }));
}
