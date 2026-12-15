@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul || (echo Install Python 3.12 with the Python Launcher: https://www.python.org/downloads/windows/ & pause & exit /b 1)
py -3.12 -m venv .venv || goto :fail
.venv\Scripts\python.exe -m pip install --upgrade pip || goto :fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto :fail
echo Installation complete. Open EmberDesk with start.cmd.
pause
exit /b 0
:fail
echo Installation failed. Check Python 3.12 and your internet connection.
pause
exit /b 1
