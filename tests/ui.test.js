const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const {match, readable} = require('../web/commands.js');
const src = fs.readFileSync(require.resolve('../web/app.js'), 'utf8');

function setup(){
  const actions={}, field={addEventListener(){},focus(){},value:'测试'}, element={...field,hidden:false,querySelectorAll:()=>[]};
  const doc={querySelectorAll(){return [];}, querySelector(s){return s==='#q'?field:element;},
    addEventListener(event, fn){actions[event]=fn;}};
  const ctx=vm.createContext({document:doc, fetch:()=>new Promise(()=>{}), setTimeout(){},clearTimeout(){},AbortSignal, match,readable,events:[]});
  vm.runInContext(src,ctx);
  return {actions, ctx};
}
test('输入法选词的按键留给输入法',()=>{
  const {actions}=setup();
  let prevented=false;
  actions.keydown({key:'ArrowDown',isComposing:true,preventDefault(){prevented=true;}});
  assert.equal(prevented,false);
});
test('顶部显示独立窗口文字入口，指令也通过同一动作启动',async()=>{
  const html=fs.readFileSync(require.resolve('../web/index.html'),'utf8');
  assert.match(html,/data-action="window"[^>]*>[^\n]*打开[^\n]*独立窗口/);
  const {ctx}=setup();
  vm.runInContext(`ready=true;store={places:[],apps:[]};q.value='打开独立窗口';openSuggest()`,ctx);
  assert.match(vm.runInContext('suggestions.innerHTML',ctx),/data-action="window"/);
  await vm.runInContext(`api=async name=>events.push(name);act('window','')`,ctx);
  assert.deepEqual(ctx.events,['window']);
});
test('本机项目默认展示完整列表，按分类、路径或标签过滤并转义文件名',()=>{
  const {ctx}=setup();
  ctx.rows=Array.from({length:143},(_,i)=>({name:'项目&'+i,path:`C:\\组${i}\\项目&${i}`,tags:i===142?['Git','Python']:['Maven'],role:i===142?'组件':i%2?'主项目':'子项目'}));
  const html=vm.runInContext(`view='dev';store={places:[],apps:[],roots:[]};tools={projects:rows,environment:[],drives:['C:']};projectContent()`,ctx);
  assert.equal(html.match(/class="projectRow"/g)?.length,143);
  assert.match(html,/项目&amp;142/);
  assert.doesNotMatch(html,/项目&142/);
  assert.equal(vm.runInContext(`projectQuery='pyTHON';matchingProjects().length`,ctx),1);
  assert.equal(vm.runInContext(`projectQuery='组142/';matchingProjects()[0].name`,ctx),'项目&142');
  assert.equal(vm.runInContext(`projectRole='主项目';matchingProjects().length`,ctx),0);
  assert.equal(vm.runInContext(`projectQuery='';matchingProjects().length`,ctx),71);
  assert.match(vm.runInContext(`projectRole='组件';projectContent()`,ctx),/复制项目任务/);
});
test('离开开发空间后，迟到的扫描结果不再更新页面',async()=>{
  const {ctx}=setup();
  await vm.runInContext(`view='dev';tools={projects:[]};api=async()=>{view='office';return {projects:[{name:'旧数据'}]};};loadProjects()`,ctx);
  assert.equal(vm.runInContext('tools.projects.length',ctx),0);
});
test('扫描进行中筛选无结果时提示没有匹配项，而不是正在识别',()=>{
  const {ctx}=setup();
  vm.runInContext(`tools={scanning:true,scanError:'',projects:[{name:'已有',path:'C:\\\\a',tags:['Git'],role:'主项目'}]};projectQuery='zzz'`,ctx);
  assert.match(vm.runInContext(`projectContent()`,ctx),/没有匹配项/);
  assert.doesNotMatch(vm.runInContext(`projectContent()`,ctx),/正在识别/);
  vm.runInContext(`tools.projects=[]`,ctx);
  assert.match(vm.runInContext(`projectContent()`,ctx),/正在识别/);
});
test('轮询不重写状态未变的重新扫描按钮并保留焦点，筛选输入经过防抖',()=>{
  const {actions,ctx}=setup();
  const original=ctx.document.querySelector('x'), events=ctx.events;
  const state={textContent:'',classList:{toggle(){}}}, button={attrs:{},written:0,
    setAttribute(k,v){this.attrs[k]=v;},removeAttribute(k){delete this.attrs[k];},getAttribute(k){return this.attrs[k]??null;},
    set innerHTML(v){this.written++;},get innerHTML(){return '';}};
  ctx.document.querySelector=s=>s==='#scanState'?state:s.includes('rescan')?button:original;
  vm.runInContext(`tools={scanning:true,checked:5,skipped:0,drives:['C:\\\\'],scanError:''}`,ctx);
  vm.runInContext(`scanState();scanState()`,ctx);
  assert.equal(button.written,1);
  assert.equal(button.attrs['aria-disabled'],'true');
  assert.match(state.textContent,/本地磁盘 C:/);
  vm.runInContext(`tools.scanning=false`,ctx);
  vm.runInContext(`scanState()`,ctx);
  assert.equal(button.written,2);
  assert.equal(button.attrs['aria-disabled'],undefined);
  vm.runInContext(`tools.scanning=true;loadProjects=()=>events.push('rescan');`,ctx);
  vm.runInContext(`act('rescan','')`,ctx);
  vm.runInContext(`tools.scanning=false;act('rescan','')`,ctx);
  assert.deepEqual(events,['rescan']);
  const delays=[];
  ctx.setTimeout=(fn,ms)=>delays.push(ms);
  vm.runInContext(`view='dev';projectQuery='';drawProjects=()=>events.push('drawn');`,ctx);
  actions.input({target:{id:'projectSearch',value:'项'}});
  assert.deepEqual(events,['rescan']);
  assert.equal(vm.runInContext('projectQuery',ctx),'项');
  assert.deepEqual(delays,[120]);
});
test('创建已完成时，刷新失败不会让用户重复提交',async()=>{
  const {actions,ctx}=setup();
  vm.runInContext(`api=async()=>({name:'测试.xlsx',folder:false}); fileInfo=f=>events.push('saved');
    loadDocs=async()=>{throw Error('刷新失败');}; errorMessage=()=>events.push('error');`,ctx);
  await actions.submit({preventDefault(){},target:{id:'createForm',dataset:{kind:'xlsx'},querySelector(){return {};}}});
  assert.deepEqual(ctx.events,['saved']);
});
test('慢速复制使用独立的请求等待策略',async()=>{
  const {ctx}=setup();
  vm.runInContext(`AbortSignal={timeout:n=>n}; fetch=async (url,options)=>{events.push(options.signal);return {ok:true,json:async()=>({})};};`,ctx);
  await vm.runInContext(`api('copy',{path:'file.txt'})`,ctx);
  assert.ok(!ctx.events[0]||ctx.events[0]>=120000);
});
test('收藏不可读时首页仍会显示，保留修复提示',async()=>{
  const {ctx}=setup();
  vm.runInContext(`refreshing=false;api=async()=>({pinWarning:'请检查收藏.json'});
    notice=m=>events.push(m);go=async page=>events.push(page);`,ctx);
  await vm.runInContext('init()',ctx);
  assert.deepEqual(ctx.events,['请检查收藏.json','home']);
});
test('缺少下载目录时，快捷项不会把用户带到其他位置',()=>{
  const {ctx}=setup();
  const html=vm.runInContext(`ready=true;q.value='';store={places:[],output:'成果',apps:[]};openSuggest();suggestions.innerHTML`,ctx);
  assert.doesNotMatch(html,/打开下载目录/);
  assert.match(html,/文件管理/);
});
test('搜索指令缺少关键词时聚焦文件搜索框',async()=>{
  const {ctx}=setup();
  vm.runInContext(`go=async page=>events.push(page); document.querySelector=s=>({focus:()=>events.push(s)});`,ctx);
  await vm.runInContext(`act('searchPrompt','')`,ctx);
  assert.deepEqual(ctx.events,['files','#localSearch input']);
});
test('不能直接打开的成果只定位，不重复生成副本',()=>{
  const {ctx}=setup();
  vm.runInContext(`store={output:'成果'};show=(title,html)=>events.push(html);`,ctx);
  for(const ext of ['md','csv']){
    ctx.file={path:`成果\\样例.${ext}`,name:`样例.${ext}`,ext,copyable:true,openable:false,size:10,mtime:1};
    vm.runInContext(`fileInfo(file)`,ctx);
    const html=ctx.events.pop();
    assert.doesNotMatch(html,/data-action="copy"/);
    assert.match(html,/定位成果/);
    assert.equal(html.match(/data-action="folder"/g)?.length,1);
    ctx.file.path=`原件\\样例.${ext}`;
    vm.runInContext(`fileInfo(file)`,ctx);
    assert.match(ctx.events.pop(),/另存工作副本/);
  }
});
test('应用中心列出全部应用，可按分类和名称筛选',()=>{
  const {ctx}=setup();
  vm.runInContext(`store={apps:[{id:'word',name:'Word',category:'办公',curated:true},{id:'a1',name:'QQ',category:'沟通'},{id:'a2',name:'网易云音乐',category:'影音娱乐'},{id:'a3',name:'Clash Verge',category:'工具'},{id:'a4',name:'QQ 音乐',category:'影音娱乐'}],pins:{app:['a1'],dir:[]}};view='apps';selection='全部';appQuery='';`,ctx);
  const names=expr=>Array.from(vm.runInContext(`${expr}.map(a=>a.name)`,ctx));
  assert.deepEqual(names('visibleApps()'),['Word','QQ','网易云音乐','Clash Verge','QQ 音乐']);
  vm.runInContext(`appQuery='  qq '`,ctx);
  assert.deepEqual(names('visibleApps()'),['QQ','QQ 音乐']);
  vm.runInContext(`appQuery='';selection='已收藏'`,ctx);
  assert.deepEqual(names('visibleApps()'),['QQ']);
  vm.runInContext(`selection='影音娱乐'`,ctx);
  assert.deepEqual(names('visibleApps()'),['网易云音乐','QQ 音乐']);
  vm.runInContext(`selection='全部'`,ctx);
  const pills=vm.runInContext('appPills()',ctx);
  assert.deepEqual([...pills.matchAll(/data-value="([^"]+)"/g)].map(m=>m[1]),['全部','已收藏','办公','沟通','影音娱乐','工具']);
  const html=vm.runInContext('appsPage()',ctx);
  assert.match(html,/id="appSearch"/);
  assert.match(html,/5 个应用/);
  assert.match(html,/id="appList"/);
  assert.match(html,/Windows 所有应用/);
  vm.runInContext(`appQuery='不存在的软件'`,ctx);
  assert.match(vm.runInContext('appsPage()',ctx),/没有匹配的应用/);
});
test('指令框按名称找到开始菜单里的应用，不用内部编号匹配',()=>{
  const {ctx}=setup();
  vm.runInContext(`ready=true;store={apps:[{id:'0a1b2c3d4e5f',name:'QQ',category:'沟通'},{id:'idea',name:'IntelliJ IDEA',category:'开发',curated:true}],places:[],pins:{app:[],dir:[]},output:'',roots:[]};`,ctx);
  vm.runInContext(`q.value='0a1b';openSuggest()`,ctx);
  assert.doesNotMatch(vm.runInContext('suggestions.innerHTML',ctx),/data-action="app"/);
  vm.runInContext(`q.value='ide';openSuggest()`,ctx);
  assert.match(vm.runInContext('suggestions.innerHTML',ctx),/IntelliJ IDEA</);
  vm.runInContext(`q.value='qq';openSuggest()`,ctx);
  assert.match(vm.runInContext('suggestions.innerHTML',ctx),/data-value="0a1b2c3d4e5f"/);
});
test('应用搜索经过防抖，页面显示无法读取的开始菜单条目',()=>{
  const {actions,ctx}=setup();
  vm.runInContext(`store={apps:[{id:'a1',name:'QQ',category:'沟通'}],pins:{app:[],dir:[]},appWarning:'开始菜单里有 2 个条目无法读取，未列入。'};view='apps';selection='全部';appQuery='';`,ctx);
  assert.match(vm.runInContext('appsPage()',ctx),/开始菜单里有 2 个条目无法读取/);
  const delays=[];
  ctx.setTimeout=(fn,ms)=>delays.push(ms);
  vm.runInContext(`drawApps=()=>events.push('drawn');`,ctx);
  actions.input({target:{id:'appSearch',value:'QQ'}});
  assert.deepEqual(ctx.events,[]);
  assert.equal(vm.runInContext('appQuery',ctx),'QQ');
  assert.deepEqual(delays,[120]);
});
test('应用搜索词只在重新进入应用中心时清空，星标操作保留滚动位置',async()=>{
  const {ctx}=setup();
  ctx.window={scrollTo(){}};
  vm.runInContext(`store={apps:[{id:'a1',name:'QQ',category:'沟通'}],pins:{app:[],dir:[]}};view='apps';appQuery='qq';appScroll=0;
    render=()=>events.push('render:'+appQuery);loadDocs=async()=>{};menu=()=>{};`,ctx);
  await vm.runInContext(`go('apps')`,ctx);
  await vm.runInContext(`go('home')`,ctx);
  assert.equal(vm.runInContext('appQuery',ctx),'qq');
  await vm.runInContext(`go('apps')`,ctx);
  assert.equal(vm.runInContext('appQuery',ctx),'');
  vm.runInContext(`$('#appList').scrollTop=140;appScroll=140;`,ctx);
  await vm.runInContext(`act('filter','沟通')`,ctx);
  assert.equal(vm.runInContext('appScroll',ctx),0);
});
