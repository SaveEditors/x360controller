@echo off
setlocal

set "NAME=360cli"
set "WINDOWS_DIR=%~dp0"
set "REPO_ROOT=%WINDOWS_DIR%.."
set "DIST_DIR=%REPO_ROOT%\dist"
set "WORK_DIR=%REPO_ROOT%\build\pyinstaller-cli"
set "SPEC_DIR=%REPO_ROOT%\build\pyinstaller-cli-spec"

pyinstaller --noconfirm --clean ^
  --onefile ^
  --console ^
  --name "%NAME%" ^
  --icon "%WINDOWS_DIR%icon.ico" ^
  --hidden-import controller_runtime ^
  --hidden-import gui_api ^
  --hidden-import local_control ^
  --distpath "%DIST_DIR%" ^
  --workpath "%WORK_DIR%" ^
  --specpath "%SPEC_DIR%" ^
  "%WINDOWS_DIR%wireless_controller_server.py"

endlocal
