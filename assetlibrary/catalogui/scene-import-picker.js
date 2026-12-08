
  const keyOf = path => JSON.stringify(path);
  const pathText = path => path.join(" / ");
  const folderIcon = '<svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"><path d="M2.5 5c0-.9.6-1.5 1.5-1.5h3.5l2 2h6.5c.9 0 1.5.6 1.5 1.5v7.4c0 .9-.6 1.6-1.5 1.6H4c-.9 0-1.5-.7-1.5-1.6z"/></svg>';
  const caret = '<svg aria-hidden="true" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m6 4 4 4-4 4"/></svg>';

  export function openPlacePicker({kind, mode, folders, currentPath = [], onApply, opener}) {
    const creating = mode === "create";
    const noun = kind === "scenes" ? "场景组" : "资产组";
    const title = (creating ? "新建" : "选择") + noun;
    const rootName = creating ? "顶层（无上级组）" : "未分组";
    const known = new Map(), byId = new Map(folders.map(f => [f.id, f]));
    function folderPath(folder) {
      if (Array.isArray(folder.path)) return folder.path;
      const parts = [], visited = new Set();
      for (let f = folder; f && !visited.has(f.id); f = byId.get(f.parent)) {
        parts.unshift(f.name); visited.add(f.id);
      }
      return parts;
    }
    const root = {path: [], children: new Map()};
    for (const folder of folders) {
      let node = root;
      for (const name of folderPath(folder)) {
        if (!node.children.has(name)) {
          const child = {path: [...node.path, name], children: new Map()};
          node.children.set(name, child); known.set(keyOf(child.path), child);
        }
        node = node.children.get(name);
      }
    }
    let selected = known.has(keyOf(currentPath)) ? [...currentPath] : [];
    const dialog = document.createElement("dialog");
    dialog.className = "place-picker";
    dialog.setAttribute("aria-labelledby", "place-picker-title");
    dialog.innerHTML = '<form class="pp-form"><header class="pp-head"><h2 id="place-picker-title"></h2><button class="imp-x" type="button" data-dismiss aria-label="关闭">×</button></header><div class="pp-main">'+
      (creating ? '<label class="pp-label">新组名称<input class="pp-input pp-name" required maxlength="100" autocomplete="off" placeholder="输入组名"></label>' : '')+
      '<label class="pp-label"><span class="pp-prompt"></span><input type="search" class="pp-input pp-search" placeholder="搜索分组" aria-label="搜索分组"></label><div class="pp-browser"><ul class="pp-list"></ul><div class="pp-empty" hidden>没有找到匹配的分组</div></div><div class="pp-trail"><span></span><strong></strong></div></div><footer class="pp-foot"><button type="button" class="secondary" data-dismiss>取消</button><button class="primary" type="submit"></button></footer></form>';
    dialog.querySelector("h2").textContent = title;
    dialog.querySelector(".pp-prompt").textContent = creating ? "选择上级组" : "已有分组";
    dialog.querySelector(".pp-trail span").textContent = creating ? "新组位置" : "已选位置";
    dialog.querySelector("[type=submit]").textContent = creating ? "使用新组" : "使用此位置";
    const list = dialog.querySelector(".pp-list"), search = dialog.querySelector(".pp-search");
    const nameField = dialog.querySelector(".pp-name"), empty = dialog.querySelector(".pp-empty");
    const trail = dialog.querySelector(".pp-trail strong");
    const expanded = new Set(selected.map((_, i) => keyOf(selected.slice(0, i + 1))));
    function refreshChoice() {
      for (const b of list.querySelectorAll(".pp-choice")) b.setAttribute("aria-pressed", String(b.dataset.key === keyOf(selected)));
      const name = nameField?.value.trim();
      trail.translate=!(name || selected.length);
      trail.translate = !name && !selected.length;
      trail.textContent = pathText(name ? [...selected,name] : selected) || rootName;
      nameField?.setCustomValidity("");
    }
    function render() {
      list.replaceChildren();
      const query = search.value.trim().toLocaleLowerCase();
      const hasMatch = path => pathText(path).toLocaleLowerCase().includes(query);
      function row(node, host, showRoot = false) {
        const li = document.createElement("li"), line = document.createElement("div");
        line.className = "pp-row"; li.append(line); host.append(li);
        const key = keyOf(node.path), full = pathText(node.path);
        const name = showRoot ? rootName : node.path.at(-1);
        const branch = !showRoot && !query && node.children.size > 0;
        let sub;
        if (branch) {
          const toggle = document.createElement("button");
          toggle.type = "button"; toggle.className = "pp-toggle"; toggle.innerHTML = caret;
          const setOpen = open => {
            toggle.setAttribute("aria-expanded", String(open));
            toggle.setAttribute("aria-label", (open ? "收起 " : "展开 ") + full);
            sub.hidden = !open;
            if (open) expanded.add(key); else expanded.delete(key);
          };
          sub = document.createElement("ul"); li.append(sub);
          setOpen(expanded.has(key));
          toggle.onclick = () => setOpen(sub.hidden);
          line.append(toggle);
        } else {
          const gap = document.createElement("span"); gap.className = "pp-gap"; line.append(gap);
        }
        const choice = document.createElement("button");
        choice.type = "button"; choice.className = "pp-choice"; choice.dataset.key = key;
        choice.translate=showRoot;
        choice.innerHTML = folderIcon;
        const text = document.createElement("span"); text.textContent = query && full ? full : name;
        choice.append(text); choice.title = full || rootName;
        choice.setAttribute("aria-label", full || rootName);
        choice.onclick = () => { selected = node.path; refreshChoice(); };
        line.append(choice);
        if (sub) for (const child of sorted(node)) row(child, sub);
      }
      function sorted(node) {
        return [...node.children.values()].sort((a,b) => a.path.at(-1).localeCompare(b.path.at(-1), "zh-CN"));
      }
      if (!query || rootName.includes(query)) row(root, list, true);
      if (!query) for (const child of sorted(root)) row(child, list);
      else for (const node of known.values()) if (hasMatch(node.path)) row(node, list);
      empty.hidden = list.children.length > 0;
      refreshChoice();
    }
    search.oninput = render;
    if (nameField) nameField.oninput = refreshChoice;
    for (const cancel of dialog.querySelectorAll("[data-dismiss]")) cancel.onclick = () => dialog.close();
    dialog.querySelector("form").onsubmit = event => {
      event.preventDefault();
      if (event.submitter !== dialog.querySelector("[type=submit]") || document.activeElement === search) return;
      let path = [...selected];
      if (creating) {
        const name = nameField.value.trim();
        const parent = known.get(keyOf(selected)) || root;
        const duplicate = [...parent.children.keys()].some(s => s.normalize("NFC").toLocaleLowerCase() === name.normalize("NFC").toLocaleLowerCase());
        nameField.setCustomValidity(!name ? "请输入新组名称。" : duplicate ? "该上级组中已有同名分组。请选择已有组或换个名称。" : /[\\/]/.test(name) ? "组名不能包含路径分隔符。" : "");
        if (!nameField.reportValidity()) return;
        path.push(name);
      }
      dialog.close();
      onApply(path);
    };
    dialog.addEventListener("close", () => {
      dialog.remove();
      if (opener?.isConnected) opener.focus({preventScroll:true});
      else if (document.activeElement === document.body) document.querySelector('#scene-import-dialog[open] [data-cmd=commit]')?.focus();
    }, {once:true});
    render();
    document.body.append(dialog);
    dialog.showModal();
    (nameField || search).focus();
  };
