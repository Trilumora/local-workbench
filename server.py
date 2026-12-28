"""Loopback-only dashboard. No generic filesystem or shell execution endpoint."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
from pathlib import Path
from threading import Event, Thread
import json
import os
import time

import pythoncom
import pywintypes
import machine
from workspace import Workspace, OPENABLE, PinsUnavailable, describe

PORT = 48731
HOST = '127.0.0.1'
WEB = Path(__file__).parent / 'web'
ASSETS = {'/': ('index.html','text/html'), '/style.css': ('style.css','text/css'),
          '/app.js': ('app.js','text/javascript'), '/commands.js': ('commands.js','text/javascript'),
          '/mark.svg': ('mark.svg','image/svg+xml')}
HEALTH = b'LocalWorkbench/1'


class Panel(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True

    def configure(self, base, drives):
        self.url = f'http://{HOST}:{self.server_port}'
        self.touched = time.monotonic()
        self.stopping = Event()
        self.monitor = machine.Monitor()
        self.apps = machine.catalog()
        self.device = machine.device()
        self.live_drives = drives is None
        self.places = machine.directories() if drives is None else {}
        self.ws = Workspace(base, [Path(d['path']) for d in machine.disks()] if self.live_drives else drives,
                            [p for key,p in self.places.items() if key in ('桌面','下载','文档')],
                            machine.dev_roots() if drives is None else [])
        self.places['办公成果'] = self.ws.output
        self.places['新建项目'] = self.ws.dev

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

    def apply(self, action, obj):
        ws = self.ws
        if action == 'start':
            warning = ''
            try:
                pins = ws.pins()
            except PinsUnavailable as error:
                pins, warning = dict(dir=[], app=[]), str(error)
            return dict(device=self.device, apps=list(self.apps.values()), pins=pins, pinWarning=warning, output=str(ws.output), dev=str(ws.dev),
                        places=[dict(name=k, path=str(v)) for k,v in self.places.items()], roots=[str(p) for p in ws.dev_roots])
        if action == 'status':
            current = self.monitor.current or self.monitor.sample()
            if self.live_drives:
                ws.drives = [Path(d['path']) for d in current['disks']]
            return current
        if action == 'refresh':
            self.apps = machine.catalog()
            if self.live_drives:
                ws.drives = [Path(d['path']) for d in machine.disks()]
            return self.apply('start', {})
        if action == 'projects':
            return dict(projects=ws.projects(), environment=machine.environment())
        if action == 'recent':
            return ws.recent()
        if action == 'list':
            return ws.listing(obj['path'], obj.get('offset',0), obj.get('sort','name'))
        if action == 'search':
            return ws.search(obj['term'], obj.get('path'))
        if action == 'pin':
            if obj['kind']=='app' and obj['value'] not in self.apps and obj['on']:
                raise ValueError('找不到应用')
            return ws.pin(obj['kind'], obj['value'], obj['on'])
        if action == 'new':
            return describe(ws.create(obj['kind'], obj['name']))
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

    def send(self, status, body, mime='application/json; charset=utf-8'):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cache-Control','private, max-age=3600' if mime=='image/png' else 'no-store')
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
        if self.path.startswith('/icon/') and self.path[6:] in self.server.apps:
            pythoncom.CoInitialize()
            try:
                return self.send(200, machine.icon(self.server.apps[self.path[6:]]['path']), 'image/png')
            except (pywintypes.error, ValueError, TypeError, OSError):
                return self.send(200, (WEB/'mark.svg').read_bytes(), 'image/svg+xml')
            finally:
                pythoncom.CoUninitialize()
        return self.send(404, {})

    def do_POST(self):
        if (not self.host_ok() or self.headers.get('Origin') != self.server.url
                or self.headers.get('X-Workbench') != '1' or self.headers.get_content_type() != 'application/json'):
            return self.send(403, {'error':'请从工作台窗口操作'})
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 16384 or not self.path.startswith('/api/'):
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
        for item in panel.apps.values():
            try:
                machine.icon(item['path'])
            except (pywintypes.error, ValueError, TypeError, OSError):
                continue
        Thread(target=panel.monitor_loop, daemon=True).start()
        try:
            if open_window:
                machine.window(panel.url+'/')
            panel.serve_forever()
        finally:
            panel.stopping.set()
