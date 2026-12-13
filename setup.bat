@echo off
rem One-time setup: creates the conda env, installs packages, adds shortcuts.
title Audio Lab setup
cd /d "%~dp0"
if not defined AUDIOLAB_ENV set "AUDIOLAB_ENV=%USERPROFILE%\conda-envs\audiolab"

set "CONDA="
for %%C in ("%USERPROFILE%\OneDrive\Documents\miniconda\Scripts\conda.exe" "%USERPROFILE%\miniconda3\Scripts\conda.exe" "%USERPROFILE%\anaconda3\Scripts\conda.exe" "%LOCALAPPDATA%\miniconda3\Scripts\conda.exe" "%ProgramData%\miniconda3\Scripts\conda.exe") do (
    if not defined CONDA if exist %%C set "CONDA=%%~C"
)
if not defined CONDA for /f "delims=" %%C in ('where conda 2^>nul') do if not defined CONDA set "CONDA=%%C"
if not defined CONDA (
    echo Could not find conda. Install Miniconda, then run setup.bat again.
    pause
    exit /b 1
)
echo Using conda: %CONDA%

if not exist "%AUDIOLAB_ENV%\python.exe" (
    echo Creating Python 3.11 env at %AUDIOLAB_ENV% ...
    "%CONDA%" create -y --prefix "%AUDIOLAB_ENV%" -c conda-forge --override-channels python=3.11 pip || goto :fail
)

echo Installing Audio Lab packages ...
"%AUDIOLAB_ENV%\python.exe" -m pip install --upgrade pip || goto :fail
"%AUDIOLAB_ENV%\python.exe" -m pip install -r requirements.txt || goto :fail

echo Installing GPU PyTorch (about 2.5 GB, CUDA 13.0) ...
"%AUDIOLAB_ENV%\python.exe" -m pip install torch==2.11.0 torchaudio==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu130 --resume-retries 20 || goto :fail
echo Installing AI packages ...
"%AUDIOLAB_ENV%\python.exe" -m pip install -r requirements-ai.txt -c constraints.txt || goto :fail
"%AUDIOLAB_ENV%\python.exe" -m pip install --no-deps stable-audio-tools==0.0.19 || goto :fail

if not exist ".env" copy ".env.example" ".env" >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\make_shortcuts.ps1"

echo.
echo Setup done. Open Audio Lab from the "Audio Lab" icon on your Desktop or Start menu.
pause
exit /b 0

:fail
echo.
echo Setup failed - see the message above.
pause
exit /b 1
