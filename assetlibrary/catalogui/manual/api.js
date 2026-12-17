import {guides} from "./guides.js";

const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const link = (href, text) => Object.assign(el("a", text), {href});

export function mountManual(root, prefix = "") {
  const layout = root.querySelector(".docs-layout");
  const content = root.querySelector("#docs-content");
  const toc = root.querySelector("#toc-list");
  const toggle = root.querySelector("#toc-toggle");
  const search = root.querySelector("#endpoint-search");
  const operations = new Map();
  const failures = new Set();
  let chapters;
  const isEnglish = () => document.documentElement.lang === "en";
  const t = (zh, en) => isEnglish() ? en : zh;
  const hash = key => "#" + prefix + key;
  const active = () => location.hash.slice(prefix.length + 1) || "start";
  const current = () => !prefix || location.hash === "#api" || location.hash.startsWith("#" + prefix);
  const summary = op => (isEnglish() ? op["x-summary-en"] : op.summary) || op.summary || op.operationId;
  layout.setAttribute("translate", "no");
  function section(title) {
    const group = el("details", undefined, "api-group");
    group.append(el("summary", title));
    return group;
  }
  function navigation() {
    const query = search.value.trim().toLowerCase();
    const chosen = current() ? active() : "";
    const opened = new Set([...toc.querySelectorAll("details[open]")].map(n => n.dataset.group));
    const fragment = document.createDocumentFragment();
    function append(group, id, label, terms, method) {
      if (!terms.toLowerCase().includes(query)) return;
      const a = link(hash(id), label);
      if (method) a.prepend(el("span", method, "verb"));
      if (id === chosen || (id === "start" && location.hash === "#api")) {
        a.setAttribute("aria-current","page");
        group.open = true;
      }
      group.append(a);
    }
    const topics = section(t("使用指南","Guides"));
    topics.dataset.group = "guides";
    topics.open = true;
    for (const item of chapters) append(topics, item.id, item.title, item.title);
    if (topics.childElementCount > 1) fragment.append(topics);
    const groups = new Map();
    for (const [id, item] of operations) {
      const key = item.version + " / " + item.path.split("/")[1];
      if (!groups.has(key)) {
        const group = section(key);
        group.dataset.group = key;
        group.open = Boolean(query) || opened.has(key);
        groups.set(key, group);
      }
      append(groups.get(key), id, item.path, [item.version,item.method,item.path,summary(item.op),item.op.summary].join(" "),item.method);
    }
    for (const group of groups.values()) if (group.childElementCount > 1) fragment.append(group);
    if (!fragment.childElementCount) fragment.append(el("p",t("没有匹配的接口或指南。","No matching endpoints or guides.")));
    toc.replaceChildren(fragment);
  }
  function shellExamples(first,second) {
    const area=el("div",undefined,"shell-examples");
    const bar=el("div");
    const samples=[first,second];
    const tabs=samples.map(({label})=>el("button",label));
    const figures=samples.map(({label,code})=>example(label,code));
    function select(active){
      tabs.forEach((button,index)=>{
        button.setAttribute("aria-pressed",String(index===active));
        figures[index].hidden=index!==active;
      });
    }
    tabs.forEach((tab,index)=>{tab.type="button";tab.onclick=()=>select(index);});
    bar.append(...tabs);area.append(bar,...figures);select(0);
    return area;
  }
  function example(label, text) {
    const box = el("figure");
    const title = el("figcaption", label);
    const copy = el("button", t("复制","Copy"));
    copy.type = "button";
    const pre = el("pre");
    const code = el("code", text);
    copy.onclick = async () => {
      try {
        if (!navigator.clipboard) throw Error();
        await navigator.clipboard.writeText(text);
        copy.textContent = t("已复制","Copied");
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copy.textContent = t("已选中，请复制","Selected for copying");
      }
    };
    title.append(copy); pre.append(code); box.append(title, pre);
    return box;
  }
  function formatSchema(schema, definitions, seen = new Set()) {
    if (Array.isArray(schema)) return schema.map(value => formatSchema(value, definitions, seen));
    if (!schema || typeof schema !== "object") return schema;
    if (schema.$ref) {
      const key = schema.$ref.split("/").pop();
      if (definitions[key] && !seen.has(key)) return formatSchema(definitions[key], definitions, new Set([...seen,key]));
    }
    return Object.fromEntries(Object.entries(schema).map(([k,v]) => [k, formatSchema(v,definitions,seen)]));
  }
  function bodySpec(title, spec, definitions) {
    content.append(el("h2",title));
    const description = isEnglish() ? (spec["x-description-en"] || spec.description) : spec.description;
    if (description) content.append(el("p",description));
    for (const [mime, rep] of Object.entries(spec.content || {})) {
      const fields = el("details", undefined, "api-fields");
      fields.append(el("summary", mime), example("Schema",JSON.stringify(formatSchema(rep.schema,definitions), null, 2)));
      content.append(fields);
      if (rep.example !== undefined) content.append(example(t("示例","Example"), JSON.stringify(rep.example,null,2)));
    }
    for (const [name,header] of Object.entries(spec.headers || {})) content.append(el("p",name + " · " + (header.schema?.type || "")));
  }
  function operation(item) {
    const {op, version, path, method, definitions} = item;
    content.append(el("h1",summary(op)), example(method, location.origin + "/api/" + version + path));
    const access = op[isEnglish() ? "x-access-en" : "x-access-zh"];
    if (access) content.append(el("p",access,"lead"));
    if (op.parameters?.length) {
      content.append(el("h2",t("参数","Parameters")));
      const table = el("table");
      const head = table.createTHead().insertRow();
      for (const text of [t("名称","Name"),t("位置","In"),t("格式","Format"),t("必填","Required")]) head.append(el("th",text));
      const body = table.createTBody();
      for (const p of op.parameters) {
        const row = body.insertRow();
        const format = p.schema?.enum?.join(" / ") || p.schema?.type || "";
        for (const field of [p.name,p.in,format,p.required ? t("是","Yes") : t("否","No")]) row.insertCell().textContent=field;
      }
      const scroll = el("div", undefined, "api-parameters");
      scroll.append(table);
      content.append(scroll);
    }
    if (op.requestBody) bodySpec(t("请求体","Request body"),op.requestBody,definitions);
    for (const [code, response] of Object.entries(op.responses || {})) bodySpec(code === "default" ? t("错误响应","Error response") : t("响应 ","Response ") + code,response,definitions);
    content.append(link(hash("errors"),t("错误与重试","Errors and retries")));
  }
  function reference() {
    content.append(el("h1",t("接口索引","Endpoint index")));
    for (const v of ["v1","v2"]) {
      content.append(el("h2",v), link("/api/"+v+"/openapi.json","OpenAPI JSON"));
      const list = el("ul");
      for (const [id,item] of operations) if (item.version === v) {
        const li = el("li"); li.append(link(hash(id),item.method + " " + item.path)); list.append(li);
      }
      content.append(list);
    }
  }
  function display() {
    if (!current()) return;
    chapters = guides(isEnglish(), location.origin);
    toggle.textContent = t("文档目录","Contents");
    search.labels[0].textContent = t("查找指南或接口","Find a guide or endpoint");
    navigation();
    const id = active();
    const item = chapters.find(c => c.id === id);
    content.replaceChildren();
    if (item) {
      content.append(el("h1",item.heading || item.title));
      for (let i=0;i<item.blocks.length;i++) {
        const block=item.blocks[i],next=item.blocks[i+1];
        if(prefix && id==="start" && block.label==="PowerShell" && next?.label==="curl"){
          content.append(shellExamples(block,next));i++;continue;
        }
        if (typeof block === "string") content.append(el("p",block));
        else if (block.code) content.append(example(block.label,block.code));
        else { const p = el("p"); p.append(link(block.href || hash(block.to),block.text)); content.append(p); }
      }
      if (id === "start") content.append(link(hash("reference"),t("浏览接口索引","Browse endpoint index")));
    } else if (id === "reference") reference();
    else if (operations.has(id)) operation(operations.get(id));
    else content.append(el("h1",t("接口参考","API reference")),el("p",t("此地址的接口尚未载入。","This endpoint is not available in the loaded contract.")),link(hash("reference"),t("查看接口索引","Browse index")));
    for (const version of failures) {
      const p = el("p",t("无法读取接口定义 ","Could not load contract ") + version + " ");
      const retry = el("button",t("重试","Retry")); retry.onclick = () => load(version); p.append(retry); content.append(p);
    }
    document.title = content.querySelector("h1").textContent + (id === "start" ? "" : " · LAN-COVE API");
  }
  async function load(version) {
    try {
      const res = await fetch("/api/"+version+"/openapi.json");
      if (!res.ok) throw Error(String(res.status));
      const spec = await res.json();
      for (const [path,methods] of Object.entries(spec.paths)) for (const [method,op] of Object.entries(methods)) {
        if (!op.responses) continue;
        operations.set(version+"/"+method+path,{version,path,method:method.toUpperCase(),op,definitions:spec.components?.schemas || {}});
      }
      failures.delete(version);
    } catch { failures.add(version); }
    display();
  }
  toggle.onclick = () => toggle.setAttribute("aria-expanded",String(toggle.getAttribute("aria-expanded") !== "true"));
  search.oninput = navigation;
  window.addEventListener("hashchange",() => { if (current()) {toggle.setAttribute("aria-expanded","false"); display(); content.focus({preventScroll:true}); content.scrollTop=0;} });
  document.addEventListener("lancove:languagechange",display);
  display();
  Promise.all(["v1","v2"].map(load));
}
if (document.body.matches(".docs")) mountManual(document);
