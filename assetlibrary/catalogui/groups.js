import {escape as h, folderPath, folderTrail} from "./common.js";

const storageKey = "asset-team.group-branches";
let expansion = {};
try {
  const saved = JSON.parse(sessionStorage.getItem(storageKey));
  if (saved && typeof saved === "object") expansion = saved;
} catch { /* The tree also works when tab storage is unavailable. */ }
let previousSelection;

const branchColors = ["#1769d5","#d54b30","#7650cb","#137e92","#ba3772","#a56806","#4a56c7","#9c4252"];
const validColor = /^#[a-f0-9]{6}$/i;

export function groupColors(info) {
  const groups = [...info.folders].sort((a,b)=>(a.color_order??0)-(b.color_order??0)||a.id.localeCompare(b.id));
  const used = new Set(groups.filter(f=>validColor.test(f.color)).map(f=>f.color.toLowerCase()));
  const colors = new Map();
  let slot=0;
  for(const group of groups){
    const custom=folderTrail(info,group.id).findLast(f=>validColor.test(f.color));
    let color=custom?.color || group.automatic_color;
    if(!color){
      do {
        color=branchColors[slot] ?? 'hsl('+Math.round(slot*137.508)%360+' 66% 48%)';
        slot++;
      } while(used.has(color) && slot<branchColors.length+360);
      used.add(color);
    }
    colors.set(group.id,color);
  }
  return colors;
}

export function groupTree(info, selected, href) {
  const children = new Map();
  for (const group of info.folders) {
    if (!children.has(group.parent)) children.set(group.parent, []);
    children.get(group.parent).push(group);
  }
  const colors = groupColors(info);
  const ancestors = new Set(folderTrail(info,selected).slice(0,-1).map(f=>f.id));
  if (previousSelection !== selected) {
    for (const id of ancestors) expansion[id] = true;
  }
  previousSelection = selected;
  const initiallyOpen = info.folders.length <= 18;

  function entries(parentId, depth) {
    return (children.get(parentId) || []).map(group => {
      const {id, name} = group;
      const branch = children.has(id);
      const open = expansion[id] ?? initiallyOpen;
      const controls = "children-" + id;
      const button = branch
        ? '<button type="button" class="tree-toggle" id="toggle-' + h(id) + '" data-branch="' + h(id) + '" data-name="' + h(name) +
          '" aria-expanded="' + open + '" aria-controls="' + h(controls) + '" aria-label="' + (open ? "收起" : "展开") + h(name) +
          '"><i aria-hidden="true"></i></button>'
        : '<span class="tree-end" aria-hidden="true"></span>';
      const link = '<a class="tree-link" id="scope-' + h(id) + '" data-scope="' + h(id) +
        '" href="' + h(href(id)) + '" title="' + h(folderPath(info, id)) + '"' +
        (id === selected ? ' aria-current="page"' : "") + '>' + h(name) + '</a>';
      const sublist = branch ? '<ul id="' + h(controls) + '"' + (open ? "" : " hidden") + '>' + entries(id, depth + 1) + '</ul>' : "";
      return '<li style="--level:' + depth + ';--group-color:' + colors.get(id) + '"><div class="tree-row' +
        (ancestors.has(id) ? " in-path" : "") + (id === selected ? " selected" : "") + '">' +
        button + link + (info.can_manage && info.features?.includes("batch_trash")
          ? '<button type="button" class="group-more" aria-label="资产组操作" title="资产组操作" aria-haspopup="menu" aria-expanded="false" data-group-menu="'+h(id)+'"><svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><circle cx="3" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="13" cy="8" r="1.4"/></svg></button>' : "") +
        '</div>' + sublist + '</li>';
    }).join("");
  }

  return '<ul class="group-tree" aria-label="资产组">' + entries(null, 0) + '</ul>';
}

export function toggleBranch(button) {
  const open = button.getAttribute("aria-expanded") !== "true";
  const subtree = document.getElementById(button.getAttribute("aria-controls"));
  subtree.hidden = !open;
  button.setAttribute("aria-expanded", String(open));
  button.setAttribute("aria-label", (open ? "收起" : "展开") + button.dataset.name);
  expansion[button.dataset.branch] = open;
  try { sessionStorage.setItem(storageKey, JSON.stringify(expansion)); } catch { /* Optional persistence. */ }
}
