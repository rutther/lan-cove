import {escape as h} from "./common.js";

// Derive the accent from the label so independent directories and clients agree.
export function tagColor(name){
  let hash=2166136261;
  for(const c of name.normalize("NFC").toLowerCase())hash=Math.imul(hash^c.codePointAt(0),16777619);
  return "oklch(64% 0.16 "+((hash>>>0)%360)+")";
}
export function tagChip(name,action=""){
  const tag=action?"button":"span";
  const attrs=action?' type="button" data-'+action+'="'+h(name)+'"':"";
  return '<'+tag+attrs+' class="tagchip" translate="no" style="--tag-color:'+tagColor(name)+'" title="'+h(name)+'"><span>'+h(name)+'</span>'+(action==="unfilter"?" ×":"")+'</'+tag+'>';
}
export function tagStrip(tags,limit=Infinity){
  if(!tags?.length)return "";
  const extra=tags.length-limit;
  const more=extra>0?'<span class="tag-extra" title="'+h(tags.slice(limit).join(" · "))+'">+'+extra+'</span>':"";
  const compact=limit>1 && Number.isFinite(limit) && tags.length>1
    ? '<span class="tag-extra compact" title="'+h(tags.slice(1).join(" · "))+'">+'+(tags.length-1)+'</span>':"";
  return '<span class="asset-tags" translate="no">'+tags.slice(0,limit).map(name=>tagChip(name)).join("")+more+compact+'</span>';
}

export function tagPicker(names,selected){
  return '<div class="facet tag-picker"><label for="tag-query">标签</label>'+
    '<input type="search" id="tag-query" placeholder="搜索标签" autocomplete="off">'+
    '<div class="tag-options">'+[...new Set([...selected,...names])].map(t=>
      '<label><input type="checkbox" value="'+h(t)+'" '+(selected.includes(t)?"checked":"")+'>'+tagChip(t)+'</label>').join("")+
    '<span class="help" '+(names.length||selected.length?"hidden":"")+'>没有匹配的结果</span></div>'+
    '<button type="button" class="secondary small" data-act="clear-tags">清空标签</button></div>';
}
document.addEventListener("input",e=>{
  if(e.target.id!=="tag-query" || e.isComposing)return;
  const q=e.target.value.toLocaleLowerCase().trim(), options=e.target.nextElementSibling;
  let shown=0;
  for(const row of options.querySelectorAll("label")){
    row.hidden=!row.firstChild.value.toLocaleLowerCase().includes(q);
    if(!row.hidden)shown++;
  }
  options.lastElementChild.hidden=!!shown;
});
document.addEventListener("compositionend",e=>{
  if(e.target.id==="tag-query")e.target.dispatchEvent(new Event("input",{bubbles:true}));
});
