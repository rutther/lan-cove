// The scene tree has three separate targets: disclosure, selection, visibility.
// Folder paths and repeated files are visual indexes, never rigid assemblies.
import {$} from "./common.js";

const sprite="/library-ui/vendor/scene-icons.svg#";
function element(tag,cls){
  const node=document.createElement(tag);node.className=cls;return node;
}
function icon(name){
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  const use=document.createElementNS(svg.namespaceURI,"use");
  use.setAttribute("href",sprite+name);
  svg.setAttribute("class","tool-icon");svg.setAttribute("aria-hidden","true");
  svg.append(use);return svg;
}
function label(button,text){
  button.title=text;button.setAttribute("aria-label",text);
}

export function sceneStructure({tree,instances,folded,unavailable,isHidden,visibility,choose}){
  const panel=$("#parts"),find=$("#find-part"),fold=$("#fold-tree");
  const master=$("#toggle-visibility");
  const expandedCopies=new Set();
  const filterFolded=new Set();
  let chosen,branches=[],serial=0,levels=1;
  const keyFor=item=>JSON.stringify([item.asset,item.version,item.ordinal]);
  function structure(items,repeat=false){
    const buckets=new Map(),nodes=[];
    for(const item of items){
      if(tree.groups.has(item.id)){
        nodes.push({type:"assembly",item,name:item.name,key:"group:"+item.id,items:[item],
          children:structure(tree.children(item.id))});
      }else if(repeat)nodes.push({type:"part",name:String(nodes.length+1).padStart(2,"0")+"　"+item.name,item,items:[item]});
      else{
        const k=keyFor(item);
        if(!buckets.has(k))buckets.set(k,[]);
        buckets.get(k).push(item);
        nodes.push({type:"part",item,name:item.name,items:[item]});
      }
    }
    return nodes.flatMap(n=>{
      const same=buckets.get(keyFor(n.item));
      if(!same||same.length<3)return [n];
      if(same[0]!==n.item)return [];
      const name=same.every(i=>i.name===n.name)?n.name:"相同模型";
      return [{type:"duplicates",key:"repeat:"+n.item.id,name,items:same,children:structure(same,true)}];
    });
  }
  function folders(){
    const root={dirs:new Map(),items:[]};
    for(const item of tree.children()){
      let dir=root,path=[];
      for(const name of item.systemPath||[]){
        path.push(name);
        if(!dir.dirs.has(name))dir.dirs.set(name,{dirs:new Map(),items:[],name,key:JSON.stringify(path),all:[]});
        dir=dir.dirs.get(name);dir.all.push(item);
      }
      dir.items.push(item);
    }
    function entries(dir){
      const sub=Array.from(dir.dirs.values(),child=>({type:"system",name:child.name,key:child.key,
        items:child.all,children:entries(child)}));
      return sub.concat(structure(dir.items));
    }
    return entries(root);
  }
  function setOpen(n,open){
    const copies=n.type==="duplicates",searching=!!find.value.trim();
    const set=searching?filterFolded:copies?expandedCopies:folded;
    const remember=copies&&!searching?open:!open;
    if(remember)set.add(n.key);else set.delete(n.key);
    n.branch.hidden=!open;
    n.toggle.setAttribute("aria-expanded",String(open));
    label(n.toggle,(open?"收起 ":"展开 ")+n.name);
  }
  function syncFold(){
    const close=branches.some(n=>!n.branch.hidden);
    fold.disabled=!branches.length;
    label(fold,close?"全部收起":"全部展开");
    fold.querySelector("use").setAttribute("href",sprite+(close?"chevrons-down-up":"chevrons-up-down"));
  }
  fold.onclick=()=>{
    const open=branches.every(n=>n.branch.hidden);
    for(const n of branches)setOpen(n,open);
    syncFold();
  };
  function draw(n,parent,depth,query){
    const match=!query||n.name.toLowerCase().includes(query);
    const wrap=element("div",n.type),row=element("div","node-row");
    const key=n.key||"part:"+n.item.id;
    wrap.append(row);levels=Math.max(levels,depth);
    row.dataset.key=key;
    row.style.setProperty("--depth",depth);
    let toggle;
    if(n.children){
      const branch=element("div","node-children");
      for(const child of n.children)draw(child,branch,depth+1,match?"":query);
      if(!match&&!branch.childElementCount)return;
      branch.style.setProperty("--parent-depth",depth);
      branch.id="children-"+(++serial);
      branch.setAttribute("role","group");branch.setAttribute("aria-label",n.name);
      toggle=element("button","twist");
      toggle.append(icon("chevron-right"));
      toggle.setAttribute("aria-controls",branch.id);
      Object.assign(n,{branch,toggle});branches.push(n);
      const open=find.value.trim()?!filterFolded.has(key):n.type==="duplicates"?expandedCopies.has(key):!folded.has(key);
      setOpen(n,open);
      toggle.onclick=()=>{setOpen(n,branch.hidden);syncFold();};
      wrap.append(branch);row.append(toggle);
    }else if(!match)return;
    if(!n.children)row.classList.add("part-row");
    const name=element("button","node-name"),caption=element("span","node-caption");
    caption.translate=false;caption.textContent=n.name;
    name.title=n.name;name.setAttribute("data-user-title","");
    name.append(icon(({assembly:"boxes",system:"folder",duplicates:"layers",part:"box"})[n.type]),caption);
    if(n.item){
      name.dataset.id=n.item.id;
      name.setAttribute("aria-pressed",String(n.item.id===chosen));
      if(n.item.id===chosen){name.setAttribute("aria-current","true");row.classList.add("selected");}
      name.onclick=()=>{
        choose(n.item.id);
        panel.querySelector('[aria-current="true"]')?.scrollIntoView({block:"nearest"});
      };
      if(n.item.locked)name.append(icon("lock-keyhole"));
      if(unavailable.has(n.item.id)){
        const state=element("small","unloaded");state.textContent="未加载";name.append(state);
      }
    }else{
      name.setAttribute("aria-controls",n.branch.id);
      name.onclick=()=>toggle.click();
    }
    row.append(name);
    // Include the indent and quantity, but never change selection from an eye or twist.
    row.onclick=e=>{
      if(e.target===row||e.target.classList.contains("node-count"))name.click();
    };
    const leaves=n.items.flatMap(i=>tree.leaves(i.id));
    const total=leaves.length,visible=leaves.filter(i=>!isHidden(i.id)&&!unavailable.has(i.id)).length;
    const partial=visible>0&&visible<total;
    const state=partial?"mixed":String(visible>0);
    row.dataset.visibility=state;
    if(n.children){
      const count=element("span","node-count");
      count.textContent=partial?visible+" / "+total:(n.type==="duplicates"?"× ":"")+total;
      count.title=visible+" / "+total+" 个部件可见";
      row.append(count);
    }
    const eye=element("button","visibility");
    eye.setAttribute("aria-pressed",state);
    eye.setAttribute("aria-label","显示 "+n.name);
    eye.title=(visible?"隐藏 ":"显示 ")+n.name;
    eye.disabled=leaves.every(i=>unavailable.has(i.id));
    eye.append(icon(visible?"eye":"eye-off"));
    eye.onclick=()=>visibility(n.items,!visible);
    row.append(eye);parent.append(wrap);
  }
  function render(id){
    chosen=id;
    const scroll=panel.scrollTop,active=document.activeElement,focus=active.closest(".node-row")?.dataset.key;
    const fragment=document.createDocumentFragment();
    branches=[];serial=0;levels=1;
    for(const n of folders())draw(n,fragment,0,find.value.trim().toLowerCase());
    $("#no-match").hidden=!!fragment.childElementCount||!find.value.trim();
    panel.style.setProperty("--levels",levels);
    panel.replaceChildren(fragment);
    syncFold();
    const visible=[...instances.keys()].filter(i=>!isHidden(i)&&!unavailable.has(i)).length;
    $("#count").textContent=visible===instances.size?instances.size:visible+" / "+instances.size;
    $("#count-unit").textContent=visible===instances.size?"个部件":"可见";
    const available=instances.size-unavailable.size;
    const full=available>0&&visible===available;
    master.disabled=available<=0;
    master.dataset.visibility=full?"true":visible?"mixed":"false";
    label(master,full?"全部隐藏":"全部显示");
    master.querySelector("use").setAttribute("href",sprite+(visible?"eye":"eye-off"));
    // A mixed scene goes to fully visible first. Changing a search never limits this action.
    master.onclick=()=>full?visibility(tree.children(),false):visibility([],true,true);
    if(focus){
      const row=Array.from(panel.querySelectorAll(".node-row")).find(r=>r.dataset.key===focus);
      row?.querySelector("."+active.className)?.focus({preventScroll:true});
    }
    panel.scrollTop=scroll;
  }
  // The property pane and narrow layouts both change the available tree height.
  new ResizeObserver(()=>{
    const row=panel.querySelector(".selected");
    if(!row?.getClientRects().length)return;
    const bounds=panel.getBoundingClientRect(),rect=row.getBoundingClientRect();
    if(rect.top<bounds.top)panel.scrollTop+=rect.top-bounds.top;
    else if(rect.bottom>bounds.bottom)panel.scrollTop+=rect.bottom-bounds.bottom;
  }).observe(panel);
  find.oninput=()=>{filterFolded.clear();render(chosen);panel.scrollTop=0;};
  // Navigate without changing the current transform target. Enter selects it.
  panel.addEventListener("keydown",e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||!e.target.matches(".node-name"))return;
    const row=e.target.parentElement,twist=row.querySelector(".twist");
    if(e.key==="ArrowRight"||e.key==="ArrowLeft"){
      const open=e.key==="ArrowRight";
      if(twist&&twist.getAttribute("aria-expanded")!==String(open))twist.click();
      else if(open)row.nextElementSibling?.querySelector(".node-name")?.focus();
      else row.closest(".node-children")?.previousElementSibling.querySelector(".node-name")?.focus();
    }else if(["ArrowDown","ArrowUp","Home","End"].includes(e.key)){
      const visible=Array.from(panel.querySelectorAll(".node-name")).filter(n=>!n.closest("[hidden]"));
      const ix=visible.indexOf(e.target);
      const index={ArrowDown:ix+1,ArrowUp:ix-1,Home:0,End:visible.length-1}[e.key];
      visible[index]?.focus();
    }else return;
    e.preventDefault();
  });
  find.onkeydown=e=>{
    if(e.key==="Escape"){
      e.preventDefault();e.stopPropagation();
      if(find.value){find.value="";find.oninput();}else find.blur();
    }
  };
  function reveal(id){
    if(find.value){find.value="";filterFolded.clear();}
    for(const n of branches)if(n.type==="duplicates"&&n.items.some(i=>i.id===id))expandedCopies.add(n.key);
  }
  return {render,reveal};
}
