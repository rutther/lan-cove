// One navigation model for the catalog, works and library settings.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const header = $('.studio-header');
  if (!header || !$('.layout, .work-main, .access-page')) return;
  const en = () => document.documentElement.lang.startsWith('en');
  const t = (zh, english) => en() ? english : zh;
  const paths = {
    assets:'M3 4h7v7H3zm11 0h7v7h-7zM3 15h7v6H3zm11 0h7v6h-7z',
    works:'M3 7h18v14H3z M7 7V4h10v3 M3 12h18m-11 0v2h4v-2',
    storage:'M3 14l3-9h12l3 9v5H3z M3 14h18 M6 16.5h1m3 0h1',
    scene:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10',
    setup:'M4 7h4m4 0h8M4 17h8m4 0h4M8 4h4v6H8zM12 14h4v6h-4z',
    command:'M4 5h16v14H4zM7 9l3 3-3 3m6 0h4',
    find:'M16 16l5 5M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0',
    arrow:'M5 12h14m-6-6 6 6-6 6',
    trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
    shield:'M12 3 4 6v6q1 6 8 10 7-4 8-10V6ZM9 12l2 2 4-4',
    plus:'M5 12h14M12 5v14', help:'M21 12A9 9 0 1 1 3 12a9 9 0 1 1 18 0M9 9a3 3 0 1 1 4 2.8q-1 .5-1 2M12 17v-.3'
  };
  function glyph(name) {
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('class','wb-icon');
    svg.setAttribute('aria-hidden','true');
    svg.setAttribute('viewBox','0 0 24 24');
    const path=document.createElementNS(svg.namespaceURI,'path');
    path.setAttribute('d',paths[name]);
    svg.append(path);
    return svg;
  }
  const node=(tag,cls,label='')=>Object.assign(document.createElement(tag),{className:cls,textContent:label});
  const access='/library-ui/access.html';
  const settings=!!$('.access-page');
  const catalog=!!$('#workspace');
  const works=!!$('.work-main');
  const nav=$('.studio-nav') || node('nav','studio-nav');
  if (!nav.parentNode) {
    nav.ariaLabel=t('工作区','Workspace');
    for(const [name,url] of [[t('资产','Assets'),'/library/'],[t('作品','Works'),'/works/'],[t('存储','Storage'),access+'#storage']]){
      nav.append(Object.assign(node('a','',name),{href:url}));
    }
    header.append(nav);
  }
  // The catalog already has both collections in its group navigator.
  const projects=$('a[href="/works/"]',nav);
  const disk=$('a[href="/library-ui/storage.html"],a[href$="#storage"]',nav);
  const narrow=matchMedia('(max-width:700px)');
  const assets=$('a[href="/library/"]',nav) || Object.assign(node('a','',t('资产','Assets')),{href:'/library/'});
  const scene=Object.assign(node('a','',t('场景','Scenes')),{href:catalog?'#/?kind=scene':'/library/#/?kind=scene'});
  projects.before(assets,scene);
  const manage=Object.assign(node('a','',t('设置','Settings')),{href:access+'#keys'});
  nav.append(manage);
  const links={assets,scene,works:projects,storage:disk,setup:manage};
  for(const [icon,link] of Object.entries(links))link.prepend(glyph(icon));
  function current() {
    if(settings) {
      const stored=location.hash.startsWith('#storage');
      document.body.classList.toggle('in-storage',stored);
    }
    assets.hidden=scene.hidden=catalog&&!narrow.matches;
    if(settings)disk.hidden=!narrow.matches;
    const route=location.hash.startsWith('#/a/')?history.state?.assetList||location.hash:location.hash;
    const [path,query]=route.split('?');
    const params=new URLSearchParams(query);
    const inScenes=path==='#/local-scenes'||params.get('kind')==='scene';
    const collection=catalog&&narrow.matches&&params.get('trash')!=='1'?(inScenes?scene:assets):null;
    const active=settings?(!disk.hidden&&location.hash.startsWith('#storage')?disk:manage):works?projects:collection;
    for(const link of nav.children){
      if(link===active)link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    }
    manage.hidden=catalog?$('#key-management').hidden:settings?$('#owner').hidden:!works;
  }
  const language=new MutationObserver(()=>{
    assets.lastChild.textContent=t('资产','Assets');
    scene.lastChild.textContent=t('场景','Scenes');
    manage.lastChild.textContent=t('设置','Settings');
    opener.ariaLabel=input.ariaLabel=opener.querySelector('span').textContent=t('快速前往','Go to');
    input.placeholder=t('搜索页面和操作','Find pages and actions');
  });
  language.observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  current();
  narrow.addEventListener('change',current);
  addEventListener('hashchange',current);
  // Catalog detail and filter changes may use pushState or replaceState.
  if(catalog)new MutationObserver(current).observe($('#workspace'),{childList:true});
  const guard=$('#key-management, #owner');
  if(guard)new MutationObserver(current).observe(guard,{attributes:true,attributeFilter:['hidden']});
  document.body.classList.add('wb');

  const opener=node('button','jump-open');
  opener.type='button';
  opener.ariaLabel=t('快速前往','Go to');
  opener.title=opener.ariaLabel+' (Ctrl Shift K)';
  opener.setAttribute('aria-haspopup','dialog');
  opener.append(glyph('command'),node('span','',opener.ariaLabel),node('kbd','',navigator.platform.includes('Mac')?'⇧ ⌘ K':'Ctrl ⇧ K'));
  ($('.local-indicator')||$('.search')||nav).after(opener);
  const box=node('dialog','jump-box');
  box.ariaLabel=opener.ariaLabel;
  const input=node('input','jump-input');
  input.placeholder=t('搜索页面和操作','Find pages and actions');
  input.ariaLabel=input.placeholder;
  const top=node('div','jump-top'), close=node('button','jump-close','Esc');
  top.append(glyph('find'),input,close);
  const list=node('div','jump-list');
  const footer=node('div','jump-foot',t('↑ ↓  选择　 ↵  打开','↑ ↓  Select　 ↵  Open'));
  box.append(top,list,footer);
  document.body.append(box);
  close.onclick=()=>box.close();
  box.addEventListener('click',e=>{if(e.target===box)box.close()});
  let items=[],selected=0;
  function highlight(index) {
    if(!items.length)return;
    selected=(index+items.length)%items.length;
    items.forEach((el,i)=>el.classList.toggle('chosen',i===selected));
    items[selected].scrollIntoView({block:'nearest'});
    footer.textContent=items[selected].textContent+'　 ·　'+t('↑ ↓  选择　 ↵  打开','↑ ↓  Select　 ↵  Open');
  }
  function filter() {
    list.replaceChildren();
    items=[];
    const query=input.value.trim().toLowerCase();
    function add(icon,text,action){
      if(!text.toLowerCase().includes(query))return;
      const el=node('button','jump-row');
      const index=items.length;
      el.append(glyph(icon),node('span','',text),glyph('arrow'));
      el.onclick=()=>{box.close();action()};
      el.onfocus=()=>highlight(index);
      items.push(el);
      list.append(el);
    }
    if(catalog){
      add('find',t('搜索资产','Search assets'),()=>$('#search').focus());
      add('assets',t('全部资产','All assets'),()=>location.assign('/library/'));
      add('scene',t('全部场景','All scenes'),()=>location.assign('#/?kind=scene'));
      const bin=$('#recycle-bin');
      if(!bin.hidden)add('trash',t('回收站','Recycle bin'),()=>bin.click());
    }
    for(const [icon,link] of Object.entries(links)){
      if(catalog&&(link===assets||link===scene))continue;
      if(!link.hidden&&getComputedStyle(link).display!=='none')add(icon,link.textContent.trim(),()=>link.click());
    }
    if(!manage.hidden && !works){
      for(const [hash,zh,english] of [['account','主账号管理','Owner account'],['share','共享访问','Sharing'],['display','三维显示','3D display'],['api','览库 API','API'],['updates','软件版本更新','Software updates'],['storage/receive','导入场景包','Import scene package'],['storage/import','添加模型或文件','Add models or files']]){
        if(settings&&(hash==='account'?$('#account-link').hidden:$('#settings-nav a[href="#'+hash.split('/')[0]+'"]')?.hidden))continue;
        add(hash.startsWith('storage')?'storage':'setup',t(zh,english),()=>location.assign(access+'#'+hash));
      }
    }
    if(!items.length)list.append(node('p','',t('找不到这个入口，试试其他关键词','Try another keyword')));
    footer.textContent='';
    highlight(0);
  }
  input.oninput=filter;
  opener.setAttribute("aria-keyshortcuts","Control+Shift+K Meta+Shift+K");
  input.onkeydown=e=>{
    if(e.isComposing)return;
    if(e.key==='Enter')items[selected]?.click();
    if(['ArrowUp','ArrowDown'].includes(e.key)){
      e.preventDefault();
      highlight(selected+(e.key==='ArrowDown'?1:-1));
    }
  };
  opener.onclick=()=>{input.value='';box.showModal();filter();input.focus()};
  document.addEventListener('keydown',e=>{
    if(e.target.closest?.('.jump-box'))e.stopPropagation();
    if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='k'&&!e.altKey&&!e.isComposing){
      if($('dialog[open]')&&!box.open)return;
      e.preventDefault();
      if(box.open)box.close();else opener.click();
    }
  });
  if(settings){
    const explain=(target,zh,english)=>{
      const parent=$(target);
      if(!parent)return;
      const help=node('details','wb-help');
      const toggle=node('summary','');
      toggle.ariaLabel=t('了解更多','Learn more');
      toggle.append(glyph('help'));
      help.append(toggle,node('div','',t(zh,english)));
      parent.append(help);
      document.addEventListener('click',e=>{if(!help.contains(e.target))help.open=false});
      help.onkeydown=e=>{if(e.key==='Escape'){help.open=false;toggle.focus()}};
    };
    explain('#create h1','密钥只授予指定范围的访问权限。需要远程管理整个资料库时，请使用主账号。','Keys grant limited access. Use the owner account for full remote management.');
    explain('#raster-preference legend','拿不准时选自动测速。下方可检测这台设备的实际表现。','Start with automatic selection. Test performance on this device below.');
  }
})();