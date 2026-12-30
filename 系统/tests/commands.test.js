const test = require('node:test');
const assert = require('node:assert/strict');
const {match, readable} = require('../web/commands.js');
const data={apps:[{name:'Excel',id:'excel'},{name:'IntelliJ IDEA',id:'idea'}],places:[{name:'下载',path:'D:\\下载'},{name:'文档',path:'D:\\文档'}]};
test('中文动作与目录',()=>{
  assert.deepEqual(match('打开下载目录',data),{type:'folder',value:'D:\\下载'});
  assert.deepEqual(match('打开 文档文件夹',data),{type:'folder',value:'D:\\文档'});
  assert.deepEqual(match('打开EXCEL',data),{type:'app',value:'excel'});
  assert.deepEqual(match('启动 idea',data),{type:'app',value:'idea'});
});
test('区分检索、新建、系统监控',()=>{
  assert.deepEqual(match('搜索 合同',data),{type:'search',value:'合同'});
  assert.deepEqual(match('新建表格',data),{type:'new',value:'xlsx'});
  assert.deepEqual(match('查看内存',data),{type:'go',value:'monitor'});
});
test('检索指令必须包含关键词，否则转到输入框',()=>{
  for(const command of ['搜索','查找','搜一下','搜文件','找文件','搜','搜索：','查找 : ']){
    assert.deepEqual(match(command,data),{type:'searchPrompt',value:''});
  }
  assert.deepEqual(match('搜索：合同',data),{type:'search',value:'合同'});
  assert.deepEqual(match('搜文件 预算',data),{type:'search',value:'预算'});
});
test('复杂指令不会自动执行',()=>{
  assert.equal(match('打开Excel然后发给同事',data),null);
  assert.equal(match('帮我汇总这两个文件',data),null);
  assert.equal(match('',data),null);
});
test('独立窗口和本机项目可以从指令框打开',()=>{
  assert.deepEqual(match('请打开独立窗口',data),{type:'window',value:''});
  assert.deepEqual(match('查看本机项目',data),{type:'go',value:'dev'});
  assert.equal(match('打开独立窗口然后执行脚本',data),null);
});
test('资源单位',()=>{
  assert.equal(readable(1024), '1 KB');
  assert.equal(readable(1.25*1024**3,2), '1.25 GB');
  assert.equal(readable(0),'0 B');
});
test('打开已有位置与新建目录分开处理',()=>{
  const sample={...data,places:[...data.places,{name:'新建项目',path:'C:\\我的项目'}]};
  assert.deepEqual(match('打开新建项目目录',sample),{type:'folder',value:'C:\\我的项目'});
  assert.deepEqual(match('新建项目',sample),{type:'new',value:'project'});
  assert.deepEqual(match('创建项目目录',sample),{type:'new',value:'project'});
  assert.deepEqual(match('请帮我打开文档',sample),{type:'folder',value:'D:\\文档'});
});
test('开始菜单里的应用按名称启动',()=>{
  const sample={...data,apps:[...data.apps,{id:'0a1b2c3d4e5f',name:'QQ'},{id:'9f8e7d6c5b4a',name:'网易云音乐'},{id:'1a2b3c4d5e6f',name:'Clash Verge'}]};
  assert.deepEqual(match('打开QQ',sample),{type:'app',value:'0a1b2c3d4e5f'});
  assert.deepEqual(match('启动 网易云音乐',sample),{type:'app',value:'9f8e7d6c5b4a'});
  assert.deepEqual(match('打开 clash verge',sample),{type:'app',value:'1a2b3c4d5e6f'});
  assert.equal(match('打开QQ音乐',sample),null);
});
test('场景可以用名字或“开始 + 名字”运行',()=>{
  const scenes={...data,scenes:[{name:'上班',steps:[]},{name:'周末 整理',steps:[]}]};
  assert.deepEqual(match('开始上班',scenes),{type:'scene',value:'上班'});
  assert.deepEqual(match('执行 上班',scenes),{type:'scene',value:'上班'});
  assert.deepEqual(match('运行场景 周末整理',scenes),{type:'scene',value:'周末 整理'});
  assert.deepEqual(match('上班',scenes),{type:'scene',value:'上班'});
  assert.equal(match('开始',scenes),null);
  assert.equal(match('开始下班',scenes),null);
  assert.equal(match('开始上班',data),null);
  assert.deepEqual(match('打开下载目录',scenes),{type:'folder',value:'D:\\下载'});
});
test('「打开 + 名字」仍然打开应用，场景只在裸名字或带动词时匹配',()=>{
  const both={...data,apps:[...data.apps,{id:'wechat',name:'微信'}],scenes:[{name:'微信',steps:[]}]};
  assert.deepEqual(match('打开微信',both),{type:'app',value:'wechat'});
  assert.deepEqual(match('启动微信',both),{type:'app',value:'wechat'});
  assert.deepEqual(match('微信',both),{type:'scene',value:'微信'});
  assert.deepEqual(match('开始微信',both),{type:'scene',value:'微信'});
});
test('磁盘和绝对目录在本机浏览，并可准备对话任务',()=>{
  assert.deepEqual(match('打开 C 盘',data),{type:'folder',value:'C:\\'});
  assert.deepEqual(match('进入 C:\\Dev\\My App',data),{type:'folder',value:'C:\\Dev\\My App'});
  assert.deepEqual(match('打开所有应用',data),{type:'allApps',value:''});
  assert.equal(match('打开 C:\\Dev 并运行',data),null);
});
