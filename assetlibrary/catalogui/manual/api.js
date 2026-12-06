export function mountManual(root,prefix=""){
  const nav=root.querySelector(".contents"), menu=root.querySelector("#toc-toggle");
  const links=[...nav.querySelectorAll("a")], pages=[...root.querySelectorAll("#docs-content>section")];
  document.documentElement.classList.add("js-docs");
  menu.onclick=()=>menu.setAttribute("aria-expanded",String(menu.getAttribute("aria-expanded")!=="true"));
  let loaded=false,chapters;
  if(prefix){
    for(const link of root.querySelectorAll('a[href^="#"]'))link.hash=prefix+link.hash.slice(1);
    chapters=document.createElement("select");chapters.setAttribute("aria-label","文档章节");
    let group;
    for(const item of nav.querySelector("#toc-list").children){
      if(item.tagName==="H2"){group=document.createElement("optgroup");group.label=item.textContent;chapters.append(group);}
      else if(item.tagName==="A")group.append(new Option(item.textContent,item.hash.slice(prefix.length+1)));
    }
    chapters.onchange=()=>{location.hash=prefix+chapters.value;};
    const heading=document.createElement("strong");heading.textContent="API 文档";
    nav.append(heading,chapters);
  }
  function showPage(){
    if(prefix && !location.hash.startsWith("#api"))return;
    const page=pages.find(section=>"#"+prefix+section.id===location.hash)||pages[0];
    for(const section of pages)section.hidden=section!==page;
    for(const link of links){
      if(link.hash==="#"+prefix+page.id)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");
    }
    menu.setAttribute("aria-expanded","false");
    menu.textContent="目录 · "+links.find(link=>link.hash==="#"+prefix+page.id).textContent;
    document.title=page.querySelector("h1").textContent+" · 览库 API";
    if(chapters)chapters.value=page.id;
    if(page.id==="reference"&&!loaded)loadReference();
    window.scrollTo(0,0);
  }
  for(const code of root.querySelectorAll("[data-origin]")){
    code.textContent=code.textContent.includes("{origin}")?code.textContent.replaceAll("{origin}",location.origin):location.origin+code.textContent;
  }
  for(const button of root.querySelectorAll("[data-copy-parent]")){
    const label=button.textContent;
    let timer;
    button.onclick=async()=>{
      const code=button.closest("figure,.base-address").querySelector("code");
      try{
        await navigator.clipboard.writeText(code.textContent);
        button.textContent="已复制";
      }catch{
        const range=document.createRange();range.selectNodeContents(code);
        const selection=getSelection();selection.removeAllRanges();selection.addRange(range);
        button.textContent="已选中，请复制";
      }
      clearTimeout(timer);timer=setTimeout(()=>button.textContent=label,2200);
    };
  }
  const target=root.querySelector("#operations"), search=root.querySelector("#endpoint-search");
  function element(tag,text,cls){
    const el=document.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el;
  }
  function schemaView(schema,definitions,seen=new Set()){
    if(Array.isArray(schema))return schema.map(x=>schemaView(x,definitions,seen));
    if(schema===null||typeof schema!=="object")return schema;
    if(schema.$ref){
      const key=schema.$ref.split("/").pop();
      if(definitions[key]&&!seen.has(key))return schemaView(definitions[key],definitions,new Set([...seen,key]));
      return schema;
    }
    return Object.fromEntries(Object.entries(schema).map(([k,v])=>[k,schemaView(v,definitions,seen)]));
  }
  function describe(box,op,definitions){
    if(op.parameters?.length){
      box.append(element("h3","参数"));
      const list=element("ul");
      for(const p of op.parameters){
        const row=element("li");row.append(element("code",p.name),document.createTextNode(" · "+p.in+" · "+(p.required?"必填":"可选")+
          (p.schema?.description?" · "+p.schema.description:"")+(p.schema?.enum?" · "+p.schema.enum.join(" / "):"")));
        list.append(row);
      }
      box.append(list);
    }
    for(const [label,body] of [["请求体",op.requestBody],...Object.entries(op.responses||{}).map(([code,r])=>[code==="default"?"错误响应":"响应 "+code,r])]){
      if(!body)continue;
      box.append(element("h3",label));
      for(const [mime,spec] of Object.entries(body.content||{})){
        const entry=element("details"), title=element("summary",mime);
        const pre=element("pre");pre.append(element("code",JSON.stringify(schemaView(spec.schema,definitions),null,2)));
        entry.append(title,pre);box.append(entry);
      }
      if(!body.content && body.description)box.append(element("p",body.description));
    }
  }
  async function loadReference(){
    loaded=true;
    try{
      const res=await fetch("/api/v1/openapi.json");
      if(!res.ok)throw Error(res.status+" "+res.statusText);
      const spec=await res.json(), ops=[];
      for(const [path,methods] of Object.entries(spec.paths)){
        for(const [method,op] of Object.entries(methods)){
          const item=element("details",null,"operation"), title=element("summary");
          title.append(element("span",method.toUpperCase(),"method"),element("code",path,"op-path"),element("span",op.summary,"op-desc"));
          item.append(title);
          item.ontoggle=()=>{
            if(item.open&&item.children.length===1){const body=element("div",null,"op-body");describe(body,op,spec.components.schemas);item.append(body);}
          };
          ops.push({item,terms:[path,method,op.summary].join(" ").toLowerCase()});
        }
      }
      function filter(){
        const query=search.value.trim().toLowerCase(), visible=ops.filter(o=>o.terms.includes(query));
        target.replaceChildren(...visible.map(o=>o.item));
        if(!visible.length)target.textContent="没有匹配的端点。";
      }
      search.oninput=filter;filter();
    }catch(err){
      target.textContent="无法读取此资料库的接口定义（"+err.message+"）。";
      const retry=element("button","重试");retry.onclick=()=>{target.textContent="正在读取…";loadReference();};target.append(" ",retry);
    }
  }
  showPage();
  addEventListener("hashchange",showPage);
}

if(document.body.matches(".docs"))mountManual(document);
