const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const src = fs.readFileSync(require.resolve('../web/app.js'), 'utf8');

function setup(){
  const actions={}, field={addEventListener(){},focus(){},value:'测试'}, element={...field,hidden:false,querySelectorAll:()=>[]};
  const doc={querySelectorAll(){return [];}, querySelector(s){return s==='#q'?field:element;},
    addEventListener(event, fn){actions[event]=fn;}};
  const ctx=vm.createContext({document:doc, fetch:()=>new Promise(()=>{}), setTimeout(){},clearTimeout(){},AbortSignal, events:[]});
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
