"""Local metadata, new documents and copies. Original files are never opened for writing."""
from collections import deque
from pathlib import Path
from threading import Lock
import json
import os
import re
import pywintypes
import win32file
import stat
import time
import tempfile

from templates import generate

DOCS = {'.docx', '.xlsx', '.pptx', '.pdf', '.txt', '.md', '.csv', '.doc', '.xls', '.ppt', '.wps', '.et', '.dps', '.rtf'}
COPYABLE = DOCS | {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'}
OPENABLE = {'.docx', '.xlsx', '.pptx', '.pdf', '.txt', '.png', '.jpg', '.jpeg', '.webp'}
SKIP = {'node_modules', 'venv', '__pycache__', 'appdata', 'windows', 'program files', 'program files (x86)', 'programdata', 'system volume information', 'target', 'dist', 'build'}
HIDDEN = stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_SYSTEM | stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_OFFLINE
HIDDEN_PREFIXES = ('.', '~$')
PROJECT_SKIP = SKIP | {'unpackage', 'site-packages', 'bower_components', 'miniprogram_npm', 'vendor',
                       '__macosx', 'obj', 'out', 'windowsapps', '$recycle.bin', 'coverage', 'wegameapps', 'steamapps'}
MSYS_PACKAGES = {'usr', 'mingw32', 'mingw64', 'ucrt64', 'clang64', 'clangarm64'}
MARKERS = {
    'pages.json': 'uni-app', 'project.config.json': '微信小程序',
    'vue.config.js': 'Vue', 'angular.json': 'Angular', 'pom.xml': 'Maven',
    'build.gradle': 'Gradle', 'build.gradle.kts': 'Gradle', 'settings.gradle': 'Gradle',
    'settings.gradle.kts': 'Gradle', 'pnpm-workspace.yaml': 'pnpm', 'package.json': 'Node.js',
    'deno.json': 'Deno', 'pyproject.toml': 'Python', 'requirements.txt': 'Python', 'pipfile': 'Python',
    'setup.py': 'Python', 'manage.py': 'Django', 'go.mod': 'Go', 'cargo.toml': 'Rust',
    'project.godot': 'Godot', 'pubspec.yaml': 'Dart', 'composer.json': 'PHP', 'gemfile': 'Ruby',
    'cmakelists.txt': 'CMake', 'platformio.ini': 'PlatformIO', 'meson.build': 'Meson',
    'package.swift': 'Swift', '.project': 'Eclipse', '.idea': 'IDEA', '.hbuilderx': 'HBuilder X',
    '.git': 'Git', '.hg': 'Mercurial', '.svn': 'SVN',
}
PROJECT_SUFFIXES = {'sln': 'Visual Studio', 'slnx': 'Visual Studio', 'csproj': 'C#', 'fsproj': 'F#',
                    'vbproj': 'VB', 'vcxproj': 'C++', 'xcodeproj': 'Xcode', 'uproject': 'Unreal'}
PROJECT_ROLES = ('主项目', '子项目', '组件')


class PinsUnavailable(ValueError):
    """Preserve an unreadable favorites file until it can be restored."""


def valid_name(text):
    s = text.strip()
    if s.startswith(HIDDEN_PREFIXES):
        raise ValueError('名称不能以“.”或“~$”开头，这类项目会被隐藏')
    if (not s or len(s) > 80 or s.endswith('.') or Path(s).is_reserved()
            or re.search(r'[\\/:*?"<>|\x00-\x1f]', s)):
        raise ValueError('名称不合法，请输入 1–80 个字符，不含路径或特殊符号')
    return s


def visible(name, info):
    return not name.startswith(HIDDEN_PREFIXES) and not info.st_file_attributes & HIDDEN


def describe(p, info=None):
    info = info or p.lstat()
    folder = stat.S_ISDIR(info.st_mode)
    return dict(name=p.name or p.anchor, path=str(p), folder=folder, ext='' if folder else p.suffix.lower()[1:],
                size=None if folder else info.st_size, mtime=info.st_mtime,
                copyable=not folder and p.suffix.lower() in COPYABLE,
                openable=not folder and p.suffix.lower() in OPENABLE)


class Workspace:
    def __init__(self, base, drives, common, project_roots):
        self.base = Path(base)
        self.drives = [Path(d) for d in drives]
        self.output = self.base / '办公成果'
        self.dev = self.base / '新建项目'
        self.data = self.base / '工作台数据'
        self.internal = self.base / '系统'
        self.lock = Lock()
        for p in (self.base, self.output, self.dev, self.data):
            p.mkdir(exist_ok=True)
            self.checked(p, private=True)
        self.common = [self.output, *common]
        self.dev_roots = [self.dev, *project_roots]

    def checked(self, path, *, private=False):
        p = Path(path)
        root = next((d for d in self.drives if p.is_relative_to(d)), None)
        if not root or not p.is_absolute() or '..' in p.parts or p.is_reserved():
            raise ValueError('请选择本地磁盘中的有效位置')
        if not private and (p.is_relative_to(self.data) or p.is_relative_to(self.internal)):
            raise ValueError('工作台内部目录不参与文件操作')
        current = root
        for part in p.relative_to(root).parts:
            if ':' in part or part.endswith((' ', '.')) or Path(part).is_reserved():
                raise ValueError('无效的 Windows 路径')
            current = current / part
            if not visible(part, current.lstat()):
                raise ValueError('隐藏、系统、链接和脱机项目不在浏览范围内')
        return p

    def folder(self, path):
        p = self.checked(path)
        if not p.is_dir():
            raise ValueError('请选择文件夹')
        return p

    def entries(self, folder, *, deadline=None):
        with os.scandir(folder) as listing:
            for entry in listing:
                if deadline is not None and time.monotonic() >= deadline:
                    raise TimeoutError('已达到搜索时间上限')
                try:
                    info = entry.stat(follow_symlinks=False)
                    if not visible(entry.name, info):
                        continue
                    p = Path(entry.path)
                    if p not in (self.internal, self.data):
                        yield p, info
                except OSError:
                    continue

    def listing(self, path, offset=0, sort='name'):
        p = self.folder(path)
        if offset < 0 or sort not in ('name', 'mtime', 'size'):
            raise ValueError('无效的排序或页码')
        rows = []
        partial = False
        for item, info in self.entries(p):
            if len(rows) == 10000:
                partial = True
                break
            rows.append(describe(item, info))
        rows.sort(key=lambda e: (not e['folder'], -(e[sort] or 0) if sort != 'name' else 0, e['name'].casefold()))
        return dict(path=str(p), parent=None if p in self.drives else str(p.parent), items=rows[offset:offset+100], total=len(rows), offset=offset, partial=partial)

    def _walk(self, roots, *, term='', docs=False, limit=100, depth=30, seconds=2.5, budget=35000):
        queue = deque((p, 0) for p in dict.fromkeys(roots))
        seen, items = set(), []
        stop = time.monotonic() + seconds
        partial = False
        while queue:
            if time.monotonic() >= stop:
                return dict(items=items, partial=True)
            folder, level = queue.popleft()
            if folder in seen:
                continue
            seen.add(folder)
            try:
                for p, st in self.entries(self.folder(folder), deadline=stop):
                    budget -= 1
                    if budget < 0 or time.monotonic() >= stop:
                        return dict(items=items, partial=True)
                    if stat.S_ISDIR(st.st_mode):
                        if p.name.casefold() not in SKIP:
                            if level < depth:
                                queue.append((p, level+1))
                            elif not docs:
                                partial = True
                        if docs:
                            continue
                    elif docs and p.suffix.lower() not in DOCS:
                        continue
                    if term in p.name.casefold():
                        items.append(describe(p, st))
                        if len(items) >= limit:
                            return dict(items=items, partial=True)
            except TimeoutError:
                return dict(items=items, partial=True)
            except (ValueError, OSError):
                partial = True
        return dict(items=items, partial=partial)

    def search(self, term, path=None, limit=100):
        if not 1 <= len(term.strip()) <= 100:
            raise ValueError('输入文件名或关键词，最多 100 个字符')
        roots = [self.folder(path)] if path else self.common + self.dev_roots
        return self._walk(roots, term=term.strip().casefold(), limit=limit)

    def recent(self):
        result = self._walk(self.common, docs=True, depth=2, limit=3000, seconds=1.4, budget=14000)
        result['items'] = sorted(result['items'], key=lambda e: e['mtime'], reverse=True)[:100]
        return result

    def projects(self, *, drives=None, progress=None):
        """Inspect directory entries only. Keep nested packages and never descend into links."""
        roots = dict.fromkeys(self.drives if drives is None else drives)
        pending = [(p, None, False, False) for p in roots]
        home = Path.home()
        found = []
        checked = skipped = 0
        while pending:
            folder, info, nested, component = pending.pop()
            checked += 1
            if progress and checked % 256 == 0:
                progress(checked, skipped, len(found))
            names, extensions, children = set(), set(), []
            msys = folder.name.casefold() in ('msys32', 'msys64')
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        name = entry.name.casefold()
                        # Hidden .git and .idea are evidence at this level, never scan targets.
                        if name in MARKERS or name in ('index.html', 'main.py', 'app.vue', 'js', 'css', 'projectsettings'):
                            names.add(name)
                        ext = name.rpartition('.')[2] if '.' in name else ''
                        if ext in PROJECT_SUFFIXES or ext in ('js', 'css', 'ts'):
                            extensions.add(ext)
                        if name.startswith(HIDDEN_PREFIXES) or (name in PROJECT_SKIP and folder != self.dev):
                            continue
                        if msys and name in MSYS_PACKAGES:
                            continue
                        try:
                            if not entry.is_dir(follow_symlinks=False):
                                continue
                            meta = entry.stat(follow_symlinks=False)
                        except OSError:
                            skipped += 1
                            continue
                        if not visible(entry.name, meta):
                            continue
                        child = Path(entry.path)
                        # The Go module cache holds a go.mod for every downloaded version of every module.
                        if child not in (self.data, self.internal) and child not in roots and tuple(p.casefold() for p in child.parts[-4:-1]) != ('go', 'pkg', 'mod'):
                            children.append((child, meta, name in ('uni_modules', 'nativeplugins')))
            except OSError:
                skipped += 1
                continue

            repo = bool(names & {'.git', '.hg', '.svn'})
            tags = [tag for key, tag in MARKERS.items() if key in names]
            tags.extend(tag for ext, tag in PROJECT_SUFFIXES.items() if ext in extensions)
            if 'projectsettings' in names and (folder / 'ProjectSettings' / 'ProjectVersion.txt').is_file():
                tags.append('Unity')
            # The user profile and drive roots are containers, even when versioned as a dotfiles repository
            # or holding a stray package manifest; they never make the folders below them "nested".
            top = folder == home or folder in roots
            if top:
                tags = []
            elif not tags and not nested:
                if 'main.py' in names:
                    tags = ['Python']
                elif 'app.vue' in names:
                    tags = ['Vue']
                elif 'index.html' in names and (names & {'js', 'css'} or extensions & {'js', 'css', 'ts'}):
                    tags = ['Web']
            created = folder.parent == self.dev
            if created and not tags:
                tags = ['新建目录']
            if tags:
                if repo or created:
                    nested = component = False
                role = '组件' if component else '子项目' if nested else '主项目'
                found.append(dict(describe(folder, info), tags=list(dict.fromkeys(tags)), role=role))
            for child, meta, is_component in children:
                pending.append((child, meta, nested or bool(tags), component or is_component))
        if progress:
            progress(checked, skipped, len(found))
        return sorted(found, key=lambda row: (PROJECT_ROLES.index(row['role']), -row['mtime'], row['path'].casefold()))

    def _new(self, name, ext, *, source=None, data=None):
        dest = self.folder(self.output if ext else self.dev)
        stem = valid_name(name)
        for i in range(1, 10000):
            p = dest / (stem + (f' ({i})' if i > 1 else '') + ext)
            try:
                if source is not None:
                    # Windows CopyFile preserves download-zone metadata and fails on collision.
                    win32file.CopyFile(str(source), str(p), True)
                    return p
                if not ext:
                    p.mkdir()
                    return p
                out = p.open('xb')
            except FileExistsError:
                continue
            except pywintypes.error as error:
                if error.winerror in (80, 183):
                    continue
                raise OSError('复制失败') from error
            with out:
                out.write(data)
            return p
        raise ValueError('同名文件过多，请换一个名称')

    def copy(self, source):
        src = self.checked(source)
        if not src.is_file() or src.suffix.lower() not in COPYABLE:
            raise ValueError('仅支持文档和常见图片副本')
        info = src.stat()
        if info.st_size > 512 * 1024**2:
            raise ValueError('此文件超过 512 MB，请在资源管理器中处理')
        out = self._new(src.stem[:70]+' - 副本', src.suffix, source=src)
        if out.stat().st_size != info.st_size or src.stat().st_mtime_ns != info.st_mtime_ns:
            raise ValueError('原件发生变化，保留了未验证的副本，请核对后重试')
        if out.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY:
            out.chmod(stat.S_IWRITE)
        return out

    def create(self, kind, text):
        if kind == 'project':
            return self._new(text, '')
        if kind not in ('docx', 'xlsx', 'pptx'):
            raise ValueError('不支持这种新建类型')
        title = valid_name(re.sub(rf'\.{kind}$', '', text.strip(), flags=re.I))
        raw = generate(kind, title)
        return self._new(title, '.'+kind, data=raw)

    def pins(self):
        p = self.data / '收藏.json'
        try:
            obj = json.loads(self.checked(p, private=True).read_text(encoding='utf-8-sig'))
            if not isinstance(obj, dict):
                raise ValueError
            for key in ('dir', 'app'):
                values = obj.get(key)
                if not isinstance(values, list) or len(values) > 40 or not all(isinstance(v, str) for v in values):
                    raise ValueError
            pins = {key: obj[key] for key in ('dir', 'app')}
            json.dumps(pins, ensure_ascii=False).encode('utf-8')
            return pins
        except FileNotFoundError:
            return dict(dir=[], app=[])
        except (OSError, ValueError, RecursionError) as error:
            raise PinsUnavailable('暂时无法读取收藏，已保留原文件。请检查“工作台数据”里的“收藏.json”，修复后刷新。') from error

    def pin(self, kind, value, enabled):
        if kind not in ('dir','app') or not isinstance(enabled, bool):
            raise ValueError('无效的收藏操作')
        if kind == 'dir' and enabled:
            value = str(self.folder(value))
        with self.lock:
            pins = self.pins()
            values = pins[kind]
            if enabled and value not in values:
                if len(values) >= 40:
                    raise ValueError('此类收藏已达 40 项，请先取消其他收藏')
                values.append(value)
            if not enabled and value in values:
                values.remove(value)
            self.checked(self.data, private=True)
            with tempfile.NamedTemporaryFile(dir=self.data, mode='w', encoding='utf-8', delete=False) as f:
                json.dump(pins, f, ensure_ascii=False)
            os.replace(f.name, self.data / '收藏.json')
            return pins
