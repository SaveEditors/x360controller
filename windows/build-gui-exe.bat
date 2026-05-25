@echo off
setlocal

set "NAME=x360-controller-windows"
set "WINDOWS_DIR=%~dp0"
set "REPO_ROOT=%WINDOWS_DIR%.."
set "DIST_DIR=%REPO_ROOT%\dist"
set "WORK_DIR=%REPO_ROOT%\build\pyinstaller-gui"
set "SPEC_DIR=%REPO_ROOT%\build\pyinstaller-gui-spec"

pyinstaller --noconfirm --clean ^
  --onefile ^
  --windowed ^
  --name "%NAME%" ^
  --icon "%WINDOWS_DIR%icon.ico" ^
  --hidden-import webview ^
  --add-data "%WINDOWS_DIR%icon.ico;." ^
  --add-data "%WINDOWS_DIR%gui;gui" ^
  --distpath "%DIST_DIR%" ^
  --workpath "%WORK_DIR%" ^
  --specpath "%SPEC_DIR%" ^
  "%WINDOWS_DIR%server_gui.py"

endlocal
