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
test('复杂指令不会自动执行',()=>{
  assert.equal(match('打开Excel然后发给同事',data),null);
  assert.equal(match('帮我汇总这两个文件',data),null);
  assert.equal(match('',data),null);
});
test('资源单位',()=>{
  assert.equal(readable(1024), '1 KB');
  assert.equal(readable(1.25*1024**3,2), '1.25 GB');
  assert.equal(readable(0),'0 B');
});
