@echo off
setlocal
title x360 Controller

set "ARGS=%*"
echo %ARGS% | findstr /c:"--once-packet" /c:"--demo-guide-a" /c:"--show-keys" /c:"--no-keyboard" /c:"--no-xinput" /c:"--run-seconds" /c:"--help" /c:"-h" >nul
if not errorlevel 1 (
    python "%~dp0wireless_controller_server.py" %*
) else (
    python "%~dp0server_gui.py" %*
)

endlocal
