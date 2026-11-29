"use strict";
const media={
  assembly:"media/assembly.jpg",gate:"media/gate.jpg",held:"media/held.jpg",released:"media/released.jpg",clip:"media/outfeed.mp4",
  prior:"../docs/product/方向讨论-01/现有试制界面.png",a:"../docs/product/方向讨论-01/按专题管资产.png",
  b:"../docs/product/方向讨论-01/按作品配资产.png",c:"../docs/product/方向讨论-01/按人员管交接.png"
};
const samplePack={
 id:"buffer",name:"积放输送机",description:"整机、瓶体和出口挡杆配合，演示生产线中瓶子的积放与放行。",
 revision:"v1",origin:"本机水厂扩产示教工程",picture:"assembly",
 entries:[
  {id:"machine",label:"整机模型",file:"conveyor-v1.glb",kind:"GLB",bytes:4206364,sha256:"3018d2f3e29df1dabf1007f5959b856c5bec4da7624d54db3d5f6c01d60ec8e3"},
  {id:"bottle",label:"瓶体模型",file:"bottle-v1.glb",kind:"GLB",bytes:476360,sha256:"1c4be2f08c02ebdb7fcafa7bd7b0626988de8be61c3f79122c399edc4e815b43"},
  {id:"motion",label:"挡停与放行动作",file:"buffer-motion.mjs",kind:"JS",bytes:2808,sha256:"5ceb799cad8c0c86fa94ce665d80c776e8c1d0909e8063e270e74a4fa9c711a0"},
  {id:"gate",label:"出口挡杆映射",file:"Stop_Pivot",kind:"节点",model:"machine"},
  {id:"master",label:"可编辑母版",file:"conveyor-v1.blend",kind:"BLEND",bytes:280925,sha256:"204c2fba351c4d720cddba046e69db45eaf5f944ee0d08155b9714bdec6c6bc6"}
 ]
};
const examplesOfUse=[
 {id:"film",title:"影片挡停镜头",channel:"影片",receiver:"镜头制作",question:"让观众看清挡杆拦住瓶子，再看到挡杆打开后瓶子通过。",
  required:["machine","bottle","motion","gate"],selected:[],followup:"从拟用机位试拍一次，确认挡杆和瓶流能同时辨认。"},
 {id:"web",title:"网页部件检视",channel:"网页",receiver:"网页制作",question:"让读者在整机上点到出口挡杆，并单独认出这个部件。",
  required:["machine","gate"],selected:["machine","gate"],followup:"在拟交付页面复查点选范围和部件名称。"}
];
function initialState(){
  const intents=structuredClone(examplesOfUse);
  const items=structuredClone(samplePack.entries.filter(e=>intents[1].selected.includes(e.id))).map(i=>({...i,asset:"积放输送机",revision:"v1"}));
  return {schema:1,active:"water",groups:[{id:"water",name:"水厂扩产",description:"为讲解影片与配套网页准备可复用资产。",
    packs:[structuredClone(samplePack)],uses:intents,currentUse:"film",pack:"buffer",currentPacket:"example-packet",
    packets:[{id:"example-packet",use:"web",number:1,title:"网页部件检视",channel:"网页",receiver:"网页制作",question:intents[1].question,followup:intents[1].followup,
      items,missing:[],baseline:"defined",status:"待试用",sample:true,created:null,events:[{action:"示例交接单",note:"模型与挡杆映射已登记，拟交付网页仍待复查。",at:null}]}]}]};
}
