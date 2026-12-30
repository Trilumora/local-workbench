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
  const html=vm.runInContext(`view='dev';store={places:[],apps:[],roots:[],pins:{project:[]},ides:[]};tools={projects:rows,environment:[],drives:['C:']};projectContent()`,ctx);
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
  assert.match(vm.runInContext(`headerActions`,ctx),/Windows 所有应用/);
  assert.doesNotMatch(html,/Windows 所有应用/);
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
test('首页列出常用项目和一键场景，项目行带星标与开发工具按钮',()=>{
  const {ctx}=setup();
  vm.runInContext(`store={apps:[],places:[],pins:{app:[],dir:[],project:['C:\\\\dev\\\\wms']},ides:[{id:'idea',name:'IntelliJ IDEA'}],scenes:[{name:'上班',steps:[{type:'app',value:'weixin'}]}],sceneWarning:''};`,ctx);
  const projects=vm.runInContext(`projectsPanel()`,ctx);
  assert.match(projects,/常用项目/);
  assert.match(projects,/wms/);
  assert.match(projects,/data-action="ideOpen"/);
  assert.match(projects,/data-action="pinProject"[^>]*aria-label="取消常用项目"/);
  const scenes=vm.runInContext(`scenesPanel()`,ctx);
  assert.match(scenes,/data-action="scene" data-value="上班"/);
  assert.match(scenes,/data-action="scenes"/);
  vm.runInContext(`store.scenes=[];store.sceneWarning='场景文件无法读取'`,ctx);
  assert.match(vm.runInContext(`scenesPanel()`,ctx),/场景文件无法读取/);
  vm.runInContext(`store.pins.project=[]`,ctx);
  assert.match(vm.runInContext(`projectsPanel()`,ctx),/在开发空间给项目点星标/);
  const row=vm.runInContext(`projectRow({name:'wms',path:'C:\\\\dev\\\\wms',tags:['Git'],role:'主项目'})`,ctx);
  assert.match(row,/data-action="ideOpen"/);
  assert.match(row,/data-action="pinProject"[^>]*aria-label="设为常用项目"/);
  vm.runInContext(`store.ides=[]`,ctx);
  assert.doesNotMatch(vm.runInContext(`projectsPanel()`,ctx),/data-action="ideOpen"/);
});
test('运行场景和切换常用项目调用对应接口',async()=>{
  const {ctx}=setup();
  vm.runInContext(`store={pins:{project:['C:\\\\a']},apps:[],ides:[]};api=async (name,data)=>{events.push([name,data]);return name==='sceneRun'?{ok:true,count:2,failed:[]}:store.pins;};toast=m=>events.push(m);render=()=>{};`,ctx);
  await vm.runInContext(`act('scene','上班')`,ctx);
  await vm.runInContext(`act('pinProject','C:\\\\b')`,ctx);
  await vm.runInContext(`act('pinProject','C:\\\\a')`,ctx);
  assert.equal(JSON.stringify(ctx.events),JSON.stringify([['sceneRun',{name:'上班'}],'已启动「上班」：2 项',['pin',{kind:'project',value:'C:\\b',on:true}],'已加到常用项目',['pin',{kind:'project',value:'C:\\a',on:false}],'已从常用项目移除']));
});
test('粘贴文件把剪贴板里的路径追加到任务文本并去重',async()=>{
  const {ctx}=setup();
  vm.runInContext(`api=async name=>({items:[{path:'C:\\\\a\\\\b.txt'},{path:'C:\\\\a\\\\c.txt'}]});toast=m=>events.push(m);`,ctx);
  const task=vm.runInContext(`$('#task')`,ctx);
  task.value='请帮我处理：\nC:\\a\\b.txt\n';
  await vm.runInContext(`pasteFiles()`,ctx);
  assert.equal(task.value,'请帮我处理：\nC:\\a\\b.txt\nC:\\a\\c.txt');
});
test('任务弹窗提供粘贴文件按钮，空剪贴板给出提示',async()=>{
  const {ctx}=setup();
  vm.runInContext(`store={output:'成果'};show=(t,h)=>events.push(h);`,ctx);
  vm.runInContext(`assignment('')`,ctx);
  assert.match(ctx.events.pop(),/data-action="clipFiles"/);
  vm.runInContext(`api=async()=>({items:[]});toast=m=>events.push(m);`,ctx);
  await vm.runInContext(`act('clipFiles','')`,ctx);
  assert.match(ctx.events.pop(),/剪贴板里没有文件/);
});
test('场景管理弹窗列出已有场景，表单只列常用应用并随搜索扩展',()=>{
  const {ctx}=setup();
  vm.runInContext(`store={apps:[{id:'word',name:'Word',curated:true},{id:'x1',name:'QQ音乐'}],places:[{name:'桌面',path:'C:\\\\Users\\\\a\\\\Desktop'}],output:'C:\\\\o',dev:'C:\\\\d',pins:{app:[],dir:[],project:['C:\\\\dev\\\\wms']},ides:[],scenes:[{name:'上班',steps:[{type:'app',value:'word'},{type:'folder',value:'C:\\\\o'}]}]};show=(t,h)=>events.push([t,h]);`,ctx);
  vm.runInContext(`scenesDialog()`,ctx);
  const [title,list]=ctx.events.pop();
  assert.equal(title,'一键场景');
  assert.match(list,/data-action="sceneForm"/);
  assert.match(list,/data-action="sceneDelete" data-value="上班"/);
  vm.runInContext(`sceneForm('上班')`,ctx);
  const [,form]=ctx.events.pop();
  assert.match(form,/id="sceneForm"/);
  assert.match(form,/data-type="app" data-value="word" checked/);
  assert.match(form,/data-type="folder" data-value="C:[^"]*Desktop"/);
  assert.match(form,/data-type="folder" data-value="C:\\o" checked/);
  assert.match(form,/data-type="folder" data-value="C:[^"]*wms"/);
  assert.doesNotMatch(form,/QQ音乐/);
  vm.runInContext(`sceneTerm='qq';sceneAppRows()`,ctx);
  assert.match(vm.runInContext(`sceneAppRows()`,ctx),/QQ音乐/);
  assert.doesNotMatch(vm.runInContext(`sceneAppRows()`,ctx),/>Word</);
});
test('场景表单把不在候选里的已选步骤显示为已失效，可以取消',()=>{
  const {ctx}=setup();
  vm.runInContext(`store={apps:[{id:'word',name:'Word',curated:true}],places:[{name:'桌面',path:'C:\\\\Desktop'}],output:'C:\\\\o',dev:'C:\\\\d',pins:{app:[],dir:[],project:[]},ides:[],scenes:[{name:'旧',steps:[{type:'app',value:'gone'},{type:'folder',value:'C:\\\\gone'}]}]};show=(t,h)=>events.push(h);sceneForm('旧');`,ctx);
  const apps=vm.runInContext(`sceneAppRows()`,ctx), dirs=vm.runInContext(`sceneDirRows()`,ctx);
  assert.match(apps,/data-type="app" data-value="gone" checked/);
  assert.match(apps,/已失效/);
  assert.match(dirs,/data-type="folder" data-value="C:\\gone" checked/);
  assert.match(dirs,/已失效/);
});
test('场景运行失败时列出原因，保存和删除直接更新列表而不全量刷新',async()=>{
  const {ctx}=setup();
  vm.runInContext(`store={scenes:[{name:'上班',steps:[]}],pins:{project:[],dir:[],app:[]},apps:[],ides:[]};modal.close=()=>events.push('close');`,ctx);
  vm.runInContext(`api=async()=>({ok:false,count:2,failed:[{type:'app',value:'gone',error:'找不到该应用'}]});show=(t,h)=>events.push(h);toast=m=>events.push(m);`,ctx);
  await vm.runInContext(`act('scene','上班')`,ctx);
  assert.match(ctx.events.pop(),/找不到该应用/);
  vm.runInContext(`api=async (name,data)=>({scenes:[],warning:''});init=async()=>events.push('init');render=()=>events.push('render');toast=m=>events.push(m);`,ctx);
  await vm.runInContext(`act('sceneDeleteYes','上班')`,ctx);
  assert.equal(vm.runInContext(`store.scenes.length`,ctx),0);
  assert.equal(JSON.stringify(ctx.events),JSON.stringify(['close','已删除场景','render']));
});
test('剪贴板里有文件但都不在可浏览范围时说明原因',async()=>{
  const {ctx}=setup();
  vm.runInContext(`api=async()=>({items:[],total:3});toast=m=>events.push(m);`,ctx);
  await vm.runInContext(`act('clipFiles','')`,ctx);
  assert.match(ctx.events.pop(),/不在工作台可浏览的范围/);
});
test('标题和页面操作放在顶栏，侧栏用图标方块，空列表用玻璃插图',()=>{
  const {ctx}=setup();
  const nodes={};
  ctx.document.querySelector=s=>s==='#q'?ctx.document.querySelector('#q'):(nodes[s]??={textContent:'',innerHTML:''});
  vm.runInContext(`store={places:[{name:'桌面',path:'C:\\\\Desktop'}],pins:{dir:[],app:[],project:[]},output:'C:\\\\o',device:{os:'Windows 11'}};view='apps';`,ctx);
  vm.runInContext(`buildNav()`,ctx);
  const nav=nodes['#nav'].innerHTML, computer=nodes['#computer'].innerHTML;
  assert.match(nav,/class="navTile"/);
  assert.match(nav,/navitem selected"[^>]*><span class="navTile">[\s\S]*?navChevron/);
  assert.equal((nav.match(/navChevron/g)||[]).length,1);
  assert.match(computer,/navChevron/);
  assert.equal(nodes['#pageHeadingTitle'].textContent,'应用中心');
  assert.match(nodes['#pageHeadingSub'].textContent,/开始菜单/);
  assert.equal(vm.runInContext(`pageTitle(btn('go','dev','','primary'))`,ctx),'');
  assert.match(nodes['#pageActions'].innerHTML,/data-action="go" data-value="dev"/);
  assert.match(vm.runInContext(`empty('还没有','plane')`,ctx),/<svg class="art"[\s\S]*artPlane[\s\S]*还没有/);
  assert.doesNotMatch(vm.runInContext(`empty('还没有')`,ctx),/<svg/);
  assert.match(vm.runInContext(`field('plus','新建项目')`,ctx),/<span class="label">新建项目<\/span>/);
});
test('统计卡的趋势只在与一分钟前相差明显时显示',()=>{
  const {ctx}=setup();
  assert.equal(vm.runInContext(`trendChip([1,2,3])`,ctx),'');
  assert.equal(vm.runInContext(`trendChip(Array(30).fill(12))`,ctx),'');
  assert.equal(vm.runInContext(`trendChip([...Array(25).fill(12),...Array(5).fill(12.8)])`,ctx),'');
  assert.match(vm.runInContext(`trendChip([...Array(20).fill(10),...Array(10).fill(20)])`,ctx),/trendChip bad" title="较 1 分钟前">↑ 10%/);
  assert.match(vm.runInContext(`trendChip([...Array(20).fill(40),...Array(10).fill(35.5)])`,ctx),/trendChip good" title="较 1 分钟前">↓ 4\.5%/);
  assert.match(vm.runInContext(`trendChip([...Array(20).fill(10),...Array(10).fill(20)],true)`,ctx),/trendChip good/);
});
