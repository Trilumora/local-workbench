@echo off
setlocal
set "PYW=%LocalAppData%\Programs\Python\Python312\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw.exe"
start "" "%PYW%" -I -B -X utf8 "%~dp0launch.pyw"
endlocal
