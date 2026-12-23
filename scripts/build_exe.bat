@echo off
REM Builds a standalone app: dist\HandMouse-<version>.exe
setlocal
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto :error
)
set "PY=.venv\Scripts\python"
%PY% -m pip install -e .[build] || goto :error

set "VERSION="
for /f "usebackq delims=" %%v in (`%PY% -c "import handmouse; print(handmouse.__version__)"`) do set "VERSION=%%v"
if not defined VERSION goto :error

REM Pack the hand model into the exe so the finished app works offline.
%PY% -m handmouse.model build\models\hand_landmarker.task || goto :error

%PY% -m PyInstaller --noconfirm --onefile --windowed --name "HandMouse-%VERSION%" ^
  --specpath build --paths src ^
  --collect-all mediapipe ^
  --hidden-import handmouse.tracker ^
  --add-data "%CD%\build\models\hand_landmarker.task;models" ^
  src\handmouse\__main__.py || goto :error

REM Signs only if a certificate is set; see scripts\sign_exe.py.
%PY% scripts\sign_exe.py "dist\HandMouse-%VERSION%.exe" || goto :error

echo.
echo Done: dist\HandMouse-%VERSION%.exe
goto :eof

:error
echo Build failed.
exit /b 1
