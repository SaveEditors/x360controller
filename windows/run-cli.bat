@echo off
setlocal
title x360 Controller CLI

python "%~dp0wireless_controller_server.py" %*

endlocal
