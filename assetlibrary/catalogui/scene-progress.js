// The delay controls visibility only. Values come from completed work in the renderer.
export function panelProgress(row, panel, fallback) {
  const label=row.querySelector(".progress-label"), count=row.querySelector(".progress-count");
  const bar=row.querySelector("progress");
  const parent=row.parentNode, nextSibling=row.nextSibling;
  let delay=null, frame=0, stage="", completed, total, format;

  function place(){
    if(panel.hidden){
      if(row.parentNode!==fallback)fallback.append(row);
    }else if(row.parentNode!==parent)parent.insertBefore(row,nextSibling);
  }
  const visibility=new MutationObserver(place);

  function paint(){
    frame=0;
    if(label.textContent!==stage){
      label.textContent=stage;
      bar.setAttribute("aria-label",stage);
    }
    if(total>0){
      bar.max=total;
      bar.value=completed;
      count.textContent=format==="percent"?Math.floor(100*completed/total)+"%":completed+" / "+total;
    }else{
      bar.removeAttribute("value");
      count.textContent="";
    }
  }

  return (next,done,max,units)=>{
    stage=next;
    completed=done;
    total=max;
    format=units;
    if(!stage){
      clearTimeout(delay);delay=null;
      cancelAnimationFrame(frame);frame=0;
      visibility.disconnect();
      row.hidden=true;
      if(row.parentNode!==parent)parent.insertBefore(row,nextSibling);
    }else if(row.hidden){
      if(delay===null)delay=setTimeout(()=>{
        delay=null;place();paint();row.hidden=false;
        visibility.observe(panel,{attributes:true,attributeFilter:["hidden"]});
      },500);
    }else if(!frame){
      frame=requestAnimationFrame(paint);
    }
  };
}
