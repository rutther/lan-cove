const accents={blue:"亮蓝",orange:"橙色",purple:"紫色",teal:"青绿",rose:"玫红",white:"纯白"};
const schemes={light:"浅色",dark:"深色",butter:"淡黄",sage:"淡绿"};
const colors=Object.keys(accents);
const chip=color=>'<i class="color-chip" data-chip="'+color+'" title="'+accents[color]+'"></i>';
const picker=document.getElementById("picker");
let selected="blue";
for(const key of colors){
  const label=document.createElement("label");
  label.innerHTML='<input type="radio" name="accent" value="'+key+'"><span>'+chip(key)+accents[key]+'</span>';
  label.querySelector("input").checked=key===selected;
  picker.append(label);
}
function apply(frame){
  const doc=frame.contentDocument;
  if(!doc?.querySelector("code"))return;
  doc.documentElement.dataset.accent=selected;
  const rgb=doc.defaultView.getComputedStyle(doc.querySelector(".primary")).backgroundColor.match(/\d+/g);
  doc.querySelector("code").textContent="#"+rgb.slice(0,3).map(n=>Number(n).toString(16).padStart(2,"0")).join("").toUpperCase();
}
for(const [mode,name] of Object.entries(schemes)){
  const frame=document.createElement("iframe");
  frame.title=name+"界面预览";
  frame.onload=()=>apply(frame);
  const card=document.getElementById("card").content.cloneNode(true);
  card.querySelector("h2").textContent=name;
  card.querySelector(".swatches").innerHTML=colors.map(chip).join("");
  const fragment=document.createElement("div");
  fragment.append(card);
  frame.srcdoc='<!doctype html><html lang="zh-CN" data-scheme="'+mode+'" data-accent="'+selected+'"><meta charset="utf-8"><link rel="stylesheet" href="/library-ui/base.css"><style>'+
    'body{margin:0;padding:17px 20px;background:var(--canvas);color:var(--ink);font:14px/1.45 "Inter","Microsoft YaHei UI",sans-serif}header,.row,.title,.swatches,.row span{display:flex;align-items:center}header,.row,.title{justify-content:space-between}h2{font-size:18px;margin:0}code,small{font-size:12px;color:var(--muted)}.preview{border:1px solid var(--line);background:var(--paper);border-radius:7px;margin:12px 0}.title,.row{padding:8px 12px}.title{border-bottom:1px solid var(--line)}.row i{width:10px;height:10px;background:var(--action);border-radius:2px;box-shadow:0 0 0 1px var(--control-border);margin-right:8px}.row .primary{background:var(--action);color:var(--on-action);padding:5px 10px;border-radius:4px;font-size:12px;font-weight:600}.swatches{gap:8px}.swatches i{width:20px;height:10px;border-radius:2px}</style><body>'+fragment.innerHTML+'</body></html>';
  document.getElementById("samples").append(frame);
}
picker.addEventListener("change",event=>{
  selected=event.target.value;
  document.querySelectorAll("iframe").forEach(apply);
});
