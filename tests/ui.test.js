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
