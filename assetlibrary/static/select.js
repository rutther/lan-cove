// Browsers with a CSS-stylable picker retain their native keyboard and form behavior.
(() => {
  if (CSS.supports("appearance: base-select") && CSS.supports("selector(::picker(select))")) return;
  let select, menu, current, search="", lastTyped=0;
  const field="select:not([size]):not([multiple]):not(:disabled)";
  const enabled=row=>row && row.getAttribute("aria-disabled")!=="true";
  function close(restore=false) {
    if (!menu) return;
    menu.remove();
    select.removeAttribute("data-picker-open");
    select.removeAttribute("aria-controls");
    select.removeAttribute("aria-expanded");
    if (restore && select.isConnected) select.focus({preventScroll:true});
    menu=null; select=null;
  }
  function highlight(row) {
    if (!enabled(row)) return;
    current?.removeAttribute("data-active");
    current=row;
    current.dataset.active="";
    menu.setAttribute("aria-activedescendant",row.id);
    row.scrollIntoView({block:"nearest"});
  }
  function choose(row) {
    if(!enabled(row)) return;
    const control=select, option=control.options[Number(row.dataset.index)];
    const changed=option && !option.disabled && option.index!==control.selectedIndex;
    close(true);
    if(changed) {
      control.selectedIndex=option.index;
      control.dispatchEvent(new Event("input",{bubbles:true}));
      control.dispatchEvent(new Event("change",{bubbles:true}));
    }
  }
  function open(control) {
    close();select=control;
    if(!select.options.length){select=null;return}
    menu=document.createElement("div");
    menu.id="lc-select-popup";menu.className="lc-select-menu";menu.tabIndex=-1;
    menu.setAttribute("role","listbox");
    const label=select.getAttribute("aria-label")||select.labels?.[0]?.innerText.split("\n")[0]||"选项";
    menu.setAttribute("aria-label",label);
    for(const option of select.options){
      if(option.hidden)continue;
      const row=document.createElement("div");
      row.id="lc-select-option-"+option.index;row.dataset.index=option.index;
      row.setAttribute("role","option");row.setAttribute("aria-selected",String(option.selected));
      if(option.matches(":disabled"))row.setAttribute("aria-disabled","true");
      row.translate=option.translate && !option.closest("[translate=no]");
      row.textContent=option.label;menu.append(row);
    }
    (select.closest("dialog[open]")||document.body).append(menu);
    select.dataset.pickerOpen="";select.setAttribute("aria-controls",menu.id);select.setAttribute("aria-expanded","true");
    const r=select.getBoundingClientRect(), gap=5;
    const below=innerHeight-r.bottom-gap-8, above=r.top-gap-8;
    menu.style.minWidth=Math.min(r.width,innerWidth-16)+"px";
    menu.style.maxWidth=Math.min(544,innerWidth-16)+"px";
    const up=below<Math.min(menu.scrollHeight,320)&&above>below;
    menu.style.maxHeight=Math.min(320,Math.max(44,up?above:below))+"px";
    menu.style.left=Math.max(8,Math.min(r.left,innerWidth-menu.offsetWidth-8))+"px";
    menu.style.top=Math.max(4,up?r.top-menu.offsetHeight-gap:r.bottom+gap)+"px";
    current=null;search="";
    menu.focus({preventScroll:true});
    highlight(menu.querySelector('[aria-selected=true]:not([aria-disabled])')||menu.querySelector('[role=option]:not([aria-disabled])'));
    menu.onclick=e=>choose(e.target.closest("[role=option]"));
    menu.onkeydown=e=>{
      const items=[...menu.children].filter(enabled), i=items.indexOf(current);
      switch(e.key){
        case "ArrowDown":highlight(items[Math.min(i+1,items.length-1)]);break;
        case "ArrowUp":highlight(items[Math.max(0,i-1)]);break;
        case "Home":highlight(items[0]);break;
        case "End":highlight(items.at(-1));break;
        case "Enter":case " ":choose(current);break;
        case "Escape":close(true);break;
        case "Tab":close(true);return;
        default:
          if(e.key.length!==1||e.ctrlKey||e.metaKey||e.altKey)return;
          search=(Date.now()-lastTyped<650?search:"")+e.key.toLocaleLowerCase();lastTyped=Date.now();
          highlight(items.find(row=>row.textContent.toLocaleLowerCase().startsWith(search)));
      }
      e.preventDefault();e.stopPropagation();
    };
  }
  // Prevent the system popup on mouse, touch and synthesized accessibility clicks.
  document.addEventListener("pointerdown",e=>{
    if(e.target.matches(field)&&e.button===0){e.preventDefault();return}
    if(menu&&!menu.contains(e.target))close();
  },true);
  document.addEventListener("mousedown",e=>{if(e.target.matches(field)&&e.button===0)e.preventDefault()},true);
  document.addEventListener("click",e=>{
    if(e.target.matches(field)){e.preventDefault();if(e.target===select)close(true);else open(e.target)}
  },true);
  document.addEventListener("keydown",e=>{
    if(e.target.matches(field)&&["ArrowDown","ArrowUp","Enter"," "].includes(e.key)){
      e.preventDefault();open(e.target);
    }
  },true);
  document.addEventListener("focusin",e=>{if(menu&&e.target!==select&&!menu.contains(e.target))close()});
  document.addEventListener("scroll",e=>{if(menu&&!menu.contains(e.target))close()},true);
  document.addEventListener("close",()=>close(),true);
  window.addEventListener("resize",()=>close());
})();

