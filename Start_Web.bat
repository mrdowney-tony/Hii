@echo off
cd /d "%~dp0"
echo Starting Havells DigiTap Web App at http://127.0.0.1:8000 ...
python web_app.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo DigiTap Web App exited with error code %ERRORLEVEL%.
    pause
)
