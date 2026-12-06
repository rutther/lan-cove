import {mountUpdates} from "./updates.js";
import {mountManual} from "./manual/api.js";

// The settings pane and the standalone pages share the same markup and controls.
const requestedPages=new Set();
export function settingsPage(tab,info){
  if(requestedPages.has(tab))return;
  const panel=document.querySelector('[data-view="'+tab+'"]');
  const updates=tab==="updates";
  const route=updates?"/library-ui/updates.html":"/library-ui/manual/ai.html";
  panel.textContent="正在读取…";
  requestedPages.add(tab);
  async function load(){
    const response=await fetch(route);
    if(!response.ok)throw Error(String(response.status));
    const page=new DOMParser().parseFromString(await response.text(),"text/html");
    const content=page.querySelector(updates?".update-page":".docs-layout");
    if(!content)throw Error("页面内容不可用");
    const inner=document.createElement("div");
    inner.className=updates?"update-page embedded-update":"docs embedded-manual";
    if(updates){
      content.querySelector(".settings-back")?.remove();
      inner.append(...content.childNodes);
      inner.querySelector("#installed").textContent=info.version;
      panel.replaceChildren(inner);
      await mountUpdates(inner);
    }else{
      const article=document.createElement("article"), main=content.querySelector("#docs-content");
      article.id=main.id;article.append(...main.childNodes);main.replaceWith(article);
      inner.append(content);panel.replaceChildren(inner);mountManual(inner,"api/");
    }
  }
  load().catch(()=>{
    requestedPages.delete(tab);
    const retry=document.createElement("button");
    retry.type="button";retry.className="secondary";retry.textContent="重试";
    retry.onclick=()=>settingsPage(tab,info);
    panel.replaceChildren("暂时无法读取此页面。 ",retry);
  });
}
