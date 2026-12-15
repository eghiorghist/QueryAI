@echo off
title QueryAI
echo Close this window to stop QueryAI.
py -B "%~dp0app.py" --desktop
if errorlevel 1 pause
