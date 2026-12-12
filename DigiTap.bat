@echo off
cd /d "%~dp0"
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo DigiTap Desktop exited with error code %ERRORLEVEL%.
    pause
)
