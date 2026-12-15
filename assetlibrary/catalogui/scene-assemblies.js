// The placements in scene/1 stay in world coordinates for existing readers.
// An assembly stores identity, a persistent pivot and explicit membership only.
export function assemblyTree(instances){
  const groups=new Map(),parent=new Map();
  function get(id){return groups.get(id)||instances.get(id);}
  function ancestors(id){
    const path=[];
    while(parent.has(id)){id=parent.get(id);path.unshift(id);}
    return path;
  }
  function children(id){
    if(id)return groups.get(id).members.map(get);
    return [...groups.values(),...instances.values()].filter(item=>!parent.has(item.id));
  }
  function descendants(id){
    const result=[];
    function visit(uid){
      for(const child of groups.get(uid)?.members||[]){result.push(get(child));visit(child);}
    }
    visit(id);return result;
  }
  function leaves(id){
    return groups.has(id)?descendants(id).filter(item=>instances.has(item.id)):[instances.get(id)];
  }
  function reset(rows=[]){
    const next=new Map(),links=new Map();
    if(!Array.isArray(rows)||rows.length>512)throw Error("组合清单无效");
    for(const g of rows){
      if(!g||typeof g.id!=="string"||!g.id||next.has(g.id)||instances.has(g.id)
          ||typeof g.name!=="string"||!g.name.trim()||!Array.isArray(g.members)||!g.members.length
          ||![g.position,g.rotation].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite)))
        throw Error("组合信息无效");
      next.set(g.id,g);
      for(const id of g.members){
        if(links.has(id))throw Error("组合成员重复");
        links.set(id,g.id);
      }
    }
    for(const id of links.keys()){
      if(!next.has(id)&&!instances.has(id))throw Error("组合缺少成员");
      let node=id,depth=next.has(id)?1:0;
      while(links.has(node)){
        node=links.get(node);
        if(++depth>16)throw Error("组合存在循环或超过 16 层");
      }
    }
    groups.clear();parent.clear();
    for(const [key,g] of next)groups.set(key,g);
    for(const [key,g] of links)parent.set(key,g);
  }
  function replace(container,ids,replacements){
    const g=groups.get(container);
    if(!g)return;
    const pos=g.members.findIndex(id=>ids.includes(id));
    g.members=g.members.filter(id=>!ids.includes(id));
    g.members.splice(pos,0,...replacements);
  }
  function combine(group){
    const owner=parent.get(group.members[0]);
    if(group.members.some(id=>parent.get(id)!==owner))throw Error("请选择同一级的成员");
    const rows=Array.from(groups.values(),g=>g.id===owner?{...g,members:[...g.members]}:g);
    const container=rows.find(g=>g.id===owner);
    if(container){
      const ids=new Set(group.members),pos=container.members.findIndex(id=>ids.has(id));
      container.members=container.members.filter(id=>!ids.has(id));
      container.members.splice(pos,0,group.id);
    }
    reset([...rows,group]);
  }
  function dissolve(id){
    const group=groups.get(id);
    replace(parent.get(id),[id],group.members);
    groups.delete(id);reset([...groups.values()]);
  }
  function detach(id){
    const owner=parent.get(id);
    if(!owner)return;
    const g=groups.get(owner);
    g.members=g.members.filter(key=>key!==id);
    parent.delete(id);
    if(!g.members.length){groups.delete(owner);detach(owner);}
  }
  function append(id,owner){
    if(owner){groups.get(owner).members.push(id);parent.set(id,owner);}
  }
  // Resolve a mesh hit to the direct child of the active editing level.
  function pick(id,scope){
    const path=[...ancestors(id),id];
    return path[path.indexOf(scope)+1]||id;
  }
  return {groups,parent,get,ancestors,children,descendants,leaves,reset,combine,dissolve,detach,append,pick};
}
