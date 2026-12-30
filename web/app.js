'use strict';
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shapes={
  home:'M3 4h7v8H3z M14 4h7v5h-7z M3 16h7v5H3z M14 13h7v8h-7z',
  monitor:'M3 12h4l3-8 4 16 3-8h4',apps:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  dev:'m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16',office:'M3 7h18v13H3z M8 7V4h8v3M3 12q9 4 18 0M11 14v2h2v-2',
  files:'M2.5 7a2 2 0 0 1 2-2H10l2.5 2.5h7a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z',
  folder:'M2 7a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM3 10h18',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4 3q-1 .4-1 2M12 17h.01',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6', menu:'M3 6h18M3 12h18M3 18h18',
  refresh:'M20 10a8.5 8.5 0 0 0-15-4L3 9m0-5v5h5M4 14a8.5 8.5 0 0 0 15 4l2-3m0 5v-5h-5',
  external:'M10 5H5a2 2 0 0 0-2 2v12q0 2 2 2h12q2 0 2-2v-5M14 3h7v7m0-7L10 14',
  cpu:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  memory:'M2 6h20v11H2V6zm3 11v2m4-2v2m5-2v2m5-2v2M6 10v3m4-3v3m4-3v3m4-3v3',disk:'M3 13l3-9h12l3 9m-18 0h18v6H3z M16 16h.1m2.5 0h.1',
  net:'M2 8q10-9 20 0M5 12q7-7 14 0M8.5 15.5q3.5-3.5 7 0M12 19h.01', right:'m9 6 6 6-6 6',left:'m15 6-6 6 6 6',
  desktop:'M3 4h18v13H3z M8 21h8m-4-4v4',download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  doc:'M6 2h8l5 5v15H6z M14 2v6h5M9 12h7m-7 4h5',pic:'M3 4h18v16H3z M3 17l5-5 4 4 3-3 6 6M17 9a1 1 0 1 0-2 0 1 1 0 1 0 2 0',
  video:'M3 5h13v14H3z M16 10l6-4v12l-6-4',music:'M9 17V5l11-2v12M9 17a3 3 0 1 0-6 0 3 3 0 0 0 6 0m11-2a3 3 0 1 0-6 0 3 3 0 0 0 6 0',
  star:'m12 2 3 6 7 1-5 5 1.2 7-6.2-3.4L5.8 21 7 14 2 9l7-1z',plus:'M12 5v14M5 12h14',close:'M6 6l12 12M18 6 6 18',
  copy:'M8 8h13v13H8z M16 5V3H3v13h2', clock:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 6v6l4 2',
  up:'M12 20V4m-6 6 6-6 6 6',down:'M12 4v16m-6-6 6 6 6-6',check:'m4 12 5 5L20 6',
  send:'M21 3 3 10l8 3 3 8 7-18zm0 0L11 13', terminal:'M3 4h18v16H3zm4 5 3 3-3 3m6 0h4',
  pin:'M15 3l6 6-4 1-4 5v4L5 11h4l5-4zM9 15l-6 6',shield:'M12 2 4 5v7q0 6 8 10 8-4 8-10V5zM8 12l3 3 5-6',
  edit:'m4 16 12-12 4 4L8 20l-5 1z M13 7l4 4', calendar:'M4 5h16v16H4V5z M4 10h16 M8 3v4m8-4v4',
  play:'M8 5.5v13l11-6.5z M8 5.5l11 6.5-11 6.5z', trash:'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3', check:'M5 12.5l4.5 4.5L19 7.5',
};
const icon=(id,n=19)=>`<svg class="ic" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${shapes[id]||shapes.files}"/></svg>`;
document.querySelectorAll('[data-i]').forEach(e=>e.outerHTML=icon(e.dataset.i));
const pages={home:'工作概览',monitor:'系统监控',apps:'应用中心',dev:'开发空间',office:'办公空间',files:'文件管理'};
const placeIcons={桌面:'desktop',下载:'download',文档:'doc',图片:'pic',视频:'video',音乐:'music',办公成果:'office',新建项目:'dev'};
const categories={docx:['会议纪要','Word','W'],xlsx:['工作台账','Excel','X'],pptx:['项目汇报','PowerPoint','P'],project:['新建项目','项目文件夹','']};
const defaults=['weixin','feishu','word','excel','powerpoint','hbuilder','idea','webstorm','navicat','opencode'];
const screen=$('#screen'), modal=$('#modal'), q=$('#q'), suggestions=$('#suggest');
let store, statusData, timer, view='home', selection='全部', currentPath='', listing, docList, tools, requestID=0, sort='name', lastMsg='';
let ready=false, refreshing=false, busy=false;
let projectQuery='', projectRole='全部', projectScroll=0, projectTimer, projectTyping, projectRequest=0;
let appQuery='', appTyping, appScroll=0;
let scenePicked=new Set(), sceneTerm='', sceneEditing=null, sceneTyping;
const baseName=p=>p.split('\\').filter(Boolean).pop()||p;
const parent=p=>p.slice(0,p.lastIndexOf('\\')) || p;
const localTime=t=>new Date(t*1000).toLocaleTimeString('zh-CN',{hour12:false});
const age=t=>{const m=(Date.now()/1000-t)/60; return m<0?stamp(t):m<1?'刚刚':m<60?`${Math.floor(m)} 分钟前`:m<1440?`${Math.floor(m/60)} 小时前`:stamp(t)};
const stamp=t=>new Date(t*1000).toLocaleDateString('zh-CN',{month:'2-digit',day:'2-digit',year:'numeric'}).replaceAll('/','-');
function btn(action,value,body,cls='',title='') {
  return `<button type="button" class="${cls}" data-action="${action}" data-value="${esc(value)}" ${title?`title="${esc(title)}" aria-label="${esc(title)}"`:''}>${body}</button>`;
}
const mini=(action,value,i,label,cls='')=>btn(action,value,icon(i,17),'mini '+cls,label);
const more=(target,label='查看全部')=>btn('go',target,label+icon('right',14),'more');
// Glass illustrations for empty lists, drawn in code in the style of the reference screens.
const art={
  plane:`<svg class="art" viewBox="0 0 140 90" aria-hidden="true"><defs><linearGradient id="artPlane" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".98"/><stop offset="1" stop-color="#cfe0ff" stop-opacity=".9"/></linearGradient><linearGradient id="artTrail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7fe9cf" stop-opacity="0"/><stop offset="1" stop-color="#4fd6b8" stop-opacity=".95"/></linearGradient></defs><path d="M6 64C40 72 70 52 100 38" fill="none" stroke="url(#artTrail)" stroke-width="10" stroke-linecap="round" opacity=".55"/><path d="M92 12 134 27 104 51Z" fill="url(#artPlane)" stroke="#fff" stroke-opacity=".95"/><path d="M92 12 104 51 98 66Z" fill="#b7cbf3" opacity=".9"/><path d="M104 51 134 27 110 45Z" fill="#e8efff"/><circle cx="22" cy="26" r="5" fill="#fff" opacity=".8"/><circle cx="126" cy="66" r="3.5" fill="#fff" opacity=".8"/></svg>`,
  cards:`<svg class="art" viewBox="0 0 140 96" aria-hidden="true"><defs><linearGradient id="artMint" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c2f6e6" stop-opacity=".98"/><stop offset="1" stop-color="#5eddc0" stop-opacity=".85"/></linearGradient><linearGradient id="artWhite" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".98"/><stop offset="1" stop-color="#dbe6f7" stop-opacity=".9"/></linearGradient></defs><g transform="rotate(-9 42 66)"><rect x="18" y="32" width="46" height="60" rx="9" fill="url(#artWhite)" stroke="#fff" stroke-opacity=".95"/></g><g transform="rotate(10 100 66)"><rect x="80" y="32" width="46" height="60" rx="9" fill="url(#artWhite)" stroke="#fff" stroke-opacity=".95"/></g><rect x="48" y="20" width="48" height="68" rx="10" fill="url(#artMint)" stroke="#fff" stroke-opacity=".98"/><rect x="57" y="34" width="30" height="4" rx="2" fill="#fff" opacity=".95"/><rect x="57" y="43" width="20" height="4" rx="2" fill="#fff" opacity=".7"/><path d="M72 58l4 4 8-8" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M96 4v22" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/><path d="M97 5h19l-5 5 5 5H97z" fill="#3ecfae"/></svg>`
};
const empty=(text,kind='')=>`<div class="empty">${kind?art[kind]:''}<span>${esc(text)}</span></div>`;
const panel=(name,content,extra='',cls='')=>`<section class="box ${cls}"><div class="boxTitle"><h2>${name}</h2>${extra}</div>${content}</section>`;
const field=(i,name)=>`<span class="inline">${icon(i,16)}<span class="label">${name}</span></span>`;
const attr=(s)=>esc(s).replaceAll('`','&#96;');
const label=p=>store.places.find(d=>d.path===p)?.name || baseName(p);
function toast(text) {
  const el=$('#toast'); el.textContent=text; el.hidden=false; clearTimeout(timer);
  timer=setTimeout(()=>el.hidden=true,3400);
}
function notice(msg='',retry='重新连接') {
  const a=$('#alert'); a.hidden=!msg;
  a.innerHTML=esc(msg)+(msg?btn('refresh','',retry,'more'):'');
}
async function api(name,data={}) {
  let r;
  const writing=name==='new'||name==='copy';
  try { r=await fetch('/api/'+name,{method:'POST',headers:{'Content-Type':'application/json','X-Workbench':'1'},body:JSON.stringify(data),signal:AbortSignal.timeout(writing?240000:16000)}); }
  catch { throw Error(writing?'暂时无法确认结果，请先查看保存目录，避免重复提交。':'连接已中断。请双击“启动工作台.cmd”，再刷新本页。'); }
  const result=await r.json();
  if(!r.ok) throw Error(result.error||'暂时无法完成操作');
  return result;
}
function menu(open){document.body.classList.toggle('expanded',open);}
function buildNav(){
  const links=Object.keys(pages);
  const row=k=>btn('go',k,`<span class="navTile">${icon(k)}</span><span class="navText">${pages[k]}</span>${view===k?'<span class="navChevron">›</span>':''}`,`navitem ${view===k?'selected':''}`);
  $('#nav').innerHTML=links.slice(0,3).map(row).join('')+`<div class="navtitle">工作空间</div>`+links.slice(3).map(row).join('');
  $('#mobileNav').innerHTML=links.map(k=>btn('go',k,pages[k].slice(k==='home'?2:0,k==='home'?4:2),view===k?'selected':'')).join('');
  const paths=[...new Set([...store.pins.dir,...store.places.slice(0,3).map(d=>d.path),store.output])].slice(0,8);
  $('#links').innerHTML=`<div class="navtitle">我的工作区 ${mini('go','files','plus','添加收藏夹')}</div>`+paths.map(p=>btn('browse',p,`<span class="navTile small">${icon(placeIcons[label(p)]||'folder',16)}</span><span class="clip">${esc(label(p))}</span>`,'navitem',p)).join('');
  $('#computer').innerHTML=`<span class="pcIcon">${icon('desktop',20)}</span><div><b>${esc(store.device.os)}</b><small><i class="dot"></i>本机连接正常</small></div><span class="navChevron">›</span>`;
  // The page title and a one-line description live in the top bar, as in the reference layout.
  const date=new Date().toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'long'});
  $('#pageHeadingTitle').textContent=pages[view];
  $('#pageHeadingSub').textContent=(view==='home'?date+' · ':'')+pageSubs[view];
  document.title=pages[view]+' · 本机工作台';
}
const pageSubs={home:'资源、应用与最近文档',monitor:'CPU、内存、磁盘与网络实时采样',apps:'与开始菜单同步的本机应用',dev:'项目、开发工具与环境',office:'办公模板与最近文档',files:'本地磁盘、收藏与搜索'};
let headerActions='';
function pageTitle(actions=''){
  // Page actions belong to the top bar next to the global buttons; the content starts with its cards.
  headerActions=actions;
  const slot=$('#pageActions');
  if(slot)slot.innerHTML=actions;
  return '';
}
const live=()=>`<span class="live"><i class="dot"></i><span class="liveText">实时更新</span> <span id="sampleTime"></span></span>`;
function graph(values,key,color) {
  if (values.length<2) return '';
  const min=key==='mem'?Math.max(0,Math.min(...values)-2):0;
  const max=key==='network'?Math.max(...values,1024):key==='mem'?Math.min(100,Math.max(...values)+2):Math.max(15,...values);
  const pts=values.map((y,i)=>[i*112/(values.length-1),38-((y-min)/(max-min))*34]);
  const line=pts.map(([x,y],i)=>i?`C${(x+pts[i-1][0])/2},${pts[i-1][1]} ${(x+pts[i-1][0])/2},${y} ${x},${y}`:`M${x},${y}`).join(' ');
  return `<svg class="trend" viewBox="0 0 112 42" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="g${key}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".24"/><stop offset="1" stop-color="${color}" stop-opacity=".015"/></linearGradient></defs><path d="${line}V42H0Z" fill="url(#g${key})"/><path d="${line}" stroke="${color}" stroke-width="1.8" vector-effect="non-scaling-stroke" fill="none"/></svg>`;
}
const pct=n=>`${+n.toFixed(1)}<em>%</em>`;
// "Compared with a minute ago" chip, like the reference stat cards; rising usage is the unwelcome direction.
function trendChip(values, risingIsGood=false){
  if(!values||values.length<20)return '';
  const delta=values[values.length-1]-values[0], size=Math.abs(delta);
  if(size<1)return '';
  const up=delta>0, good=risingIsGood?up:!up;
  return `<span class="trendChip ${good?'good':'bad'}" title="较 1 分钟前">${up?'↑':'↓'} ${size>=10?Math.round(size):size.toFixed(1)}%</span>`;
}
function metrics(){
  const {memory:m,disks:[d],net,history:h,cpu}=statusData;
  const rate=readable(net.down).split(' ');
  const chip=(k,title,col,n,desc,svg,trend='')=>btn('go','monitor',`<div class="metricTop" style="--ink:${col}"><span class="metricIcon">${icon(k,18)}</span><span class="metricTitle">${title}</span>${trend}</div><div class="reading">${n}</div><div class="detail">${desc}</div>${svg}`,'metric box');
  return chip('cpu','CPU 占用','#4b7bec',pct(cpu),`${store.device.cores} 核 · ${store.device.logical} 线程`,graph(h.cpu,'cpu','#4677ff'),trendChip(h.cpu))+
    chip('memory','内存占用','#7a63e6',pct(m.percent),`${readable(m.used)} / ${readable(m.total)}`,graph(h.memory,'mem','#8a6cf0'),trendChip(h.memory))+
    chip('disk',`磁盘 ${d?esc(d.path.slice(0,2)):''}`,'#12a58f',d?pct(d.percent):'—',d?`可用 ${readable(d.free)}`:'未检测到磁盘',d?`<span class="diskRing" style="--v:${d.percent}%"></span>`:'')+
    chip('net','网络下载','#e58a3a',`${rate[0]}<em class="speed">${rate[1]}/s</em>`,`${icon('up',13)} 上传 ${readable(net.up)}/s`,graph(h.down,'network','#f3a34a'));
}
const tones={'办公':'sky','沟通':'mint','AI 工具':'violet','开发':'blue','浏览器':'teal','影音娱乐':'peach','系统':'slate','工具':'sand'};
const roleTones={'主项目':'mint','子项目':'violet','组件':'sky'};
function appButtons(apps,full=false){
  return apps.map(a=>{
    const favorite=store.pins.app.includes(a.id);
    const body=`<img width="32" height="32" alt="" src="/icon/${a.id}"><span class="clip">${esc(a.name)}${full?`<small class="tagTone ${tones[a.category]||'grey'}">${esc(a.category)}</small>`:''}</span>`;
    return full?`<div class="appTile">${btn('app',a.id,body,'appFull','打开 '+a.name)}${mini('star',a.id,'star',favorite?'取消常用':'设为常用',favorite?'starred':'')}</div>`:btn('app',a.id,body,'app','打开 '+a.name);
  }).join('');
}
function appsBy(ids){return ids.map(k=>store.apps.find(a=>a.id===k)).filter(Boolean);}
function launcher(){
  const list=appsBy([...new Set([...store.pins.app,...defaults])]).slice(0,10);
  return panel('常用应用',`<div class="quickApps">${appButtons(list)}</div>`,more('apps','全部应用'),'quick');
}
function place(p,name=label(p),i=placeIcons[name]||'folder'){
  return btn('browse',p,`<span class="placeIcon ${i}">${icon(i,18)}</span><span class="clip">${esc(name)}</span>`,'place',p);
}
function places(){
  const names=['桌面','下载','文档','图片','新建项目','办公成果'];
  const paths=[...new Set([...store.pins.dir,...names.map(n=>store.places.find(p=>p.name===n)?.path).filter(Boolean)])].slice(0,6);
  return panel('常用位置',`<div class="places">${paths.map(p=>place(p)).join('')}</div>`,more('files','文件管理'),'frequent');
}
function fileMark(file){
  if(file.folder)return `<span class="folderMark">${icon('folder',23)}</span>`;
  let ext=file.ext;
  let key=/^(xlsx?|csv|et)$/.test(ext)?'xlsx':/^(pptx?|dps)$/.test(ext)?'pptx':/^(docx?|wps)$/.test(ext)?'docx':ext==='pdf'?'pdf':'misc';
  return `<span class="fileMark ${key}">${categories[key]?.[2]||(key==='pdf'?'PDF':esc(ext.slice(0,3).toUpperCase()||'···'))}</span>`;
}
function fileRow(f,compact=false){
  const target=f.folder?'browse':'info';
  const name=`<span class="fileName"><b class="clip">${esc(f.name)}</b>${compact?'':`<small class="clip">${esc(parent(f.path))}</small>`}</span>`;
  return `<div class="fileRow ${compact?'compact':''}">${btn(target,f.path,fileMark(f)+name,'fileMain',f.path)}${compact?'':`<span class="size">${f.folder?'文件夹':readable(f.size)}</span>`}<span class="time" title="${stamp(f.mtime)} ${localTime(f.mtime)}">${age(f.mtime)}</span>${mini('info',f.path,compact?'right':'external','文件操作')}</div>`;
}
function processes(limit){
  const list=statusData.processes.slice(0,limit);
  return list.map((p,i)=>`<div class="process ${limit>5?'full':''}"><span class="order">${String(i+1).padStart(2,'0')}</span><span class="clip" title="${esc(p.name)}">${esc(p.name)}</span>${limit>5?`<span class="pid">${p.pid}</span><span class="track"><i style="width:${100*p.size/list[0].size}%"></i></span>`:''}<span class="pSize">${readable(p.size,2)}</span></div>`).join('');
}
function renderHome(){
  const docs=docList?docList.items.slice(0,5).map(f=>fileRow(f,true)).join('')||empty('常用目录中还没有文档','cards'):empty('正在读取文档信息…');
  screen.innerHTML=pageTitle(live())+`<div class="metrics" id="metrics">${metrics()}</div><div class="homeGrid">${launcher()}${places()}${projectsPanel()}${scenesPanel()}${panel('最近修改',`<div id="homeDocs">${docs}</div>`,more('office'),'latest')}${panel('内存占用排行',`<div id="procs">${processes(5)}</div>`,more('monitor','进程详情'),'topProcs')}</div>`;
  updateTime();
}
const projectPinned=p=>(store.pins.project||[]).some(x=>x.toLowerCase()===p.toLowerCase());
function pinProject(p){const is=projectPinned(p);return mini('pinProject',p,'star',is?'取消常用项目':'设为常用项目',is?'starred':'');}
function projectsPanel(){
  const paths=store.pins.project||[], tools=store.ides.length>0;
  const content=paths.length?paths.slice(0,6).map(p=>`<div class="fileRow projectPin">${btn('browse',p,`<span class="placeIcon dev">${icon('dev',19)}</span><span class="fileName"><b class="clip">${esc(baseName(p))}</b><small class="clip">${esc(p)}</small></span>`,'fileMain',p)}${tools?mini('ideOpen',p,'edit','用开发工具打开'):''}${mini('assign',p,'send','复制项目任务')}${pinProject(p)}</div>`).join('')+(paths.length>6?`<p class="hint">还有 ${paths.length-6} 个项目没有列出，在开发空间查看。</p>`:''):empty('在开发空间给项目点星标，它就会出现在这里','cards');
  return panel('常用项目',content,more('dev','管理项目'),'projects');
}
function scenesPanel(){
  const scenes=store.scenes||[];
  const content=(store.sceneWarning?`<p class="hint warm">${esc(store.sceneWarning)}</p>`:'')+
    (scenes.length?`<div class="sceneList">${scenes.map(s=>btn('scene',s.name,`${icon('play',16)}<span class="clip">${esc(s.name)}</span><small>${s.steps.length} 步</small>`,'scene',`运行「${s.name}」`)).join('')}</div>`:empty('把常用的应用和目录组合成一个场景，一句话全部打开','plane'))+
    `<p class="hint">点一下就能运行${scenes.length?`；在指令框输入“开始 ${esc(scenes[0].name)}”也可以`:''}。</p>`;
  return panel('一键场景',content,btn('scenes','',field('plus','管理场景'),'more'),'scenes');
}
async function ideDialog(path){
  let info;
  try{info=await api('ideFor',{path});}
  catch(err){return errorMessage(err);}
  const title='用开发工具打开', summary=`<p class="explain"><b>${esc(baseName(path))}</b><br><span class="path">${esc(path)}</span></p>`;
  if(!info.ides.length)return show(title,summary+`<p class="hint">没有检测到可以用命令行打开项目的开发工具。支持 IntelliJ IDEA、WebStorm、PyCharm、PhpStorm、HBuilderX、VS Code 和 Cursor。</p><div class="buttons">${btn('close','','知道了','secondary')}</div>`);
  const ordered=[...info.ides].sort((a,b)=>(b.id===info.default)-(a.id===info.default));
  show(title,summary+(info.status&&!info.status.ok?`<p class="hint warm">${esc(info.status.error)}</p>`:'')+`<div class="actionList ideList">${ordered.map(t=>btn('ideOpenWith',JSON.stringify([path,t.id]),field('edit',t.name),t.id===info.default?'primary':'secondary',t.name)).join('')}</div><p class="hint">按项目里的文件推荐的工具排在前面，上次的选择会被记住。</p><div class="buttons">${btn('close','','取消','secondary')}</div>`);
}
const sceneStepsText=scene=>scene.steps.map(step=>step.type==='app'?(store.apps.find(a=>a.id===step.value)?.name||'已失效的应用'):(label(step.value)||baseName(step.value))).join('、');
function scenesDialog(){
  const scenes=store.scenes||[];
  const list=(store.sceneWarning?`<p class="hint warm">${esc(store.sceneWarning)}</p>`:'')+(scenes.length?scenes.map(s=>`<div class="fileRow sceneRow">${btn('scene',s.name,`<span class="fileName"><b>${esc(s.name)}</b><small class="clip">${esc(sceneStepsText(s))}</small></span>`,'fileMain',`运行「${s.name}」`)}${mini('sceneForm',s.name,'edit','编辑场景')}${mini('sceneDelete',s.name,'trash','删除场景')}</div>`).join(''):empty('还没有场景'));
  show('一键场景',`<p class="explain">每个场景会依次启动选好的应用、打开选好的目录。</p>${list}<div class="buttons">${btn('close','','关闭','secondary')}${btn('sceneForm','',field('plus',scenes.length?'新建场景':'创建第一个场景'),'primary')}</div>`);
}
const pickRow=(type,value,body,gone=false)=>`<label class="pick${gone?' gone':''}"><input type="checkbox" data-type="${type}" data-value="${esc(value)}"${scenePicked.has(type+':'+value)?' checked':''}>${body}</label>`;
function sceneAppRows(){
  const term=sceneTerm.trim().toLowerCase();
  // Only fixed-list and starred apps are listed until the user searches, so the form stays short.
  const pool=term?store.apps:store.apps.filter(a=>a.curated||store.pins.app.includes(a.id));
  const rows=pool.filter(a=>!term||a.name.toLowerCase().includes(term)).slice(0,60).map(a=>pickRow('app',a.id,`<img width="22" height="22" alt="" src="/icon/${a.id}"><span class="clip">${esc(a.name)}</span>`));
  // A saved step whose app is no longer listed stays visible so it can be unticked instead of silently kept.
  const gone=[...scenePicked].filter(key=>key.startsWith('app:')&&!store.apps.some(a=>'app:'+a.id===key)).map(key=>pickRow('app',key.slice(4),`<span class="placeIcon dev">${icon('apps',16)}</span><span class="clip">${esc(key.slice(4))}</span><small>已失效</small>`,true));
  return [...rows,...gone].join('')||'<p class="hint">没有匹配的应用</p>';
}
function sceneDirRows(){
  const all=[...new Set([...store.places.map(p=>p.path),store.output,store.dev,...store.pins.dir,...(store.pins.project||[])].filter(Boolean))];
  const rows=all.map(p=>{const name=label(p),i=placeIcons[name]||'folder';return pickRow('folder',p,`<span class="placeIcon ${i}">${icon(i,16)}</span><span class="fileName"><b>${esc(name)}</b><small class="clip">${esc(p)}</small></span>`);});
  const gone=[...scenePicked].filter(key=>key.startsWith('folder:')&&!all.includes(key.slice(7))).map(key=>pickRow('folder',key.slice(7),`<span class="placeIcon folder">${icon('folder',16)}</span><span class="fileName"><b>${esc(baseName(key.slice(7)))}</b><small class="clip">${esc(key.slice(7))}</small></span><small>已失效</small>`,true));
  return [...rows,...gone].join('');
}
function sceneForm(name){
  const scene=(store.scenes||[]).find(s=>s.name===name)||null;
  sceneEditing=scene?scene.name:null;
  scenePicked=new Set(scene?scene.steps.map(step=>step.type+':'+step.value):[]);
  sceneTerm='';
  show(scene?'编辑场景':'新建场景',`<form id="sceneForm">
    <label for="sceneName">场景名称</label><input type="text" id="sceneName" required maxlength="30" value="${attr(scene?.name||'')}" placeholder="例如：上班" autocomplete="off">
    <label for="sceneAppSearch">要启动的应用</label>
    <div class="narrowSearch">${icon('search',16)}<input type="search" id="sceneAppSearch" placeholder="默认列出常用应用，输入名称可以搜索其他应用" autocomplete="off"></div>
    <div id="sceneAppList" class="pickList" role="group" aria-label="要启动的应用">${sceneAppRows()}</div>
    <div class="groupTitle" id="sceneDirTitle">要打开的目录</div>
    <div id="sceneDirList" class="pickList" role="group" aria-labelledby="sceneDirTitle">${sceneDirRows()}</div>
    <p class="hint">最多 12 个步骤，运行时依次打开。标为“已失效”的是以前选过、现在找不到的项目，去掉勾选即可。</p>
    <div class="buttons">${btn('close','','取消','secondary')}<button type="submit" class="primary">${icon('check',16)}保存场景</button></div></form>`);
  $('#sceneName').focus();
}
async function pasteFiles(){
  // Paths come from the server, which reads what was copied in Explorer; the page itself never sees them.
  const data=await api('clipFiles',{});
  const box=$('#task');
  if(box){
    const lines=data.items.map(item=>item.path).filter(p=>!box.value.split('\n').includes(p));
    if(lines.length)box.value=box.value.replace(/\s*$/,'')+(box.value.trim()?'\n':'')+lines.join('\n');
  }
  return data;
}
function usageTime(){
  const min=Math.max(0,Math.floor((Date.now()/1000-store.device.boot)/60));
  return (min>1440?Math.floor(min/1440)+' 天 ':'')+Math.floor(min/60)%24+' 小时 '+min%60+' 分钟';
}
function disks(){
  return statusData.disks.map(d=>btn('browse',d.path,`<span class="placeIcon disk">${icon('disk',22)}</span><span><b>本地磁盘 (${esc(d.path.slice(0,2))})</b><span class="track"><i style="width:${d.percent}%"></i></span><small>${readable(d.free)} 可用 / ${readable(d.total)}</small></span>${icon('right',17)}`,'drive')).join('')||empty('没有可浏览的磁盘');
}
function monitor(){
  const d=store.device;
  let rows=[['操作系统',`${d.os} · ${d.build}`],['处理器',d.cpu],['物理内存',readable(statusData.memory.total)],['运行时长',usageTime()],['可见进程',statusData.count]];
  const power=statusData.battery;
  if(power)rows.push(['电池状态',power.percent+'% · '+(power.plugged?'接通电源':'使用电池')]);
  const body=rows.map(([k,v])=>`<div class="kv"><span>${k}</span><b>${esc(v)}</b></div>`).join('');
  const controls=btn('app','taskmgr',field('external','任务管理器'),'secondary');
  screen.innerHTML=pageTitle(live())+`<div class="metrics" id="metrics">${metrics()}</div><div class="twoColumns">${panel('设备信息',body,btn('app','resmon',field('external','资源监视器'),'more'))}${panel('磁盘空间',`<div id="drives">${disks()}</div>`)}</div>`+
    panel('内存占用排行',`<p class="hint">按工作集排序，最多列出 30 个进程，约每 12 秒更新一次。</p><div id="procs">${processes(30)}</div>`,controls);
  updateTime();
}
function pills(items){return `<div class="pills">${items.map(s=>btn('filter',s,esc(s),s===selection?'current':'')).join('')}</div>`;}
const appOrder=['办公','沟通','AI 工具','开发','浏览器','影音娱乐','系统','工具','其他'];
function visibleApps(){
  const term=appQuery.trim().toLowerCase();
  return store.apps.filter(a=>(selection==='全部'||a.category===selection||selection==='已收藏'&&store.pins.app.includes(a.id))&&(!term||a.name.toLowerCase().includes(term)));
}
function appPills(){
  const present=new Set(store.apps.map(a=>a.category));
  return pills(['全部','已收藏',...appOrder.filter(c=>present.has(c))]);
}
function appBody(list){
  return `<div class="catalog">${appButtons(list,true)}</div>`+(list.length?'':empty(selection==='已收藏'&&!appQuery.trim()?'暂无收藏，点应用右侧的星标添加':'没有匹配的应用'));
}
const appCount=list=>list.length===store.apps.length?`${store.apps.length} 个应用`:`${list.length} / ${store.apps.length} 个应用`;
function appsPage(){
  return pageTitle(btn('allApps','',field('external','Windows 所有应用'),'secondary'))+panel('应用启动器',
    `<label class="narrowSearch appSearch">${icon('search',16)}<input type="search" id="appSearch" aria-label="搜索应用" placeholder="搜索应用名称" value="${attr(appQuery)}" maxlength="80" autocomplete="off"></label>`+
    appPills()+`<div id="appList" role="region" tabindex="0" aria-label="应用列表，可上下滚动">${appBody(visibleApps())}</div>`+
    (store.appWarning?`<p class="hint warm">${esc(store.appWarning)}</p>`:'')+
    `<p class="hint">列表与开始菜单一致，已排除卸载程序、网页链接和帮助文档。点击应用即可启动；点星标可将它排到首页前面，首页最多显示 10 个。</p>`,
    `<span class="hint" id="appCount">${appCount(visibleApps())}</span>`);
}
function apps(){
  // A star click keeps the list where it was; a new filter starts at the top.
  const keep=appScroll;
  screen.innerHTML=appsPage();
  $('#appList').scrollTop=keep;
}
function drawApps(){
  // Typing in the search box redraws only the list, so the input keeps focus.
  const list=$('#appList');if(!list)return;
  const shown=visibleApps();
  list.innerHTML=appBody(shown);
  $('#appCount').textContent=appCount(shown);
}
function projectRow(f){
  const role=f.role||'主项目';
  const name=`<span class="placeIcon dev">${icon('dev',19)}</span><span class="fileName"><span class="projectName"><b class="clip">${esc(f.name)}</b><small class="roleTag ${roleTones[role]||'grey'}">${esc(role)}</small></span><small class="clip">${esc(f.path)}</small></span>`;
  const tags=`<span class="tags" title="${attr(f.tags.join(' · '))}">${f.tags.slice(0,2).map(s=>`<span>${esc(s)}</span>`).join('')}</span>`;
  return `<div class="projectRow">${btn('browse',f.path,name,'fileMain',f.path)}${tags}${pinProject(f.path)}${store.ides.length?mini('ideOpen',f.path,'edit','用开发工具打开'):''}${mini('folder',f.path,'external','在资源管理器打开')}${mini('assign',f.path,'send','复制项目任务')}</div>`;
}
function matchingProjects(){
  const term=projectQuery.trim().toLowerCase().replaceAll('/','\\');
  return (tools?.projects||[]).filter(f=>(projectRole==='全部'||(f.role||'主项目')===projectRole)&&
    (!term||[f.name,f.path,...f.tags].some(s=>s.toLowerCase().includes(term))));
}
function projectContent(rows=matchingProjects()){
  if(rows.length)return rows.map(projectRow).join('');
  const all=tools?.projects||[];
  // During a rescan the previous list stays visible, so an empty result then means "no match".
  if(!tools||(tools.scanning&&!all.length))return empty('正在识别本机项目，可继续使用工作台…');
  return empty(tools.scanError?'暂时无法读取项目列表':all.length?'没有匹配项，请调整分类或关键词。':'尚未识别到项目，可先新建项目目录。', all.length||tools.scanError?'':'cards');
}
function drawProjects(scroll=0){
  const rows=matchingProjects(), all=tools?.projects||[], list=$('#projectList');
  $('#projectCount').textContent=rows.length===all.length?`${all.length} 项`:`${rows.length} / ${all.length} 项`;
  for(const b of document.querySelectorAll('#projectFilters button')){
    const role=b.dataset.value;
    b.setAttribute('aria-pressed',role===projectRole);
    b.querySelector('span').textContent=role==='全部'?all.length:all.filter(f=>(f.role||'主项目')===role).length;
  }
  list.innerHTML=projectContent(rows);
  list.scrollTop=scroll;
}
function scanState(){
  const running=!tools||tools.scanning, state=$('#scanState');
  const scope=tools?.drives?.map(d=>/^.:\\?$/.test(d)?'本地磁盘 '+d.slice(0,2):d).join('、')||'本地磁盘';
  const skipped=tools?.skipped?` · ${tools.skipped} 个目录未能读取`:'';
  state.textContent=tools?.scanError||(running?`正在扫描 ${scope} · 已检查 ${tools?.checked||0} 个目录`:`${scope} · 已检查 ${tools.checked} 个目录${skipped}`);
  state.classList.toggle('warm',!!tools?.scanError);
  const button=$('[data-action="rescan"]');
  // Polling runs several times a second. Keep the focused button's node, and use aria-disabled rather than
  // disabled so that keyboard focus is not thrown off the button that started the scan.
  if((button.getAttribute('aria-disabled')==='true')!==running){
    if(running)button.setAttribute('aria-disabled','true');else button.removeAttribute('aria-disabled');
    button.innerHTML=field('refresh',running?'扫描中':'重新扫描');
  }
}
function environmentRows(){
  return (tools?.environment||[]).map(e=>`<div class="env"><i class="dot"></i><b>${esc(e.name)}</b><span>${esc(e.version||'已检测到')}</span>${mini('tool',e.name,'folder','定位程序')}${mini('clip',e.path,'copy','复制程序路径')}</div>`).join('');
}
function dev(){
  const controls=`<label class="narrowSearch">${icon('search',16)}<input type="search" id="projectSearch" aria-label="筛选本机项目" placeholder="搜索项目名称、路径或技术类型" value="${attr(projectQuery)}" maxlength="260" autocomplete="off"></label>
    <div id="projectFilters" role="group" aria-label="项目分类">${['全部','主项目','子项目','组件'].map(role=>btn('projectRole',role,role+'<span></span>')).join('')}</div>`;
  const list=panel('本机项目 <span id="projectCount" aria-live="polite"></span>',controls+
    `<div id="projectList" role="region" tabindex="0" aria-label="本机项目列表，可上下滚动"></div><div id="scanState" class="hint" role="status"></div>`,btn('rescan','',field('refresh','重新扫描'),'more'),'projectPanel');
  const roots=panel('常用开发目录',`<div class="locations">${store.roots.map(p=>place(p,label(p),'folder')).join('')}</div><p class="hint">项目列表按 Git、Maven、Node.js 等标记递归扫描本地磁盘。隐藏、系统、链接、脱机、常见依赖和构建目录会跳过。</p>`);
  const apps=panel('开发工具',`<div class="quickApps strip">${appButtons(store.apps.filter(a=>a.category==='开发'&&a.curated))}</div>`,more('apps'));
  const env=panel('开发环境',`<div id="environment">${environmentRows()}</div>`,btn('refresh','',field('refresh','检测'),'more'));
  screen.innerHTML=pageTitle(btn('new','project',field('plus','新建项目'),'primary'))+
    `<div class="homeGrid topAlign"><div class="stack">${list}${roots}</div><div class="stack">${apps}${env}</div></div>`;
  drawProjects(projectScroll);scanState();
}
async function loadProjects(refresh=false){
  clearTimeout(projectTimer);
  const id=++projectRequest;
  if(refresh&&tools){tools={...tools,scanning:true,scanError:''};if(view==='dev')scanState();}
  async function read(poll){
    if(id!==projectRequest||view!=='dev')return;
    let data;
    try{data=await api('projects',poll?{poll:true}:{refresh});}
    catch(err){data={scanning:false,scanError:err.message,projects:tools?.projects||[]};}
    if(id!==projectRequest||view!=='dev')return;
    tools={...tools,...data};
    if(data.environment)$('#environment').innerHTML=environmentRows();
    if(data.projects)drawProjects($('#projectList').scrollTop);
    scanState();
    if(tools.scanning)projectTimer=setTimeout(()=>read(true),650);
  }
  await read(false);
}
function office(){
  const templates=['docx','xlsx','pptx'].map(k=>btn('new',k,fileMark({ext:k})+`<span><b>${categories[k][0]}</b><small>${categories[k][1]}</small></span>`+icon('plus',17),'template')).join('');
  const list=(docList?.items||[]).filter(f=>selection==='全部'||({Word:/^(docx?|wps)$/,Excel:/^(xlsx?|csv|et)$/,PPT:/^(pptx?|dps)$/,PDF:/^pdf$/,文本:/^(txt|md|rtf)$/})[selection]?.test(f.ext));
  const scope=`按修改时间列出桌面、下载、文档及办公成果（下两级内）最近 100 份文档。${docList?.partial?'部分目录未能读取或已达扫描上限。':''}`;
  screen.innerHTML=pageTitle(btn('browse',store.output,field('folder','办公成果'),'secondary'))+
    panel('新建办公文件',`<div class="templates">${templates}</div>`,btn('officeApps','', '办公应用'+icon('right',14),'more'))+
    panel('最近修改',pills(['全部','Word','Excel','PPT','PDF','文本'])+`<p class="hint">${scope}</p>`+(docList?list.map(f=>fileRow(f)).join('')||empty('没有符合条件的文档',selection==='全部'?'cards':''):empty('正在读取文档信息…')),btn('refresh','',field('refresh','刷新'),'more'));
}
function files(){
  const all=[...new Set([...store.pins.dir,...store.places.map(p=>p.path),...store.roots])];
  let content=panel('常用目录',`<div class="locations">${all.map(p=>`<div class="dirPin">${place(p)}${pinDir(p)}</div>`).join('')}</div>`)+panel('本地磁盘',`<div id="drives">${disks()}</div>`);
  if(currentPath || listing?.search){
    const d=listing;
    const pathLabel=listing?.search?'搜索结果':label(currentPath);
    const tools=currentPath?mini('folder',currentPath,'external','资源管理器打开')+mini('clip',currentPath,'copy','复制路径')+pinDir(currentPath):'';
    const info=d?.search?`“${esc(d.search)}” · ${d.items.length} 项 · ${esc(currentPath||'桌面、下载、文档和项目目录等常用位置')}`:esc(currentPath);
    const searchForm=`<form id="localSearch" class="narrowSearch">${icon('search',16)}<input aria-label="按名称查找" placeholder="${currentPath?'在此目录及子目录中搜索':'在常用位置搜索'}" maxlength="100" required value="${attr(d?.search||'')}"><button type="submit">搜索</button></form>`;
    const previous=d?.search&&currentPath?currentPath:d?.parent;
    const back=mini(previous?'browse':'roots',previous||'','left',previous?'返回上一层':'返回常用目录');
    const head=`<span class="pathTitle">${back}<span class="clip">${esc(pathLabel)}</span></span>`;
    const page=d&&!d.search?`<div class="pageBar"><label>排序 <select id="sort" aria-label="文件排序">${Object.entries({name:'名称',mtime:'最近修改',size:'文件大小'}).map(([k,t])=>`<option ${k===sort?'selected':''} value="${k}">${t}</option>`).join('')}</select></label><span>共 ${d.total} 项</span>${d.offset?mini('offset',d.offset-100,'left','上一页'):''}${d.total>d.offset+100?mini('offset',d.offset+100,'right','下一页'):''}</div>`:'';
    const partial=d?.partial?'<p class="hint warm">已达到搜索上限或部分目录无法读取，建议缩小目录范围。</p>':'';
    content=panel(head,`<p class="path">${info}</p>`+searchForm+page+partial+(d?d.items.map(f=>fileRow(f)).join('')||empty('没有可显示的项目'):empty('正在读取…')),`<div class="rowTools">${tools}</div>`);
  }
  screen.innerHTML=pageTitle(btn('roots','',field('desktop','此电脑'),'secondary'))+(!currentPath&&!listing?.search?`<form id="localSearch" class="narrowSearch wide">${icon('search')}<input aria-label="在常用位置搜索" placeholder="搜索桌面、下载、文档和项目目录…" maxlength="100" required><button type="submit">搜索</button></form>`:'')+content;
}
function pinDir(p){const is=store.pins.dir.includes(p);return mini('pin',p,'star',is?'取消收藏':'收藏目录',is?'starred':'');}
function show(title,content){
  $('#inside').innerHTML=`<div class="modalTitle"><h2 id="mtitle">${esc(title)}</h2>${mini('close','','close','关闭')}</div>${content}<p id="modalError" role="alert" hidden></p>`;
  if(!modal.open)modal.showModal();
}
function errorMessage(error){
  if(modal.open && $('#modalError')){
    $('#modalError').textContent=error.message;
    $('#modalError').hidden=false;
  }else toast(error.message);
}
function assignment(path,text=''){
  const body=text || `请帮我${path?'处理以下项目或文件':'完成以下任务'}：\n${path?path+'\n':''}要求：\n保留原件，结果另存。`;
  show('交给对话处理',`<p class="explain">补充要做的事，复制后粘贴到 OpenCode 对话框发送。工作台不会自动发送内容。在资源管理器里复制文件或文件夹后，在这里按 Ctrl+V 可以加入它们的路径。</p><textarea id="task" aria-label="任务内容" rows="6" maxlength="4096">${esc(body)}</textarea><div class="buttons">${btn('clipFiles','',field('folder','粘贴文件'),'secondary','加入在资源管理器里复制的文件或文件夹')}${btn('close','','取消','secondary')}${btn('taskCopy','',field('copy','复制任务'),'primary')}</div>`);
  $('#task').focus();
}
function help(){
  show('工作台怎么用',`<p class="explain">按 <kbd>Ctrl K</kbd> 搜索应用、文件或输入指令。点下面的例子可以试用。</p>
    <div class="examples">${['打开下载目录','查看内存','搜索 合同','新建表格','开发环境','最近文档'].map(t=>btn('example',t,t,'secondary')).join('')}</div>
    <h3>在这里操作</h3><p class="explain">应用点一下就能启动。文件列表按名称搜索，点击文件可定位、复制路径或另存副本。打开原件所在的目录后，手动操作仍会作用于原文件。</p>
    <h3>在对话里交代任务</h3><p class="explain">例如“把这两份表按客户汇总”。从文件操作中复制带路径的任务，粘贴到当前对话并发送。</p>
    <h3>开发空间</h3><p class="explain">上下滚动查看本机项目，可按名称、路径或技术类型筛选。新增、移动项目后点“重新扫描”。工作台只查看文件名和目录信息。</p>
    <h3>本机运行</h3><p class="explain">点右上角“独立窗口”或双击桌面“本机工作台”即可启动。资源约每 3 秒采样，关闭全部窗口后约 4 分钟退出。</p><div class="buttons">${btn('assign','',field('send','准备对话任务'),'secondary')}${btn('close','','知道了','primary')}</div>`);
}
function newFile(kind){
  const [name,format]=categories[kind];
  const project=kind==='project', path=project?store.dev:store.output;
  const summary={docx:'包含会议目标、讨论与结论、行动清单。',xlsx:'包含任务、负责人、日期、状态下拉列表及备注。',pptx:'包含封面、工作进展、问题与对策、下一步计划。',project:'创建一个新的空目录，可以在对话中继续指定项目类型。'}[kind];
  show(project?'新建项目目录':`新建 ${format} · ${name}`,`<p class="explain">${summary}</p><form id="createForm" data-kind="${kind}"><label for="filename">${project?'项目':'文件'}名称</label><input type="text" id="filename" required autocomplete="off" maxlength="80" value="${project?'':name+' '+stamp(Date.now()/1000)}" placeholder="输入名称"><p class="hint">保存至 ${esc(path)}<br>遇到同名时自动编号，保留已有内容。</p><div class="buttons">${btn('close','','取消','secondary')}<button type="submit" class="primary">${icon('plus',16)}创建</button></div></form>`);
  $('#filename').focus();$('#filename').select();
}
function fileInfo(f,completed=''){
  if(!f)throw Error('列表已更新，请重新选择文件');
  const saved=parent(f.path).toLowerCase()===store.output.toLowerCase();
  let main='', locate=btn('folder',f.path,field('folder','资源管理器定位'),'secondary');
  let tip='该类型可定位和复制路径。工作台不会运行文件中的代码。';
  if(f.folder){
    main=btn('browse',f.path,field('folder','进入目录'),'primary');
    tip='可将项目路径带到对话中，说明后续开发要求。';
  }else if(saved && f.openable){
    main=btn('edit',f.path,field('external','打开成果'),'primary');
    tip='这是办公成果目录中的文件，打开后可继续编辑。';
  }else if(saved){
    main=btn('folder',f.path,field('folder','定位成果'),'primary');
    locate='';
    tip='文件已在“办公成果”中，可在资源管理器中定位并选择打开方式。';
  }else if(f.copyable){
    main=btn('copy',f.path,field('copy','另存工作副本'),'primary');
    tip='工作副本另存到“办公成果”。原件与已有同名副本均保留。';
  }
  show(completed||(f.folder?'文件夹操作':'文件操作'),`<div class="fileSummary">${fileMark(f)}<div><b>${esc(f.name)}</b><p class="path">${esc(f.path)}</p></div></div><p class="hint">${f.folder?'文件夹':readable(f.size)} · ${stamp(f.mtime)} ${localTime(f.mtime)}</p><p class="explain">${tip}</p><div class="actionList">${locate}${btn('clip',f.path,field('copy','复制路径'),'secondary')}${btn('assign',f.path,field('send','交给对话处理'),'secondary')}${f.folder?pinDir(f.path):''}</div><div class="buttons">${btn('close','','关闭','secondary')}${main}</div>`);
}
function updateTime(){
  const sample=$('#sampleTime');if(sample)sample.textContent=localTime(statusData.time);
}
function render(){
  buildNav();({home:renderHome,monitor,apps,office,dev,files})[view]();
}
async function go(target,opts={}){
  menu(false);hideSuggest();if(modal.open)modal.close();
  if(view==='dev'){
    projectScroll=$('#projectList')?.scrollTop||0;
    clearTimeout(projectTimer);clearTimeout(projectTyping);projectRequest++;
  }
  clearTimeout(appTyping);
  // A redraw while already here (for example after a brief disconnect) keeps what the user is searching for.
  if(target==='apps'&&view!=='apps'){appQuery='';appScroll=0;}
  const id=++requestID;
  view=target;selection=opts.filter||'全部';currentPath=opts.path||'';listing=null;
  window.scrollTo(0,0);
  if(target==='files' && (currentPath||opts.search)){
    buildNav();screen.innerHTML=pageTitle()+empty(opts.search?'正在按名称查找…':'正在读取目录…');
    try{
      const data=opts.search?await api('search',{term:opts.search,path:currentPath||null}):await api('list',{path:currentPath,sort,offset:opts.offset||0});
      if(id!==requestID)return;
      listing={...data,search:opts.search};if(data.path)currentPath=data.path;
    }catch(err){
      if(id!==requestID)return;
      currentPath='';toast(err.message);
    }
  }
  render();
  if(target==='home'||target==='office')await loadDocs(id);
  if(target==='dev')await loadProjects(!!opts.rescan);
}
async function loadDocs(id){
  const data=await api('recent');if(id!==requestID)return;
  docList=data;
  if(view==='home'&&$('#homeDocs'))$('#homeDocs').innerHTML=data.items.slice(0,5).map(f=>fileRow(f,true)).join('')||empty('常用目录中还没有文档');
  if(view==='office')office();
}
async function afterSave(f,heading){
  fileInfo(f,heading);
  const id=requestID;
  try{
    if(view==='dev'&&f.folder){
      projectQuery='';projectRole='全部';$('#projectSearch').value='';$('#projectList').scrollTop=0;
      await loadProjects();
    }else if(!f.folder && (view==='home'||view==='office'))await loadDocs(id);
    else if(view==='files' && currentPath && parent(f.path).toLowerCase()===currentPath.toLowerCase() && !listing?.search){
      const data=await api('list',{path:currentPath,sort,offset:listing?.offset||0});
      if(id===requestID){listing=data;files();}
    }
  }catch{notice('已成功保存，列表暂未更新，请手动刷新。');}
}
function hideSuggest(){suggestions.hidden=true;}
function openSuggest(){
  if(!ready)return;
  const text=q.value.trim(),key=text.toLowerCase().replace(/\s/g,''), plan=match(text,store);
  const choice=(type,val,ico,title,hint)=>btn(type,val,icon(ico,17)+`<b class="clip">${esc(title)}</b><small>${esc(hint)}</small>`,'choice');
  let items='';
  if(plan){
    const k=plan.type, names={window:'打开独立窗口',scene:'运行场景',folder:'打开目录',go:'切换页面',app:'启动应用',allApps:'Windows 应用列表',search:'搜索文件',searchPrompt:'输入关键词',new:'新建'};
    items+=choice(k==='folder'?'browse':k,plan.value,{window:'external',scene:'play',folder:'folder',go:plan.value,app:'apps',allApps:'apps',search:'search',searchPrompt:'search',new:'plus'}[k],text,names[k]);
  }
  if(text){
    items+=store.apps.filter(a=>a.id!==plan?.value&&(a.name.toLowerCase().replace(/\s/g,'').includes(key)||a.curated&&a.id.includes(key))).slice(0,4).map(a=>choice('app',a.id,'apps',a.name,'启动应用')).join('');
    items+=store.places.filter(d=>d.name.includes(text)&&d.path!==plan?.value).slice(0,2).map(p=>choice('browse',p.path,'folder',p.name,'进入目录')).join('');
    const draft=choice('draft',text,'send','将这条指令交给对话','复制后发送');
    const task=!plan&&(/^(请|帮我|把|将|整理|汇总|检查|分析|编写|开发|生成|新建|创建)/.test(text)||text.length>100);
    if(task)items=draft+items;
    if(!['search','searchPrompt'].includes(plan?.type)&&text.length<=100)items+=choice('search',text,'search',`查找「${text}」`,'常用目录');
    if(!task)items+=draft;
  } else{
    const downloads=store.places.find(p=>p.name==='下载');
    const first=downloads?choice('browse',downloads.path,'download','打开下载目录','文件管理'):choice('go','files','files','浏览本地目录','文件管理');
    items='<p class="hint">快捷指令</p>'+first+choice('go','monitor','monitor','查看内存','系统监控')+choice('new','xlsx','plus','新建表格','办公空间')+choice('assign','','send','准备对话任务','复制后发送');
  }
  suggestions.innerHTML=items; suggestions.hidden=false;
}
async function copyText(text){
  try{await navigator.clipboard.writeText(text);toast('已复制到剪贴板');return true;}
  catch{
    show('手动复制',`<p class="explain">当前窗口未允许自动复制，请按 Ctrl+C。</p><textarea id="manual" rows="5" readonly>${esc(text)}</textarea>`);
    $('#manual').select();return false;
  }
}
async function init(reload=false){
  if(refreshing)return;
  refreshing=true;
  try{
    const [info,m]=await Promise.all([api(reload?'refresh':'start'),api('status')]);
    store=info;statusData=m;ready=true;notice(info.pinWarning,'重新读取');
    await go(view,{filter:selection,path:currentPath,search:listing?.search,offset:listing?.offset,rescan:reload});
    if(reload)toast('数据已刷新');
  }catch(err){notice(err.message);}
  finally{refreshing=false;}
}
async function tick(){
  if(!ready||refreshing)return;
  try{
    statusData=await api('status');
    if(lastMsg){lastMsg='';await init();return;}
    if(document.hidden)return;
    updateTime();
    if($('#metrics'))$('#metrics').innerHTML=metrics();
    if($('#procs'))$('#procs').innerHTML=processes(view==='home'?5:30);
    if($('#drives')&&!$('#drives').matches(':focus-within'))$('#drives').innerHTML=disks();
    if(view==='monitor'){
      const vals=document.querySelectorAll('.kv b');
      if(vals[3])vals[3].textContent=usageTime();
      if(vals[4])vals[4].textContent=statusData.count;
      if(vals[5]&&statusData.battery)vals[5].textContent=statusData.battery.percent+'% · '+(statusData.battery.plugged?'接通电源':'使用电池');
    }
  }catch(err){
    lastMsg=err.message;notice(lastMsg);
    if($('#computer small'))$('#computer small').textContent='连接中断';
    if($('.live'))$('.live').textContent='数据已暂停';
  }
}
async function act(action,value){
  switch(action){
    case 'menu': return menu(!document.body.classList.contains('expanded'));
    case 'close': return modal.close();
    case 'help': return help();
    case 'refresh': return init(true);
    case 'rescan': if(tools?.scanning)return; return loadProjects(true);
    case 'projectRole': projectRole=value;return drawProjects();
    case 'window': await api('window');return toast('已请求打开独立窗口');
    case 'go': return go(value);
    case 'officeApps':return go('apps',{filter:'办公'});
    case 'filter': if(view==='apps')appScroll=0;selection=value;return view==='apps'?apps():office();
    case 'browse': return go('files',{path:value});
    case 'roots': return go('files');
    case 'offset':return go('files',{path:currentPath,offset:Number(value)});
    case 'search':return go('files',{search:value});
    case 'searchPrompt':await go('files');$('#localSearch input')?.focus();return;
    case 'app':await api('app',{id:value});return toast('已请求启动 '+(store.apps.find(a=>a.id===value)?.name||'应用'));
    case 'folder':await api('folder',{path:value});return toast('已请求资源管理器定位');
    case 'tool':await api('tool',{name:value});return toast('已请求定位 '+value);
    case 'allApps':await api('allApps');return toast('已请求打开 Windows 所有应用');
    case 'clip':return copyText(value);
    case 'assign':return assignment(value);
    case 'draft':return assignment('',value);
    case 'taskCopy': if(await copyText($('#task').value)){modal.close();toast('任务已复制，请粘贴到对话中发送');}return;
    case 'edit':await api('edit',{path:value});return modal.close();
    case 'info':return fileInfo([...(listing?.items||[]),...(docList?.items||[])].find(e=>e.path===value));
    case 'copy':{
      const f=await api('copy',{path:value});
      return afterSave(f,'已另存工作副本');
    }
    case 'new':return newFile(value);
    case 'pinProject':{
      const on=!projectPinned(value);
      store.pins=await api('pin',{kind:'project',value,on});
      toast(on?'已加到常用项目':'已从常用项目移除');
      // Redrawing the dev page must not jump the list back to where it was when the page was left.
      if(view==='dev')projectScroll=$('#projectList')?.scrollTop||0;
      if(modal.open)modal.close();render();return;
    }
    case 'ideOpen': return ideDialog(value);
    case 'ideOpenWith':{
      const [path,ide]=JSON.parse(value);
      await api('ideOpen',{path,ide});
      modal.close();return toast('正在用 '+(store.ides.find(t=>t.id===ide)?.name||'开发工具')+' 打开 '+baseName(path));
    }
    case 'scene':{
      const result=await api('sceneRun',{name:value});
      if(result.ok)return toast(`已启动「${value}」：${result.count} 项`);
      const nameOf=step=>step.type==='app'?(store.apps.find(a=>a.id===step.value)?.name||step.value):(label(step.value)||baseName(step.value));
      return show('场景没有全部启动',`<p class="explain">「${esc(value)}」里有 ${result.failed.length} 项没有打开，其余已启动。</p>${result.failed.map(step=>`<div class="fileRow"><span class="fileName"><b>${esc(nameOf(step))}</b><small>${esc(step.error||'位置不可访问')}</small></span></div>`).join('')}<div class="buttons">${btn('scenes','','管理场景','secondary')}${btn('close','','知道了','primary')}</div>`);
    }
    case 'scenes': return scenesDialog();
    case 'sceneForm': return sceneForm(value||null);
    case 'sceneDelete': return show('删除场景',`<p class="explain">确定删除「${esc(value)}」？只删除这个场景，不影响应用和目录。</p><div class="buttons">${btn('close','','取消','secondary')}${btn('sceneDeleteYes',value,field('trash','删除'),'primary')}</div>`);
    case 'sceneDeleteYes':{
      const saved=await api('sceneDelete',{name:value});
      store.scenes=saved.scenes;store.sceneWarning=saved.warning;
      modal.close();toast('已删除场景');return render();
    }
    case 'clipFiles':{
      const data=await pasteFiles();
      if(!data.total)toast('剪贴板里没有文件。请先在资源管理器里选中文件或文件夹，按 Ctrl+C');
      else if(!data.items.length)toast(`剪贴板里的 ${data.total} 个位置不在工作台可浏览的范围（隐藏、系统目录或本地磁盘之外）`);
      else toast(`已加入 ${data.items.length} 个路径`);
      return;
    }
    case 'pin':case 'star':{
      const kind=action==='pin'?'dir':'app',on=!store.pins[kind].includes(value);
      store.pins=await api('pin',{kind,value,on});
      toast(on?'已添加到常用项':'已取消收藏');
      if(view==='apps')appScroll=$('#appList')?.scrollTop||0;
      if(modal.open)modal.close();render();return;
    }
    case 'example':modal.close();q.focus();q.value=value;openSuggest();return;
  }
}
document.addEventListener('click',async e=>{
  const button=e.target.closest('button[data-action]');
  if(!e.target.closest('#command'))hideSuggest();
  if(!button)return;
  if(button.closest('#suggest')){hideSuggest();q.value='';q.blur();}
  const action=button.dataset.action;
  if(!ready && !['refresh','help','close','menu','window','taskCopy','assign'].includes(action))return;
  const lock=['copy','edit','window','app','allApps','tool','folder','pin','star','pinProject','ideOpenWith','scene','sceneDeleteYes','clipFiles'].includes(action);
  if(busy && lock)return;
  if(lock){busy=true;button.disabled=true;}
  try{await act(action,button.dataset.value||'');}
  catch(err){errorMessage(err);}
  finally{if(lock){busy=false;button.disabled=false;}}
});
document.addEventListener('submit',async e=>{
  e.preventDefault();const form=e.target;
  if(form.id==='query'){
    if(!q.value.trim())return openSuggest();
    if(suggestions.hidden)openSuggest();
    return suggestions.querySelector('.choice')?.click();
  }
  if(form.id==='localSearch'){
    const t=form.querySelector('input').value.trim();
    if(t)await go('files',{path:currentPath,search:t});return;
  }
  if(form.id==='sceneForm'&&!busy){
    busy=true;
    const submit=form.querySelector('button[type=submit]');submit.disabled=true;
    try{
      const steps=[...scenePicked].map(key=>{const i=key.indexOf(':');return {type:key.slice(0,i),value:key.slice(i+1)};});
      const saved=await api('sceneSave',{name:$('#sceneName').value,steps:JSON.stringify(steps),previous:sceneEditing});
      store.scenes=saved.scenes;store.sceneWarning=saved.warning;
      modal.close();toast('场景已保存');render();
    }catch(err){errorMessage(err);}
    finally{busy=false;submit.disabled=false;}
  }
  if(form.id==='createForm'&&!busy){
    busy=true;
    const submit=form.querySelector('button[type=submit]');submit.disabled=true;
    try{
      const f=await api('new',{kind:form.dataset.kind,name:$('#filename').value});
      await afterSave(f,f.folder?'已创建项目目录':'已创建办公文件');
    }catch(err){errorMessage(err);}
    finally{busy=false;submit.disabled=false;}
  }
});
document.addEventListener('change',e=>{
  if(e.target.id==='sort'){sort=e.target.value;go('files',{path:currentPath});}
  // Choices in the scene form are kept in a set, so filtering the app list does not drop them.
  if(e.target.matches('#sceneForm input[type=checkbox]')){
    const key=e.target.dataset.type+':'+e.target.dataset.value;
    if(e.target.checked)scenePicked.add(key);else scenePicked.delete(key);
    // A step that was only listed because it had gone disappears as soon as it is unticked.
    if(e.target.closest('.pick.gone'))$('#sceneAppList').innerHTML=sceneAppRows(),$('#sceneDirList').innerHTML=sceneDirRows();
  }
});
document.addEventListener('paste',e=>{
  if(e.target.id==='task'&&e.clipboardData&&[...e.clipboardData.types].includes('Files')&&!busy){
    e.preventDefault();busy=true;
    act('clipFiles','').catch(errorMessage).finally(()=>{busy=false;});
  }
});
// Long lists are rebuilt in one pass after a pause in typing, instead of once per keystroke.
document.addEventListener('input',e=>{
  if(e.target.id==='projectSearch'){
    projectQuery=e.target.value;clearTimeout(projectTyping);projectTyping=setTimeout(()=>{if(view==='dev')drawProjects();},120);
  }else if(e.target.id==='appSearch'){
    appQuery=e.target.value;clearTimeout(appTyping);appTyping=setTimeout(()=>{if(view==='apps')drawApps();},120);
  }else if(e.target.id==='sceneAppSearch'){
    sceneTerm=e.target.value;clearTimeout(sceneTyping);sceneTyping=setTimeout(()=>{const list=$('#sceneAppList');if(list&&modal.open)list.innerHTML=sceneAppRows();},120);
  }
});
q.addEventListener('input',openSuggest);q.addEventListener('focus',openSuggest);q.addEventListener('click',openSuggest);
document.addEventListener('keydown',e=>{
  if(e.isComposing||e.keyCode===229)return;
  // Enter in the app search only refreshes the list; it must not save the scene form.
  if(e.target.id==='sceneAppSearch'&&e.key==='Enter'){e.preventDefault();clearTimeout(sceneTyping);$('#sceneAppList').innerHTML=sceneAppRows();return;}
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!modal.open){e.preventDefault();q.focus();q.select();openSuggest();}
  if(e.key==='Escape'){hideSuggest();menu(false);q.blur();}
  if(!suggestions.hidden&&['ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault();const all=[q,...suggestions.querySelectorAll('button')];
    all[(all.indexOf(document.activeElement)+(e.key==='ArrowUp'?all.length-1:1))%all.length].focus();
  }
});
modal.addEventListener('click',e=>{if(e.target===modal&&!busy)modal.close();});
init();
async function pulse(){await tick();setTimeout(pulse,document.hidden?25000:3000);}
setTimeout(pulse,3000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick();});
