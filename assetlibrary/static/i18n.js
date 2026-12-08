(() => {
  "use strict";
  const key = "lancove.language";
  const catalog = new Map();
  const terminologyAliases = new Map();
  function lookup(source) {
    return catalog.get(source) ?? catalog.get(terminologyAliases.get(source));
  }
  const patterns = [];
  const originals = new WeakMap();
  const errorSources = new Map();
  const attributes = ["aria-label", "placeholder", "title", "alt"];
  const skip = ["[translate=no]", "[data-lc-language]", "script", "style", "textarea", "code", "pre", "[contenteditable=true]", "#text-preview",
    ".tree-link", ".saved a", ".list-name strong", ".card-name h2",
    ".detail-title h1", ".detail-blurb", ".file-name", "#group-hits a", "#library-name", "#library-identity strong",
    "#add-tag option:not([value=''])", "#folder option:not([value='']):not([value=unassigned])",
    "#attachment-list label", ".work-record-name strong", ".timeline-version small", ".cardbody h2", ".jobcopy small:first-of-type"].join(",");
  let language = "zh-CN", observer;
  try { if (localStorage.getItem(key) === "en") language = "en"; } catch {}
  function phrase(source) {
    const exact = lookup(source);
    if (exact !== undefined) return exact;
    for (const [regex, english] of patterns) {
      if (regex.test(source)) return source.replace(regex, english);
    }
    // Delimiters belong to the interface. Preserve any unrecognized segment verbatim.
    if (source.includes(" · ")) {
      return source.split(" · ").map(part => lookup(part) ?? part).join(" · ");
    }
    const arrow = source.match(/^(← |‹ |＋ |↶ )(.+)$/u);
    const action = arrow && lookup(arrow[2]);
    return action ? arrow[1] + action : source;
  }
  function translate(source) {
    if (language !== "en" || typeof source !== "string") return source;
    return source.replace(/^(\s*)([\s\S]*?)(\s*)$/u, (_, start, value, end) => start + phrase(value) + end);
  }
  function applyField(node, field, current, write) {
    let entry = originals.get(node);
    const previous = entry?.get(field);
    let source = previous && previous.display === current ? previous.source : current;
    if (node.nodeType === Node.TEXT_NODE && node.parentElement?.closest('[role=alert],#form-error,#message,#notice,.error')) {
      source = errorSources.get(source) ?? source;
    }
    if (!source || !/[\u3400-\u9fff]/u.test(source)) return;
    const display = translate(source);
    if (current !== display) {
      if (!entry) originals.set(node, entry = new Map());
      entry.set(field, {source, display});
      write(display);
    } else if (previous && current !== previous.display) entry.delete(field);
  }
  function textNode(node) {
    const parent = node.parentElement;
    if (!parent || parent.closest(skip)) return;
    if (!parent.matches("title[data-user-title]") && language === "zh-CN" && !originals.has(node) && !errorSources.has(node.data)) return;
    if (parent.matches("title[data-user-title]")) {
      const parts = node.data.match(/^([\s\S]*) · (?:览库|LAN-COVE)$/u);
      if (parts) {
        const title = parts[1] + " · " + (language === "en" ? "LAN-COVE" : "览库");
        if(node.data !== title) node.data = title;
        return;
      }
    }
    applyField(node, "", node.data, value => {
      if (parent.matches("option") && !parent.hasAttribute("value")) parent.value = parent.textContent;
      node.data = value;
    });
  }
  function element(el) {
    if ((language === "zh-CN" && !originals.has(el)) || el.closest(skip)) return;
    for (const name of attributes) {
      if (el.hasAttribute("data-user-" + name)) continue;
      if (el.hasAttribute(name)) applyField(el, name, el.getAttribute(name), value => el.setAttribute(name, value));
    }
  }
  function scan(root) {
    if (root.nodeType === Node.TEXT_NODE) return textNode(root);
    if (root.nodeType !== Node.ELEMENT_NODE || root.closest(skip)) return;
    element(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => node.nodeType === Node.ELEMENT_NODE && node.matches(skip) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
    });
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) textNode(node); else element(node);
    }
  }
  const menus = new Set();
  function repaint() {
    document.documentElement.lang = language;
    if (document.body) scan(document.body);
    if (document.querySelector("title")) scan(document.querySelector("title"));
    for (const date of document.querySelectorAll("time[data-date-only][datetime]")) {
      const formatted = new Date(date.dateTime).toLocaleDateString(language);
      if (date.textContent !== formatted) date.textContent = formatted;
    }
    for (const menu of menus) { if (menu.isConnected) updateMenu(menu); else menus.delete(menu); }
  }
  let desktopConnected = false;
  let choiceRevision = 0;
  let writeQueue = Promise.resolve();
  const desktopURL = "/api/v1/desktop/language";
  function saveDesktop(value) {
    writeQueue = writeQueue.catch(() => {}).then(() => fetch(desktopURL, {
      method: "POST", headers: {"Content-Type": "application/json", "X-Library-Request": "1"},
      body: JSON.stringify({language: value})
    })).catch(() => {});
  }
  async function connectDesktop() {
    if (!["localhost", "127.0.0.1"].includes(location.hostname) || !location.protocol.startsWith("http")) return;
    const revision = choiceRevision;
    try {
      const response = await fetch(desktopURL, {cache: "no-store"});
      if (!response.ok) return;
      const result = await response.json();
      if (!["en", "zh-CN"].includes(result.language)) return;
      desktopConnected = true;
      if (revision !== choiceRevision) return saveDesktop(language);
      if (language !== result.language) {
        setLanguage(result.language, false);
        try { localStorage.setItem(key, language); } catch {}
      }
    } catch {} // Offline pages keep the browser's own preference.
  }
  function rememberWebLanguage() {
    if (location.protocol === "http:" || location.protocol === "https:") {
      document.cookie = "lancove_language=" + language + "; Path=/; SameSite=Strict";
    }
  }
  function setLanguage(value, persist = true) {
    if (!["en", "zh-CN"].includes(value)) return;
    language = value;
    rememberWebLanguage();
    if (persist) {
      choiceRevision++;
      try { localStorage.setItem(key, value); } catch {}
      if (desktopConnected) saveDesktop(value);
    }
    repaint();
    document.dispatchEvent(new CustomEvent("lancove:languagechange", {detail: {language}}));
  }
  window.LanCoveI18n = {
    get language() { return language; }, t:translate, setLanguage,
    register(entries) {
      for (const [source, english] of Object.entries(entries)) {
        catalog.set(source, english);
        // Alias only registered interface phrases. Captured names, tags and paths
        // are never normalized. An explicit translation always takes precedence.
        if (source.includes("素材")) {
          terminologyAliases.set(source.replaceAll("素材","资产"), source);
          terminologyAliases.set(source.replaceAll("素材库","资料库").replaceAll("素材","资产"), source);
        }
      }
      if (observer) repaint();
    },
    registerPatterns(entries) { patterns.push(...entries); if(observer) repaint(); }
  };
  function updateMenu(menu) {
    const summary = menu.querySelector("summary");
    summary.querySelector("span").textContent = language === "en" ? "EN" : "简中";
    summary.title = summary.ariaLabel = language === "en" ? "Language" : "语言";
    for (const button of menu.querySelectorAll("button")) button.setAttribute("aria-pressed", String(button.lang===language));
  }
  function addMenu(host) {
    if (!host || host.querySelector(":scope > [data-lc-language]")) return;
    const menu = document.createElement("details");
    menu.setAttribute("data-lc-language","");
    menu.innerHTML = '<summary><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></svg><span aria-hidden="true"></span></summary><div><button type="button" lang="zh-CN">简体中文</button><button type="button" lang="en">English</button></div>';
    host.append(menu); menus.add(menu); updateMenu(menu);
    menu.onclick = event => {
      const button = event.target.closest("button");
      if (button) { setLanguage(button.lang); menu.open=false; menu.querySelector("summary").focus(); }
    };
    menu.onkeydown = event => { if(event.key==="Escape" && menu.open){event.stopPropagation();menu.open=false;menu.querySelector("summary").focus();} };
  }
  window.addEventListener("storage", e => { if(e.key===key || e.key===null) setLanguage(e.newValue==="en"?"en":"zh-CN",false); });
  document.addEventListener("click", e => { for(const menu of menus) if(!menu.contains(e.target)) menu.open=false; });
  document.documentElement.lang = language;
  rememberWebLanguage();
  window.addEventListener("focus", () => { if (desktopConnected) writeQueue.then(connectDesktop); });
  document.addEventListener("DOMContentLoaded", () => {
    const host=document.querySelector(".studio-header,.mastin,body > header,.manual-header,body > main > header") || document.body;
    addMenu(host);
    connectDesktop();
    if (location.protocol === "http:" || location.protocol === "https:") {
      fetch("/static/errors-en.json").then(r => r.ok ? r.json() : {}).then(entries => {
        for (const [zh, en] of Object.entries(entries)) errorSources.set(en, zh);
        window.LanCoveI18n.register(entries);
      }).catch(() => {});
    }
    repaint();
    observer = new MutationObserver(records => {
      for (const record of records) {
        if (record.type==="attributes" && record.attributeName==="open") {
          if(record.target.matches("dialog[open]")) addMenu(record.target);
        } else if (record.type==="attributes") element(record.target);
        else if(record.type==="characterData") { if(language==="en") textNode(record.target); }
        else {
          if(language==="en") for(const node of record.addedNodes) scan(node);
          if(record.target.matches?.("dialog[open]")) addMenu(record.target);
        }
      }
    });
    observer.observe(document.documentElement, {subtree:true, childList:true, characterData:true, attributes:true, attributeFilter:[...attributes,"open"]});
  });
})();
