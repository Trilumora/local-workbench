from pathlib import Path
import sys
import ctypes

base = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(base / '系统'))
try:
    from server import run
    run(base, open_window='--panel' not in sys.argv)
except Exception as error:
    message = f'工作台未能启动：{error}\n请检查 Python 及本机端口 48731，或把此提示发给 OpenCode。'
    if sys.stderr:
        raise
    ctypes.windll.user32.MessageBoxW(None, message, '本机工作台', 16)
