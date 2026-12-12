@echo off
rem Double-click to open Audio Lab in your browser. Keep this window open (minimized is fine).
title Audio Lab - keep this window open
cd /d "%~dp0"
if not defined AUDIOLAB_ENV set "AUDIOLAB_ENV=%USERPROFILE%\conda-envs\audiolab"
if not exist "%AUDIOLAB_ENV%\python.exe" (
    echo Audio Lab is not set up yet. Double-click setup.bat first.
    pause
    exit /b 1
)
"%AUDIOLAB_ENV%\python.exe" -m audiolab %*
if errorlevel 1 (
    echo.
    echo Audio Lab stopped with an error. See the message above.
    pause
)
