import {fixtureNames,maxFixtures} from './scene-lights.js';

export function connectLightPanel(getView, onOpen, takePhoto, settings) {
  const $ = id => document.getElementById(id);
  const rig=()=>getView().lamps;
  const toggle=$('lighting'), editor=$('lampEditor');
  const sheet=$('lightSheet'), hint=$('placeHint'), menu=$('addTypes');
  let open=false, placing=false, positionTab=false;
  const controls=[];
  const fields=[
    ['power','亮度','%',0,250,1],['kelvin','色温','K',2700,10000,50],
    ['width','灯面宽度','m',.25,10,.05,'area'],['beam','光束角','°',5,120,1,'spot'],
    ['range','照明半径','m',1,60,.5,'point'],['height','相对高度','m',-12,18,.1],
    ['distance','水平距离','m',0,24,.1],['angle','水平方位','°',-180,180,1]
  ];
  function afterEdit(){if(rig().original)rig().compare(false);}
  function readout(value,step){return String(Number(value.toFixed(step<1?2:0)));}
  function sliderField([key,title,unit,min,max,step,type]){
    const container=document.createElement('div');container.className='studio-field';
    const label=document.createElement('label'),valueBox=document.createElement('div');
    const number=document.createElement('input'),range=document.createElement('input'),unitLabel=document.createElement('span');
    range.type='range';number.type='number';range.id='adjust-'+key;number.id='value-'+key;label.htmlFor=range.id;label.textContent=title;
    number.setAttribute('aria-label',title+'数值');range.step=number.step=step;
    number.min=range.min=min;number.max=range.max=max;unitLabel.textContent=unit;valueBox.className='value-box';
    valueBox.append(number,unitLabel);container.append(label,valueBox,range);
    let before=null;
    range.onpointerdown=()=>{before=rig().snapshot();};
    function finish(){
      if(before!==null){rig().checkpoint(before);before=null;updateHistory();}
    }
    range.oninput=()=>{
      afterEdit();const value=range.valueAsNumber;rig().edit({[key]:value},before===null);
      number.value=readout(value,step);updateHistory();updatePreview();
    };
    range.onchange=range.onpointerup=range.onpointercancel=range.onblur=finish;
    number.onchange=()=>{
      if(Number.isFinite(number.valueAsNumber)){
        const bounded=Math.min(+number.max,Math.max(+number.min,number.valueAsNumber));
        afterEdit();rig().edit({[key]:bounded});
      }
      refresh();
    };
    const where=['height','distance','angle'].includes(key)?'positionFields':'lightFields';
    $(where).append(container);controls.push({key,min,max,step,type,container,range,number});
  }
  fields.forEach(sliderField);
  function updateHistory(){$('undoLamp').disabled=!rig().canUndo;$('redoLamp').disabled=!rig().canRedo;}
  function updatePreview(){
    $('baseLook').setAttribute('aria-pressed',rig().original);
    $('litLook').setAttribute('aria-pressed',!rig().original);
    $('showHandles').setAttribute('aria-pressed',rig().guides);$('showHandles').disabled=rig().original||!rig().entries.length;
    $('allLamps').setAttribute('aria-pressed',rig().solo===null);
    $('soloLamp').setAttribute('aria-pressed',rig().solo!==null);
  }
  function tabs(pos){
    positionTab=pos;$('positionFields').hidden=$('positionActions').hidden=!pos;$('lightFields').hidden=pos;
    $('tabLight').setAttribute('aria-pressed',!pos);$('tabPosition').setAttribute('aria-pressed',pos);
    $('spotShadowRow').hidden=pos||rig().active?.type!=='spot';
  }
  function setMenu(on){menu.hidden=!on;$('addMenu').setAttribute('aria-expanded',on);}
  function syncView(view){
    view.placeLamp(placing);view.lightingMode(open);view.lamps.editing(open && !placing);
  }
  function layout(){
    sheet.hidden=!open;sheet.classList.toggle('picking',placing);
    $('lightPreview').hidden=!open;hint.hidden=!placing;toggle.setAttribute('aria-expanded',open);
    syncView(getView());
  }
  function show(on){
    open=on;placing=false;setMenu(false);
    if(on)onOpen();
    layout();refresh();
  }
  const rows=new Map();
  function updateList(){
    for(const [id,row] of rows)if(!rig().entries.some(l=>l.id===id)){row.remove();rows.delete(id);}
    for(const lamp of rig().entries){
      let row=rows.get(lamp.id);
      if(!row){
        row=document.createElement('div');row.className='fixture-row';
        const select=document.createElement('button'),icon=document.createElement('i'),copy=document.createElement('span');
        copy.append(document.createElement('strong'),document.createElement('small'));select.append(icon,copy);select.type='button';
        select.onclick=()=>{rig().select(lamp.id);refresh();};
        const on=document.createElement('button');on.type='button';on.className='fixture-power';
        on.setAttribute('role','switch');
        on.innerHTML='<i aria-hidden="true"></i>';on.onclick=()=>{afterEdit();rig().toggle(lamp.id);refresh();};
        row.append(select,on);rows.set(lamp.id,row);$('lampList').append(row);
      }
      row.dataset.type=lamp.type;row.classList.toggle('current',rig().active?.id===lamp.id);
      row.classList.toggle('off',rig().solo===null ? !lamp.enabled : rig().solo!==lamp.id);
      const [select,on]=row.children;
      select.setAttribute('aria-pressed',rig().active?.id===lamp.id);select.querySelector('strong').textContent=lamp.name;
      select.querySelector('small').textContent=fixtureNames[lamp.type]+(rig().solo===lamp.id?' · 单灯预览':'');
      on.setAttribute('aria-label',lamp.name+'电源');on.setAttribute('aria-checked',lamp.enabled);on.title=(lamp.enabled?'关闭':'打开')+lamp.name;
    }
  }
  function refresh(){
    updateList();const l=rig().active,n=rig().entries.length;
    $('rigCount').textContent=String(n);$('lampCount').textContent=n;$('lampCount').hidden=!n;$('emptyRig').hidden=!!n;editor.hidden=!l;
    $('transfer-light').textContent=n?'导出布光文件':'载入布光文件';
    $('light-error').hidden=true;
    const full=n>=maxFixtures;
    $('addMenu').disabled=full;
    $('addMenu').title=full?'每个场景最多 32 盏灯':'';
    $('soloControls').hidden=!l;
    for(const [id,action] of [['duplicateLamp','复制'],['removeLamp','移除']]){
      const b=$(id);b.disabled=!l||(full&&id==='duplicateLamp');b.title=full&&id==='duplicateLamp'?'每个场景最多 32 盏灯':l?action+'「'+l.name+'」':action+'选中灯具';b.setAttribute('aria-label',b.title);
    }
    $('lampHelp').hidden=!n;$('lampHelp').textContent=l?.type==='point'?'拖动视口中的点光源，移动补光位置。':'拖动视口中的灯具移动灯位，拖动照射点瞄准设备。';
    updateHistory();updatePreview();if(!l)return;
    $('fixtureType').textContent=fixtureNames[l.type];
    $('soloLamp').title='仅预览「'+l.name+'」的灯光';
    if(document.activeElement!==$('lampName'))$('lampName').value=l.name;
    $('soloLamp').setAttribute('aria-pressed',rig().solo===l.id);$('aimLamp').hidden=l.type==='point';
    $('spotShadowRow').hidden=positionTab||l.type!=='spot';$('spotShadow').checked=l.shadow;
    for(const c of controls){
      c.container.hidden=!!c.type && l.type!==c.type;
      const value=l[c.key];
      c.range.min=c.number.min=Math.min(c.min,Math.floor(value));c.range.max=c.number.max=Math.max(c.max,Math.ceil(value));
      c.range.value=value;c.number.value=readout(value,c.step);
    }
  }
  function selectType(type){
    getView().addLamp(type);setMenu(false);tabs(false);refresh();
  }
  $('addMenu').onclick=()=>setMenu(menu.hidden);
  for(const b of menu.querySelectorAll('[data-lamp]'))b.onclick=()=>selectType(b.dataset.lamp);
  $('starter').onclick=()=>{selectType('duo');getView().frameLights();};
  $('tabPosition').onclick=()=>tabs(true);$('tabLight').onclick=()=>tabs(false);
  $('lampName').onchange=e=>{
    const name=e.target.value.trim();if(name)rig().edit({name});
    e.target.value=rig().active.name;refresh();
  };
  $('lampName').onkeydown=e=>{if(e.key==='Enter')e.target.blur();};
  $('soloLamp').onclick=()=>{if(rig().solo!==rig().active?.id)rig().isolate();else if(rig().original)rig().compare(false);refresh();};
  $('allLamps').onclick=()=>{if(rig().solo!==null)rig().isolate();else if(rig().original)rig().compare(false);refresh();};
  $('spotShadow').onchange=e=>{afterEdit();rig().edit({shadow:e.target.checked});refresh();};
  $('duplicateLamp').onclick=()=>{afterEdit();rig().duplicate();refresh();};
  $('removeLamp').onclick=()=>{rig().remove();refresh();if(!rig().active)$('addMenu').focus();};
  function history(back){rig().history(back,settings);placing=false;layout();refresh();}
  $('undoLamp').onclick=()=>history(true);$('redoLamp').onclick=()=>history(false);
  $('baseLook').onclick=()=>{rig().compare(true);updatePreview();};
  $('litLook').onclick=()=>{rig().compare(false);updatePreview();};
  $('showHandles').onclick=()=>{rig().setGuides(!rig().guides);updatePreview();};
  $('frameLamp').onclick=()=>getView().frameLights();
  $('aimLamp').onclick=()=>{afterEdit();placing=true;hint.querySelector('span').textContent='点击设备表面，设置照射点';layout();updatePreview();$('cancelPlace').focus();};
  function finishPlacement(){placing=false;layout();refresh();$('aimLamp').focus();}
  $('cancelPlace').onclick=finishPlacement;
  $('savePhoto').onclick=takePhoto;
  toggle.disabled=false;toggle.onclick=()=>show(!open);
  $('closeLights').onclick=()=>{show(false);toggle.focus();};
  document.addEventListener('click',e=>{
    if(!menu.hidden && !menu.contains(e.target) && !$('addMenu').contains(e.target))setMenu(false);
  });
  document.addEventListener('keydown',e=>{
    if(!open||e.defaultPrevented||document.querySelector('dialog[open]'))return;
    if(e.key==='Escape'){
      if(placing)finishPlacement();
      else if(!menu.hidden){setMenu(false);$('addMenu').focus();}
      else{show(false);toggle.focus();}
    }
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!e.target.matches('input,textarea')){
      e.preventDefault();history(!e.shiftKey);
    }
  });
  refresh();
  return {show,refresh,syncView,rebind(){layout();refresh();},get open(){return open;},
    placed(ok){if(ok)finishPlacement();else hint.querySelector('span').textContent='请点击设备或附近的地面';}};
}

