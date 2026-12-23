@echo off
REM Sets up HandMouse the first time, then starts it.
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Setting up HandMouse. This needs internet and can take a few minutes...
  python -m venv .venv || goto :error
)
if not exist .venv\installed.txt (
  .venv\Scripts\python -m pip install -e . || goto :error
  echo ok> .venv\installed.txt
)
start "" .venv\Scripts\pythonw -m handmouse
goto :eof

:error
echo.
echo Setup failed. HandMouse needs 64-bit Python 3.10 or newer from https://www.python.org
pause
exit /b 1
