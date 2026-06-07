@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [启动] 正在激活虚拟环境...
.venv\Scripts\python.exe main.py
echo.
echo [结束] 按任意键退出...
pause >nul
