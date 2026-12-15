@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (echo Run install.cmd first. & pause & exit /b 1)
start "" "%CD%\.venv\Scripts\pythonw.exe" "%CD%\main.py" %*
