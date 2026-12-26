"""Windows adapters. Only catalog entries can be started by name."""
from collections import deque
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
import winreg

import psutil
import pywintypes
import win32api
import win32gui
from PIL import Image
from win32com.shell import shell, shellcon


PROGRAMS = Path(os.environ['ProgramFiles'])
X86 = Path(os.environ['ProgramFiles(x86)'])
LOCAL = Path(os.environ['LOCALAPPDATA'])
SYS = Path(win32api.GetSystemDirectory())
WIN = SYS.parent
OFFICE = PROGRAMS / 'Microsoft Office/Root/Office16'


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


def catalog():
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
    return {key:dict(id=key, name=name, category=category, path=str(path)) for key,name,category,path in apps if path and path.is_file()}


def launch(apps, key):
    if key not in apps:
        raise ValueError('找不到该应用，请刷新应用列表')
    os.startfile(apps[key]['path'])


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
