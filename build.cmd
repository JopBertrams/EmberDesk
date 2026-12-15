@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install.cmd first. & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install "pyinstaller>=6.12,<7" || goto :fail
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onefile --name EmberDesk --icon assets\emberdesk.ico --add-data "assets/emberdesk.ico:assets" --collect-submodules bleak.backends.winrt --collect-submodules winrt --hidden-import pystray._win32 main.py || goto :fail
echo Build complete: dist\EmberDesk\EmberDesk.exe
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1
