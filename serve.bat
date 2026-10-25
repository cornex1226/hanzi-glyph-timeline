@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title 汉字字形演变 - 本地预览
cls

rem ---- 首选用 PowerShell 启动器：自动找空闲端口、等端口就绪再开浏览器 ----
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0serve.ps1"
if not errorlevel 1 goto :done

rem ---- 兜底：PowerShell 不可用时直接起服务（固定 8000 端口） ----
echo.
echo   [提示] PowerShell 启动器没跑起来，改用直接启动（固定 8000 端口）。
echo.
set "PY=C:\Python314\python.exe"
if not exist "%PY%" set "PY=python"
start "" http://127.0.0.1:8000/
"%PY%" -m http.server 8000 --bind 127.0.0.1 --directory "%~dp0"
echo.
echo   服务已退出。若是报错，把上面的文字发我即可定位。
pause

:done
endlocal
