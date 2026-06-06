@echo off
:: IPTracker — Windows Server Installer
:: Registers server.py as a scheduled task that runs at logon (hidden)

echo.
echo  +------------------------------------------+
echo  ^|   IPTracker Server — Windows Installer    ^|
echo  +------------------------------------------+
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://python.org
    pause & exit /b 1
)

net session >nul 2>&1
if errorlevel 1 (
    echo [WARN] Run as Administrator for best results.
    echo.
)

set SCRIPT_DIR=%~dp0
set SERVER_PY=%SCRIPT_DIR%server.py

if not exist "%SERVER_PY%" (
    echo [ERROR] server.py not found in %SCRIPT_DIR%
    pause & exit /b 1
)

set TASK_NAME=IPTrackerServer
set PYTHON=%~f0
for /f "delims=" %%i in ('python -c "import sys; print(sys.executable)"') do set PYTHON=%%i

schtasks /Create /F ^
  /TN "%TASK_NAME%" ^
  /TR "\"%PYTHON%\" \"%SERVER_PY%\"" ^
  /SC ONLOGON ^
  /RL HIGHEST ^
  /DELAY 0000:15

if errorlevel 1 (
    echo [ERROR] Failed to create task. Try running as Administrator.
) else (
    echo [OK] Task '%TASK_NAME%' created.
    echo      Server will start automatically at every logon.
    echo.
    echo      To start it now:
    echo        python "%SERVER_PY%"
    echo.
    echo      Dashboard will be at:
    echo        http://YOUR_IP:%5555%/
)

pause
