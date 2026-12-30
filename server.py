"""Loopback-only dashboard. No generic filesystem or shell execution endpoint."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
from pathlib import Path
from threading import Event, Lock, Thread
import json
import os
import time

import pythoncom
import pywintypes
import machine
from workspace import Workspace, OPENABLE, PIN_KINDS, PinsUnavailable, describe

PORT = 48731
HOST = '127.0.0.1'
WEB = Path(__file__).parent / 'web'
ASSETS = {'/': ('index.html','text/html'), '/style.css': ('style.css','text/css'),
          '/app.js': ('app.js','text/javascript'), '/commands.js': ('commands.js','text/javascript'),
          '/mark.svg': ('mark.svg','image/svg+xml')}
HEALTH = b'LocalWorkbench/1'
SCENE_STEP_DELAY = 0.25


class ProjectIndex:
    """One on-demand scan per service; readers keep the last complete list during refresh."""
    def __init__(self, ws):
        self.ws = ws
        self.lock = Lock()
        self.worker = None
        self.drives = None
        self.rows = []
        self.added = []
        self.completed = 0
        self.error = ''
        self.checked = self.skipped = self.found = 0

    def progress(self, checked, skipped, found):
        with self.lock:
            self.checked, self.skipped, self.found = checked, skipped, found

    def scan(self):
        try:
            rows = self.ws.projects(drives=self.drives, progress=self.progress)
            with self.lock:
                # A folder may have been created after the scanner already passed it.
                # Folders created while scanning keep the entry recorded at creation time.
                keep = {r['path'].casefold() for r in self.added}
                self.rows = list(self.added) + [r for r in rows if r['path'].casefold() not in keep]
                self.found = len(self.rows)
                self.completed = time.monotonic()
        except Exception:
            with self.lock:
                self.error = '扫描中断，已保留原列表。请重新扫描。'
                self.completed = time.monotonic()

    def created(self, folder):
        row = dict(folder, role='主项目', tags=['新建目录'])
        with self.lock:
            self.rows = [row] + [r for r in self.rows if r['path'].casefold() != row['path'].casefold()]
            self.found = len(self.rows)
            if self.worker and self.worker.is_alive():
                self.added.insert(0, row)

    def canonical(self, path):
        """The listed spelling of a project path, so pins and tools always use one form."""
        key = str(path).casefold()
        match = next((r['path'] for r in self.rows if r['path'].casefold() == key), None)
        if not match:
            raise ValueError('这个目录不在项目列表里，请先在开发空间刷新列表')
        return match

    def snapshot(self, refresh=False):
        with self.lock:
            drives = tuple(self.ws.drives)
            busy = self.worker is not None and self.worker.is_alive()
            if not busy and (refresh or self.drives != drives or time.monotonic() - self.completed > 300):
                if self.drives != drives:
                    self.rows = []
                self.drives = drives
                self.checked = self.skipped = self.found = 0
                self.error = ''
                self.added = []
                self.worker = Thread(target=self.scan, daemon=True, name='project-scan')
                self.worker.start()
                busy = True
            return dict(projects=self.rows, scanning=busy, checked=self.checked, skipped=self.skipped,
                        found=self.found, scanError=self.error, drives=[str(p) for p in self.drives])


class Panel(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True

    def configure(self, base, drives):
        self.url = f'http://{HOST}:{self.server_port}'
        self.touched = time.monotonic()
        self.stopping = Event()
        self.monitor = machine.Monitor()
        self.apps, self.appWarning = machine.catalog()
        self.ides = machine.ides()
        self.device = machine.device()
        self.live_drives = drives is None
        self.places = machine.directories() if drives is None else {}
        self.ws = Workspace(base, [Path(d['path']) for d in machine.disks()] if self.live_drives else drives,
                            [p for key,p in self.places.items() if key in ('桌面','下载','文档')],
                            machine.dev_roots() if drives is None else [])
        self.places['办公成果'] = self.ws.output
        self.places['新建项目'] = self.ws.dev
        self.project_index = ProjectIndex(self.ws)

    def monitor_loop(self):
        while not self.stopping.is_set():
            idle = time.monotonic() - self.touched
            if idle > 240:
                self.shutdown()
                break
            if idle < 15:
                try:
                    self.monitor.sample()
                except (OSError, machine.psutil.Error):
                    pass
            self.stopping.wait(2.5)

    def project_path(self, value):
        """A listed project, or one starred earlier: the list is only scanned once the dev page has been opened."""
        try:
            return self.project_index.canonical(value)
        except ValueError:
            key = str(value).casefold()
            pinned = next((p for p in self.ws.pins()['project'] if p.casefold() == key), None)
            if not pinned:
                raise
            self.ws.folder(pinned)
            return pinned

    def apply(self, action, obj):
        ws = self.ws
        if action == 'start':
            warning = ''
            try:
                pins = ws.pins()
            except PinsUnavailable as error:
                pins, warning = {key: [] for key in PIN_KINDS}, str(error)
            try:
                scenes, scene_warning = ws.scenes(), ''
            except ValueError as error:
                scenes, scene_warning = [], str(error)
            return dict(device=self.device, apps=[{k: a[k] for k in ('id', 'name', 'category', 'curated')} for a in self.apps.values()], pins=pins, pinWarning=warning, appWarning=self.appWarning,
                        scenes=scenes, sceneWarning=scene_warning, ides=[{k: ide[k] for k in ('id', 'name')} for ide in self.ides],
                        output=str(ws.output), dev=str(ws.dev), places=[dict(name=k, path=str(v)) for k,v in self.places.items()], roots=[str(p) for p in ws.dev_roots])
        if action == 'status':
            current = self.monitor.current or self.monitor.sample()
            if self.live_drives:
                ws.drives = [Path(d['path']) for d in current['disks']]
            return current
        if action == 'refresh':
            self.apps, self.appWarning = machine.catalog()
            self.ides = machine.ides()
            if self.live_drives:
                ws.drives = [Path(d['path']) for d in machine.disks()]
            return self.apply('start', {})
        if action == 'projects':
            result = self.project_index.snapshot(refresh=obj.get('refresh') is True)
            if obj.get('poll') is True:
                if result['scanning']:
                    del result['projects']
            else:
                result['environment'] = machine.environment()
            return result
        if action == 'recent':
            return ws.recent()
        if action == 'list':
            return ws.listing(obj['path'], obj.get('offset',0), obj.get('sort','name'))
        if action == 'search':
            return ws.search(obj['term'], obj.get('path'))
        if action == 'pin':
            if obj['kind']=='app' and obj['value'] not in self.apps and obj['on']:
                raise ValueError('找不到应用')
            if obj['kind'] == 'project' and obj['on']:
                obj = dict(obj, value=self.project_path(obj['value']))
            return ws.pin(obj['kind'], obj['value'], obj['on'])
        if action == 'ideFor':
            path = self.project_path(obj['path'])
            available = {ide['id'] for ide in self.ides}
            remembered = ws.ide_memory().get(path.casefold())
            default = remembered if remembered in available else machine.default_ide(path, self.ides)
            return dict(default=default, remembered=remembered if remembered in available else None, status=machine.open_status(path),
                        ides=[{k: ide[k] for k in ('id', 'name')} for ide in self.ides])
        if action == 'ideOpen':
            path = self.project_path(obj['path'])
            ide = next((item for item in self.ides if item['id'] == obj['ide']), None)
            if not ide:
                raise ValueError('没有检测到这个开发工具，请点击“检测”刷新')
            machine.open_project(ide, path)
            try:
                ws.remember_ide(path, ide['id'])
            except (OSError, ValueError):
                # The tool is already starting; failing to note the choice is not worth an error.
                pass
            return {'ok': True}
        elif action == 'scenes':
            try:
                return dict(scenes=ws.scenes(), warning='')
            except ValueError as error:
                return dict(scenes=[], warning=str(error))
        elif action == 'sceneSave':
            steps = json.loads(obj['steps'])
            if not isinstance(steps, list):
                raise ValueError('场景步骤格式不正确')
            ws.save_scene(obj['name'], steps, obj.get('previous'))
            return dict(scenes=ws.scenes(), warning='')
        elif action == 'sceneDelete':
            ws.delete_scene(obj['name'])
            return dict(scenes=ws.scenes(), warning='')
        elif action == 'sceneRun':
            scene = next((item for item in ws.scenes() if item['name'] == obj['name']), None)
            if not scene:
                raise ValueError('没有这个场景')
            failed = []
            for step in scene['steps']:
                try:
                    if step['type'] == 'app':
                        machine.launch(self.apps, step['value'])
                    else:
                        os.startfile(str(ws.folder(step['value'])))
                except FileNotFoundError:
                    failed.append(dict(type=step['type'], value=step['value'], error='目录不存在或已被移动'))
                except (ValueError, OSError, KeyError, pywintypes.error) as error:
                    failed.append(dict(type=step['type'], value=step['value'], error=str(error) or '位置不可访问'))
                time.sleep(SCENE_STEP_DELAY)
            return dict(ok=not failed, failed=failed, name=scene['name'], count=len(scene['steps']))
        elif action == 'clipFiles':
            paths = machine.clipboard_paths()
            items, seen = [], set()
            for raw in paths:
                try:
                    p = ws.checked(raw)
                    if str(p).casefold() not in seen:
                        items.append(describe(p))
                        seen.add(str(p).casefold())
                except (ValueError, OSError):
                    # Hidden, internal or already vanished entries are simply not offered.
                    continue
            return dict(items=items, total=len(paths))
        if action == 'new':
            item = describe(ws.create(obj['kind'], obj['name']))
            if item['folder']:
                self.project_index.created(item)
            return item
        if action == 'copy':
            return describe(ws.copy(obj['path']))
        if action == 'edit':
            p = ws.checked(obj['path'])
            if p.parent != ws.output or p.suffix.lower() not in OPENABLE or not p.is_file() or p.stat().st_nlink != 1:
                raise ValueError('只可直接打开办公成果目录里的常用文档和图片')
            os.startfile(str(p))
        elif action == 'folder':
            machine.reveal(ws.checked(obj['path']))
        elif action == 'tool':
            machine.reveal_tool(obj['name'])
        elif action == 'allApps':
            machine.all_apps()
        elif action == 'app':
            machine.launch(self.apps, obj['id'])
        elif action == 'window':
            machine.window(self.url + '/')
        else:
            raise ValueError('不支持的操作')
        return {'ok':True}


class Request(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def send(self, status, body, mime='application/json; charset=utf-8', cache=False):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cache-Control','private, max-age=3600' if cache or mime=='image/png' else 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        return 'http://'+self.headers.get('Host','') == self.server.url

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, {})
        if self.path == '/health':
            return self.send(200, HEALTH, 'text/plain')
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.send(200, (WEB/name).read_bytes(), mime+'; charset=utf-8')
        if self.path.startswith('/icon/'):
            app = self.server.apps.get(self.path[6:])
            if app:
                pythoncom.CoInitialize()
                try:
                    return self.send(200, machine.app_icon(app['appid']) if app['appid'] else machine.icon(app['path']), 'image/png', cache=True)
                except (pywintypes.com_error, pywintypes.error, ValueError, TypeError, OSError):
                    # Cached briefly as well, so a missing icon is not looked up again on every redraw.
                    return self.send(200, (WEB/'mark.svg').read_bytes(), 'image/svg+xml', cache=True)
                finally:
                    pythoncom.CoUninitialize()
        return self.send(404, {})

    def drain(self):
        """Read a small request body before refusing it: on Windows, closing a socket with unread data
        resets the connection, and the caller then sees an error instead of the 403 or 400."""
        try:
            remaining = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            remaining = 0
        while 0 < remaining <= 65536:
            chunk = self.rfile.read(min(remaining, 65536))
            if not chunk:
                break
            remaining -= len(chunk)

    def do_POST(self):
        if (not self.host_ok() or self.headers.get('Origin') != self.server.url
                or self.headers.get('X-Workbench') != '1' or self.headers.get_content_type() != 'application/json'):
            self.drain()
            return self.send(403, {'error':'请从工作台窗口操作'})
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 16384 or not self.path.startswith('/api/'):
                self.drain()
                return self.send(400, {'error':'请求格式错误'})
            obj = json.loads(self.rfile.read(size))
            if not isinstance(obj, dict) or not all(isinstance(v, (str, int, type(None))) for v in obj.values()):
                return self.send(400, {'error':'请检查输入内容'})
            self.server.touched = time.monotonic()
            result = self.server.apply(self.path[5:], obj)
        except (KeyError, TypeError, AttributeError, UnicodeError, json.JSONDecodeError, OverflowError, RecursionError):
            return self.send(400, {'error':'请检查输入内容或收藏数据'})
        except ValueError as e:
            return self.send(400, {'error':str(e)})
        except FileNotFoundError:
            return self.send(404, {'error':'找不到文件或程序，请刷新后再试'})
        except (OSError, pywintypes.error):
            return self.send(409, {'error':'位置不可访问、文件被占用或应用未能启动，请在资源管理器中确认'})
        except Exception:
            return self.send(500, {'error':'此次操作未完成，请核对目标状态后再试'})
        self.send(200, result)


def make(base, port=PORT, drives=None):
    panel = Panel((HOST,port), Request)
    try:
        panel.configure(base, drives)
        return panel
    except Exception:
        panel.server_close()
        raise


def online(port=PORT):
    c = HTTPConnection(HOST, port, timeout=1.5)
    try:
        c.request('GET','/health')
        r = c.getresponse()
        return r.status == 200 and r.read(64) == HEALTH
    except (OSError, ValueError):
        return False
    finally:
        c.close()


def run(base, open_window=True):
    try:
        panel = make(base)
    except OSError:
        if not online():
            raise
        if open_window:
            machine.window(f'http://{HOST}:{PORT}/')
        return
    with panel:
        # First-time shell icon retrieval can fail when several worker threads race.
        # Start menu icons are read on demand when the application page asks for them.
        for item in panel.apps.values():
            if item['appid']:
                continue
            try:
                machine.icon(item['path'])
            except (pywintypes.com_error, pywintypes.error, ValueError, TypeError, OSError):
                continue
        Thread(target=panel.monitor_loop, daemon=True).start()
        try:
            if open_window:
                machine.window(panel.url+'/')
            panel.serve_forever()
        finally:
            panel.stopping.set()
