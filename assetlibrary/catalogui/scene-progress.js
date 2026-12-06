// The delay controls visibility only. Values come from completed work in the renderer.
export function panelProgress(row) {
  const label=row.querySelector(".progress-label"), count=row.querySelector(".progress-count");
  const bar=row.querySelector("progress");
  let delay=null, frame=0, stage="", completed, total, format;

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
      row.hidden=true;
    }else if(row.hidden){
      if(delay===null)delay=setTimeout(()=>{
        delay=null;paint();row.hidden=false;
      },500);
    }else if(!frame){
      frame=requestAnimationFrame(paint);
    }
  };
}
