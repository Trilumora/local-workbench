"""Windows adapters. Only catalog entries can be started by name."""
from collections import deque
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import winreg

import psutil
import pythoncom
import pywintypes
import win32api
import win32clipboard
import win32con
import win32gui
from PIL import Image
from threading import Thread
from win32com.shell import shell, shellcon


PROGRAMS = Path(os.environ['ProgramFiles'])
X86 = Path(os.environ['ProgramFiles(x86)'])
LOCAL = Path(os.environ['LOCALAPPDATA'])
SYS = Path(win32api.GetSystemDirectory())
WIN = SYS.parent
OFFICE = PROGRAMS / 'Microsoft Office/Root/Office16'
# pywin32 takes shell SIGDN flags as a signed C long, hence the negative form.
SIGDN_PARSING = 0x80018000 - (1 << 32)
# Other names and Start menu ids of fixed-list applications, so they are not listed twice.
CURATED_ALIASES = {
    'word': ('Microsoft.Office.WORD.EXE.15', 'Microsoft Word'), 'excel': ('Microsoft.Office.EXCEL.EXE.15', 'Microsoft Excel'),
    'powerpoint': ('Microsoft.Office.POWERPNT.EXE.15', 'Microsoft PowerPoint'), 'onenote': ('Microsoft.Office.ONENOTE.EXE.15',),
    'weixin': ('WeChat', 'Weixin'), 'feishu': ('com.electron.Feishu', 'Lark'), 'dingtalk': ('ali.dingtalk.release',),
    'hbuilder': ('HBuilderX',), 'wxdev': ('WeChat DevTools',), 'terminal': ('Microsoft.WindowsTerminal_8wekyb3d8bbwe!App', 'Terminal'),
    'opencode': ('ai.opencode.desktop',), 'gitbash': ('GitForWindows.Bash',), 'edge': ('MSEdge', 'Microsoft Edge'),
    'chrome': ('Chrome', 'Google Chrome'), 'explorer': ('Microsoft.Windows.Explorer', '文件资源管理器', 'File Explorer', 'Windows Explorer'),
    'taskmgr': ('Task Manager',), 'resmon': ('Resource Monitor',), 'calc': ('Microsoft.WindowsCalculator_8wekyb3d8bbwe!App', 'Calculator'),
    'notepad': ('Microsoft.WindowsNotepad_8wekyb3d8bbwe!App',),
}
APP_EXTENSIONS = ('.exe', '.msc', '.com', '.cmd', '.bat')
APP_CATEGORIES = ('办公', '沟通', 'AI 工具', '开发', '浏览器', '影音娱乐', '系统', '工具', '其他')
# Start menu entries that are not applications: web links, uninstallers, help documents and folders.
LINK_ID = re.compile(r'^[a-z][a-z0-9+.-]*:(?!\\)', re.I)
NOT_APP_NAME = re.compile(r'^(卸载|uninstall|remove\b|移除)|^add a new|^help$|website|官网|\bdocs?\b|\bfaqs?\b|release notes|\bmanuals?\b|'
                          r'\bhowto\b|\bwiki\b|sample configuration|web site|windows notes|常见问题|\breadme\b|帮助|使用说明|用户手册|使用指南|documentation', re.I)
# Applications whose own name happens to contain a help word.
HELP_APPS = {'获取帮助', 'get help'}
NOT_APP_TARGET = re.compile(r'(^|[\\/])(unins\d*|uninstall|卸载[^\\/]*|setup)\.exe$|msiexec', re.I)
# Guessed from the display name; the first matching rule wins.
CATEGORY_RULES = (
    ('浏览器', r'edge|chrome|firefox|browser|浏览器'),
    ('AI 工具', r'chatgpt|codex|豆包|doubao|copilot|opencode|openidea|zcode|workbuddy|\bego\b|kimi|deepseek|通义|文心|智谱|cursor|trae|造世界'),
    ('沟通', r'微信|weixin|wechat|(?<![a-z])qq(?![a-z])(?!音乐)|钉钉|dingtalk|飞书|feishu|discord|teams|邮件|\bmail\b|手机连接|yourphone'),
    ('办公', r'\bword\b|excel|powerpoint|outlook|onenote|office|\bto do\b|\btodos\b|便笺|sticky notes|^access\b|microsoft access|visio|wps|日历|calendar|'
             r'power automate|typora|notion|obsidian|语雀|wolai|xmind|mindmaster|mindmanager|draw\.io|diagrams\.net|\bpdf\b|acrobat|foxit|sumatrapdf|kindle|calibre'),
    ('开发', r'idea|webstorm|jetbrains|hbuilder|开发者工具|navicat|apifox|\bgit\b|mysql|python|\bidle\b|tortoise|putty|pageant|terminal|终端|'
             r'powershell|命令提示符|\bcmd\b|node|\bnvm\b|msys|vs code|visual studio|\bcode\b|\bunity\b|docker|postman|redis|mongo|\bjava\b|jdk|maven|gradle|vue|'
             r'sublime|notepad\+\+|^hex$|heidisql|pycharm|rider|datagrip|clion|goland|phpstorm|fleet|vscode|vscodium|android studio|dbeaver|\bssms\b|'
             r'moba|termius|vmware|virtualbox|\bwsl\b|conda|jupyter|insomnia|hoppscotch|charles|fiddler|wireshark|burp'),
    ('影音娱乐', r'音乐|music|抖音|douyin|剪映|jianying|直播|webcast|itunes|电影|电视|zunevideo|zunemusic|\bmedia\b|xbox|wegame|game bar|游戏|solitaire|相机|camera|'
                 r'照片|photos(?!hop)|录音|sound recorder|地图|maps|天气|weather|新闻|news|资讯|播客|podcast|视频|video|媒体|clipchamp|时钟|alarms|'
                 r'potplayer|\bvlc\b|\bobsv?\b|kugou|酷狗|spotify|premiere|after effects|audition'),
    ('系统', r'设置|settings|控制面板|control panel|任务管理器|task manager|注册表|regedit|windows 工具|administrative|管理|服务|事件查看器|系统配置|msconfig|'
             r'性能监视器|资源监视器|磁盘清理|碎片整理|系统信息|内存诊断|defender|安全中心|security|备份|恢复|本地安全|防火墙|firewall|^运行$|远程桌面|'
             r'remote desktop|快速助手|quick assist|讲述人|放大镜|屏幕键盘|语音访问|实时字幕|截图|snipping|screen sketch|字符映射表|iscsi|odbc|'
             r'步骤记录器|获取帮助|get help|反馈中心|feedback|^入门$|任务计划'),
    ('工具', r'snipaste|压缩|好压|haozip|\bzip\b|\brar\b|7-zip|向日葵|awesun|clash|vpn|代理|proxy|电脑管家|pc manager|lenovo|联想|dolby|英特尔|'
             r'\bintel\b|\bhp\b|打印|print|驱动|driver|清理|clean|cinetry|everything|listary|utools|quicker|powertoys|改名|rename|字符替换|md5|校验|ftp|'
             r'xshell|winscp|应用商店|智能引擎|onedrive|skydrive|同步|sync|光驱|画图|\bpaint\b|photoshop|illustrator|todesk|anydesk|teamviewer|rustdesk|'
             r'迅雷|thunder|\bidm\b|网盘|baidu|dropbox|google drive|pixpin|sharex|bandizip|winrar|peazip|translucent|fancyzones|wallpaper|rainmeter|trafficmonitor'),
)


def disks():
    result = []
    for disk in psutil.disk_partitions():
        if not {'fixed', 'removable'}.intersection(disk.opts.split(',')):
            continue
        try:
            u = psutil.disk_usage(disk.mountpoint)
            result.append(dict(path=disk.mountpoint, total=u.total, free=u.free, percent=u.percent))
        except OSError:
            pass
    return sorted(result, key=lambda x: x['path'])


def directories():
    result = {}
    for key, title in [('Desktop','桌面'), ('Downloads','下载'), ('Documents','文档'), ('Pictures','图片'), ('Videos','视频'), ('Music','音乐')]:
        try:
            path = Path(shell.SHGetKnownFolderPath(getattr(shell, 'FOLDERID_'+key), 0, None))
            if re.match(r'^[A-Za-z]:\\', str(path)) and path.is_dir():
                result[title] = path
        except (OSError, pywintypes.com_error):
            continue
    return result


def dev_roots():
    roots = [Path('C:/projects'), Path('C:/Dev')]
    roots.extend(Path.home() / name for name in ('IdeaProjects','WebstormProjects','HBuilderProjects','source/repos','Projects','Code'))
    return [p for p in roots if p.is_dir() and not p.is_junction() and not p.is_symlink()]


def device():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as k:
        model = winreg.QueryValueEx(k, 'ProcessorNameString')[0].strip()
    build = sys.getwindowsversion().build
    return dict(os=f'Windows {11 if build >= 22000 else 10}', build=build,
                cpu=model, cores=psutil.cpu_count(logical=False), logical=psutil.cpu_count(), boot=psutil.boot_time())


class Monitor:
    def __init__(self):
        self.last = (time.monotonic(), psutil.net_io_counters())
        self.lines = {k: deque(maxlen=30) for k in ('cpu','memory','disk','down','up')}
        self.lock = Lock()
        self.current = None
        self.process_time = 0
        self.processes = []

    def sample(self):
        with self.lock:
            cpu = psutil.cpu_percent(interval=.12 if not self.current else None)
            now, net = time.monotonic(), psutil.net_io_counters()
            before, prev = self.last
            dt = max(now-before, .001)
            self.last = now, net
            down = max(0, (net.bytes_recv - prev.bytes_recv) / dt) if net and prev else 0
            up = max(0, (net.bytes_sent - prev.bytes_sent) / dt) if net and prev else 0
            mem = psutil.virtual_memory()
            drives = disks()
            if now - self.process_time >= 12 or not self.current:
                processes = []
                for proc in psutil.process_iter(['pid','name','memory_info']):
                    info = proc.info
                    if info['pid'] and info['memory_info'] and info['name']:
                        processes.append(dict(pid=info['pid'], name=info['name'], size=info['memory_info'].rss))
                self.processes = sorted(processes, key=lambda x:x['size'], reverse=True)
                self.process_time = now
            stats = dict(cpu=cpu, memory=mem.percent, disk=drives[0]['percent'] if drives else 0, down=down, up=up)
            for key, value in stats.items():
                self.lines[key].append(value)
            battery = psutil.sensors_battery()
            self.current = dict(time=time.time(), cpu=cpu, disks=drives, net=dict(down=down, up=up),
                                memory=dict(total=mem.total, used=mem.total-mem.available, percent=mem.percent),
                                count=len(self.processes), processes=self.processes[:30],
                                battery=dict(percent=battery.percent, plugged=battery.power_plugged) if battery else None,
                                history={k:list(v) for k,v in self.lines.items()})
            return self.current


def _match(pattern):
    return next(iter(sorted(PROGRAMS.glob(pattern), reverse=True)), None)


def fixed_apps():
    apps = [
        ('word','Word','办公', OFFICE/'WINWORD.EXE'), ('excel','Excel','办公', OFFICE/'EXCEL.EXE'),
        ('powerpoint','PowerPoint','办公', OFFICE/'POWERPNT.EXE'), ('weixin','微信','沟通',PROGRAMS/'Tencent/Weixin/Weixin.exe'),
        ('feishu','飞书','沟通', LOCAL/'Feishu/Feishu.exe'), ('dingtalk','钉钉','沟通',X86/'DingDing/DingtalkLauncher.exe'),
        ('hbuilder','HBuilder X','开发',PROGRAMS/'HBuilderX/HBuilderX.exe'),
        ('idea','IntelliJ IDEA','开发', _match('JetBrains/IntelliJ IDEA */bin/idea64.exe')),
        ('webstorm','WebStorm','开发', _match('JetBrains/WebStorm */bin/webstorm64.exe')),
        ('wxdev','微信开发者工具','开发',X86/'Tencent/微信web开发者工具/微信开发者工具.exe'),
        ('navicat','Navicat','开发', _match('PremiumSoft/Navicat Premium */navicat.exe')),
        ('terminal','终端','开发', LOCAL/'Microsoft/WindowsApps/wt.exe'),
        ('opencode','OpenCode','开发',LOCAL/'Programs/ai.opencode.desktop/opencode-desktop.exe'),
        ('gitbash','Git Bash','开发',PROGRAMS/'Git/git-bash.exe'), ('onenote','OneNote','办公',OFFICE/'ONENOTE.EXE'),
        ('edge','Edge','浏览器', X86/'Microsoft/Edge/Application/msedge.exe'),
        ('chrome','Chrome','浏览器',PROGRAMS/'Google/Chrome/Application/chrome.exe'),
        ('explorer','资源管理器','系统',WIN/'explorer.exe'), ('taskmgr','任务管理器','系统',SYS/'Taskmgr.exe'),
        ('resmon','资源监视器','系统',SYS/'resmon.exe'), ('calc','计算器','系统',SYS/'calc.exe'),
        ('notepad','记事本','系统',SYS/'notepad.exe'),
    ]
    return {key:dict(id=key, name=name, category=category, path=str(path), appid=None) for key,name,category,path in apps if path and path.is_file()}


def start_entries():
    """(name, id) of everything the Start menu lists, plus the number of entries that could not be read."""
    pythoncom.CoInitialize()
    try:
        return _read_start_menu()
    except pywintypes.com_error as error:
        raise OSError('无法读取开始菜单里的应用') from error
    finally:
        pythoncom.CoUninitialize()


def _read_start_menu():
    root, _ = shell.SHParseDisplayName('shell:AppsFolder', 0, pythoncom.CreateBindCtx(0))
    folder = shell.SHGetDesktopFolder().BindToObject(root, None, shell.IID_IShellFolder)
    items = folder.EnumObjects(0, shellcon.SHCONTF_FOLDERS | shellcon.SHCONTF_NONFOLDERS)
    rows, unreadable = [], 0
    while True:
        batch = items.Next(64)
        if not batch:
            return rows, unreadable
        # One broken shortcut must not hide the rest of the Start menu.
        for child in batch:
            try:
                rows.append((folder.GetDisplayNameOf(child, shellcon.SHGDN_NORMAL),
                             folder.GetDisplayNameOf(child, SIGDN_PARSING)))
            except pywintypes.com_error:
                unreadable += 1


def real_path(appid):
    """Filesystem path behind a Start menu id, when it has one."""
    guid = re.match(r'^(\{[0-9A-Fa-f-]{36}\})(\\.*)$', appid)
    if guid:
        try:
            base = shell.SHGetKnownFolderPath(pywintypes.IID(guid[1]), 0, None)
        except (pywintypes.com_error, pywintypes.error, OSError, ValueError):
            return ''
        return base + guid[2] if base else ''
    return appid if re.match(r'^[A-Za-z]:\\', appid) else ''


def app_key(name):
    """Fold case, editions and trailing version numbers so "Navicat Premium 17.1" meets "Navicat"."""
    key = re.sub(r'\b(premium|ultimate|community|professional|enterprise|edition|express)\b', '', name.casefold())
    return re.sub(r'\s*v?\d+(\.\d+)*\s*$', '', key).strip()


def is_application(name, appid, path):
    # Links such as https://, ms-settings: or mailto: are not apps; drive paths keep their colon.
    if LINK_ID.match(appid) or (name.casefold() not in HELP_APPS and NOT_APP_NAME.search(name)):
        return False
    return not path or (os.path.splitext(path)[1].lower() in APP_EXTENSIONS and not NOT_APP_TARGET.search(path))


def app_category(name, path=''):
    for label, pattern in CATEGORY_RULES:
        if re.search(pattern, name, re.I):
            return label
    return '系统' if path.casefold().startswith(str(WIN).casefold() + '\\') else '其他'


def build_apps(rows, curated, resolve=real_path):
    """Fixed-list entries keep their ids, then every other Start menu application once."""
    apps = {key: dict(item, curated=True) for key, item in curated.items()}
    names = {app_key(item['name']) for item in apps.values()}
    aliases = [alias for item in apps.values() for alias in CURATED_ALIASES.get(item['id'], ())]
    paths = {item['path'].casefold() for item in apps.values() if item.get('path')}
    found = []
    for name, appid in rows:
        path = resolve(appid) or ''
        if not name or not appid or not is_application(name, appid, path) or app_key(name) in names:
            continue
        if path and path.casefold() in paths:
            continue
        if any(alias.casefold() in (name.casefold(), appid.casefold()) or app_key(alias) == app_key(name) for alias in aliases):
            continue
        names.add(app_key(name))
        found.append(dict(id=hashlib.blake2s(appid.encode('utf-8'), digest_size=6).hexdigest(), name=name,
                          category=app_category(name, path), path=path, appid=appid, curated=False))
    found.sort(key=lambda a: (APP_CATEGORIES.index(a['category']), a['name'].casefold()))
    return {a['id']: a for a in [*apps.values(), *found]}


def catalog():
    """Fixed-list entries, every other Start menu application, and a warning when some could not be read."""
    try:
        rows, unreadable = start_entries()
    except OSError as error:
        return build_apps([], fixed_apps()), f'{error}，目前只列出常用清单。'
    warning = f'开始菜单里有 {unreadable} 个条目无法读取，未列入。' if unreadable else ''
    return build_apps(rows, fixed_apps()), warning


def launch(apps, key):
    app = apps.get(key) if isinstance(key, str) else None
    if not app:
        raise ValueError('找不到该应用，请刷新应用列表')
    if app.get('appid'):
        # Opens exactly what the Start menu would open; the id comes from the server's own listing.
        subprocess.Popen([str(WIN / 'explorer.exe'), 'shell:AppsFolder\\' + app['appid']])
    else:
        os.startfile(app['path'])


def reveal(path):
    if path.is_dir():
        os.startfile(str(path))
    else:
        subprocess.Popen([str(WIN/'explorer.exe'), '/select,', str(path)])


def all_apps():
    subprocess.Popen([str(WIN/'explorer.exe'), 'shell:AppsFolder'])


def reveal_tool(name):
    tool = next((e for e in environment() if e['name'] == name), None)
    if not tool:
        raise ValueError('没有检测到该开发工具')
    p = Path(tool['path'])
    if not re.match(r'^[A-Za-z]:\\', str(p)) or not p.is_file():
        raise ValueError('找不到开发工具的本地位置')
    reveal(p)


def window(url):
    for exe in (X86/'Microsoft/Edge/Application/msedge.exe', PROGRAMS/'Google/Chrome/Application/chrome.exe'):
        if exe.is_file():
            subprocess.Popen([str(exe), '--app='+url, '--window-size=1390,935', '--no-first-run'])
            return
    os.startfile(url)


@lru_cache(maxsize=50)
def icon(path):
    ok, details = shell.SHGetFileInfo(str(Path(path)), 0, shellcon.SHGFI_ICON | shellcon.SHGFI_LARGEICON)
    handle = details[0] if ok else None
    if not handle:
        large, small = win32gui.ExtractIconEx(str(path), 0, 1)
        for h in small + large[1:]:
            win32gui.DestroyIcon(h)
        if not large:
            raise ValueError('无图标')
        handle = large[0]
    return _png(handle)


@lru_cache(maxsize=600)
def app_icon(appid):
    """Icon of a Start menu entry, including Store apps that have no file path."""
    pythoncom.CoInitialize()
    try:
        return _start_icon(appid)
    except pywintypes.com_error as error:
        # The app may have been removed since the catalog was read; the caller shows the default mark.
        raise ValueError('无图标') from error
    finally:
        pythoncom.CoUninitialize()


def _start_icon(appid):
    root, _ = shell.SHParseDisplayName('shell:AppsFolder', 0, pythoncom.CreateBindCtx(0))
    folder = shell.SHGetDesktopFolder().BindToObject(root, None, shell.IID_IShellFolder)
    child = folder.ParseDisplayName(0, None, appid)[1]
    ok, details = shell.SHGetFileInfo(root + child, 0, shellcon.SHGFI_PIDL | shellcon.SHGFI_ICON | shellcon.SHGFI_LARGEICON)
    handle = details[0] if ok else None
    if not handle:
        raise ValueError('无图标')
    return _png(handle)


def _png(handle):
    mask = color = None
    try:
        _, _, _, mask, color = win32gui.GetIconInfo(handle)
        if not color:
            raise ValueError('未取得图标')
        bm = win32gui.GetObject(color)
        if bm.bmBitsPixel != 32:
            raise ValueError('不支持的图标格式')
        buf = ctypes.create_string_buffer(bm.bmWidthBytes * bm.bmHeight)
        if not ctypes.windll.gdi32.GetBitmapBits(ctypes.c_void_p(int(color)), len(buf), buf):
            raise ValueError('图标读取失败')
        im = Image.frombytes('RGBA', (bm.bmWidth, bm.bmHeight), buf.raw, 'raw', 'BGRA', 0, 1)
        if not im.getbbox():
            raise ValueError('图标为空')
        output = BytesIO()
        im.save(output, format='PNG')
        return output.getvalue()
    finally:
        if mask:
            win32gui.DeleteObject(mask)
        if color:
            win32gui.DeleteObject(color)
        win32gui.DestroyIcon(handle)


def _version(name, path):
    if name == 'Python':
        return '.'.join(map(str, sys.version_info[:3]))
    if name == 'npm':
        data = path.parent / 'node_modules/npm/package.json'
        return json.loads(data.read_text(encoding='utf-8'))['version']
    if name == 'Maven':
        return next((path.parent.parent/'lib').glob('maven-core-*.jar')).stem.removeprefix('maven-core-')
    values = win32api.GetFileVersionInfo(str(path), '\\')
    hi, lo = values['ProductVersionMS'], values['ProductVersionLS']
    return f'{hi>>16}.{hi&65535}.{lo>>16}' if hi else None


def environment():
    tools = [('Python','python.exe'),('Node.js','node.exe'),('Git','git.exe'),('Java','java.exe'),('Maven','mvn.cmd'),
             ('npm','npm.cmd'),('pnpm','pnpm.cmd'),('MySQL','mysql.exe'),('GCC','gcc.exe'),('uv','uv.exe')]
    result = []
    for name, command in tools:
        path = shutil.which(command)
        if path:
            try:
                version = _version(name, Path(path))
            except (OSError, KeyError, ValueError, StopIteration, pywintypes.error):
                version = None
            result.append(dict(name=name, version=version, path=path))
    return result


CREATE_NO_WINDOW = 0x08000000
# Developer tools that can open a folder from the command line. Each pattern is looked up under Program Files,
# the per-user Programs folder and the user profile; the newest matching version wins.
IDE_LAUNCHERS = (
    ('idea', 'IntelliJ IDEA', 'jetbrains', ('JetBrains/IntelliJ IDEA*/bin/idea64.exe', 'JetBrains/Toolbox/apps/intellij-idea-*/**/bin/idea64.exe')),
    ('webstorm', 'WebStorm', 'jetbrains', ('JetBrains/WebStorm*/bin/webstorm64.exe', 'JetBrains/Toolbox/apps/webstorm-*/**/bin/webstorm64.exe')),
    ('pycharm', 'PyCharm', 'jetbrains', ('JetBrains/PyCharm*/bin/pycharm64.exe', 'JetBrains/Toolbox/apps/pycharm-*/**/bin/pycharm64.exe')),
    ('phpstorm', 'PhpStorm', 'jetbrains', ('JetBrains/PhpStorm*/bin/phpstorm64.exe', 'JetBrains/Toolbox/apps/phpstorm-*/**/bin/phpstorm64.exe')),
    ('hbuilder', 'HBuilderX', 'hbuilder', ('HBuilderX/HBuilderX.exe',)),
    ('vscode', 'Visual Studio Code', 'vscode', ('Microsoft VS Code/Code.exe',)),
    ('cursor', 'Cursor', 'vscode', ('cursor/Cursor.exe', 'Cursor/Cursor.exe')),
)
IDE_RULES = (
    ({'manifest.json', 'pages.json', '.hbuilderx', 'uni_modules'}, ('hbuilder', 'idea', 'webstorm', 'vscode', 'cursor')),
    ({'.idea'}, ('idea', 'webstorm', 'pycharm', 'phpstorm', 'vscode', 'cursor')),
    ({'pom.xml', 'build.gradle', 'build.gradle.kts', 'settings.gradle', 'settings.gradle.kts', 'go.mod', 'cargo.toml'}, ('idea', 'webstorm', 'vscode', 'cursor')),
    ({'pnpm-workspace.yaml', 'vue.config.js', 'nuxt.config.ts', 'vite.config.ts', 'vite.config.js', 'angular.json', 'svelte.config.js'}, ('webstorm', 'vscode', 'cursor', 'idea')),
    ({'pyproject.toml', 'requirements.txt', 'main.py', 'setup.py', 'pipfile', 'manage.py'}, ('pycharm', 'vscode', 'cursor', 'idea')),
    ({'.vscode'}, ('vscode', 'cursor', 'webstorm', 'idea')),
    ({'package.json'}, ('webstorm', 'vscode', 'cursor', 'idea')),
)


def ides():
    found = []
    for key, name, kind, patterns in IDE_LAUNCHERS:
        matches = []
        for pattern in patterns:
            for root in (PROGRAMS, LOCAL / 'Programs', LOCAL):
                matches += sorted(root.glob(pattern), reverse=True)
        exe = next((item for item in matches if item.is_file()), None)
        if exe:
            found.append(dict(id=key, name=name, kind=kind, path=str(exe)))
    return found


def default_ide(project, ides):
    """Guess the tool a project wants from the files in its root, limited to what is installed."""
    available = [item['id'] for item in ides]
    try:
        names = {entry.name.casefold() for entry in os.scandir(project)}
    except OSError:
        names = set()
    has_iml = any(name.endswith('.iml') for name in names)
    for markers, order in IDE_RULES:
        # An .iml file without an .idea folder still means a JetBrains project.
        if names & markers or (has_iml and '.idea' not in markers and order[0] == 'idea'):
            return next((key for key in order if key in available), available[0] if available else None)
    return available[0] if available else None


def open_project(ide, path):
    exe = Path(ide['path'])
    if not exe.is_file():
        raise OSError('开发工具程序不存在，请重新检测')
    if ide['kind'] == 'hbuilder':
        cli = exe.with_name('cli.exe')
        if not cli.is_file():
            raise OSError('没有找到 HBuilderX 的命令行工具')
        # HBuilderX only accepts projects through its cli, and only once the editor itself is running.
        subprocess.Popen([str(cli), 'open'], cwd=str(exe.parent), creationflags=CREATE_NO_WINDOW)
        Thread(target=_hbuilder_open, args=(cli, str(path)), daemon=True, name='hbuilder-open').start()
    else:
        subprocess.Popen([str(exe), str(path)])


# Outcome of the last HBuilderX open per project, so a silent background failure can still be reported later.
OPEN_STATUS = {}
HBUILDER_TRIES = 30


def open_status(path):
    return OPEN_STATUS.get(str(path).casefold())


def _hbuilder_open(cli, path):
    for _ in range(HBUILDER_TRIES):
        try:
            done = subprocess.run([str(cli), 'project', 'open', '--path', path], capture_output=True, timeout=20, creationflags=CREATE_NO_WINDOW)
            if done.returncode == 0:
                OPEN_STATUS[path.casefold()] = dict(ok=True, error='')
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    OPEN_STATUS[path.casefold()] = dict(ok=False, error=f'HBuilderX 没有在 {HBUILDER_TRIES} 秒内响应，请先打开 HBuilderX 再试')
    return False


def clipboard_paths():
    """Paths of files or folders copied in Explorer. Nothing else from the clipboard is read."""
    pythoncom.CoInitialize()
    try:
        # Explorer holds the clipboard for a moment right after a copy; wait for it instead of failing.
        for attempt in range(6):
            try:
                win32clipboard.OpenClipboard()
                break
            except pywintypes.error:
                if attempt == 5:
                    raise OSError('剪贴板正被其他程序占用，请稍后再试')
                time.sleep(0.05)
        try:
            if not win32clipboard.IsClipboardFormatAvailable(win32con.CF_HDROP):
                return []
            return [item for item in win32clipboard.GetClipboardData(win32con.CF_HDROP) if item]
        finally:
            win32clipboard.CloseClipboard()
    except pywintypes.error as error:
        raise OSError('剪贴板正被其他程序占用，请稍后再试') from error
    finally:
        pythoncom.CoUninitialize()
