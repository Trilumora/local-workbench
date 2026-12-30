'use strict';
function readable(bytes, precision=1) {
  if (!(bytes > 0)) return '0 B';
  const i=Math.max(0,Math.min(4,Math.floor(Math.log(bytes)/Math.log(1024))));
  return `${+(bytes/1024**i).toFixed(precision)} ${['B','KB','MB','GB','TB'][i]}`;
}
function match(input,data) {
  let q=input.trim();
  if (!q) return null;
  const result=(type,value)=>({type,value});
  const s=q.match(/^(?:搜索|查找|搜一下|搜文件|找文件|搜)\s*[:：]?\s*(.*)$/i);
  if (s) return s[1].trim()?result('search',s[1].trim()):result('searchPrompt','');
  const prefix=/^(?:请帮我|帮我|请)?(?:打开|启动|进入|查看|看看|切换到)/;
  const open=prefix.test(q);
  const raw=q.replace(prefix,'').trim();
  const drive=raw.match(/^([a-z])\s*(?:盘|[:：])$/i);
  if(drive)return result('folder',drive[1].toUpperCase()+':\\');
  if(/^[A-Za-z]:[\\/][^:*?"<>|]*$/.test(raw) && !/(然后|并运行|并执行|再打开)/.test(raw))return result('folder',raw.replaceAll('/','\\'));
  q=raw.replace(/\s/g,'').toLowerCase();
  if(q==='独立窗口'||q==='工作台独立窗口')return result('window','');
  if(['所有应用','全部软件','所有软件','全部应用'].includes(q))return result('allApps','');
  const shortcuts={home:['概览','工作概览','首页','主页'],apps:['应用中心','常用应用','应用','软件'],monitor:['监控','系统监控','电脑状态','系统状态','cpu','内存','网络','磁盘','进程','资源占用'],dev:['开发','开发空间','项目','本机项目','所有项目','开发环境'],office:['办公','办公空间','最近文件','最近文档'],files:['文件管理','所有文件','文件','我的电脑','此电脑']};
  const create={xlsx:['表格','excel','台账','工作台账'],docx:['word','文档','会议纪要'],pptx:['ppt','演示文稿','汇报','powerpoint'],project:['项目','项目目录']};
  if (!open && /^(新建|创建)/.test(q)) {
    for (const key of Object.keys(create)) if (create[key].includes(q.slice(2))) return result('new',key);
  }
  for (const key of Object.keys(shortcuts)) if(shortcuts[key].includes(q)) return result('go',key);
  const dir=data.places.find(p=>p.name===q.replace(/(文件夹|目录)$/,''));
  if(dir) return result('folder',dir.path);
  // Scenes run by name, or with a short verb in front: "开始上班".
  if (Array.isArray(data.scenes)) {
    const key=s=>String(s.name||'').replace(/\s/g,'').toLowerCase();
    // "打开微信" keeps opening the app; a bare name or a verb in front runs the scene.
    const hit=data.scenes.find(s=>key(s)&&['开始','执行','运行','开始场景','执行场景','运行场景'].some(prefix=>q===prefix+key(s))||!open&&key(s)===q);
    if(hit) return result('scene',hit.name);
  }
  const aliases={ppt:'powerpoint',微信开发工具:'wxdev',谷歌浏览器:'chrome',浏览器:'edge',资源管理器:'explorer',任务管理器:'taskmgr',命令行:'terminal'};
  const app=data.apps.find(a=>a.id===q || a.id===aliases[q] || a.name.toLowerCase().replace(/\s/g,'')===q);
  return app ? result('app',app.id) : null;
}
if (typeof module !== 'undefined') module.exports={match,readable};
