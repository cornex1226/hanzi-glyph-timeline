@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=C:\Python314\python.exe"
if not exist "%PY%" set "PY=python"

echo.
echo   汉字字形演变 . 证据链时间轴  本地预览
echo   地址： http://localhost:8000/
echo   关闭本窗口即停止服务。
echo.

start "" http://localhost:8000/
"%PY%" -m http.server 8000
