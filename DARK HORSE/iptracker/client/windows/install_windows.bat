@echo off
:: IPTracker — Windows Setup
:: Run this as Administrator to install the client as a scheduled task

echo.
echo  +-----------------------------------------+
echo  ^|   IPTracker Client — Windows Installer   ^|
echo  +-----------------------------------------+
echo.

:: Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download from https://python.org and ensure "Add to PATH" is checked.
    pause
    exit /b 1
)

:: Check for admin
net session >nul 2>&1
if errorlevel 1 (
    echo [WARN] Not running as Administrator.
    echo        Task Scheduler install may fail. Right-click this file and
    echo        select "Run as Administrator" for best results.
    echo.
)

:: Get the directory of this batch file
set SCRIPT_DIR=%~dp0
set CLIENT_PY=%SCRIPT_DIR%client_windows.py

echo [1/2] Checking client script...
if not exist "%CLIENT_PY%" (
    echo [ERROR] client_windows.py not found in %SCRIPT_DIR%
    pause
    exit /b 1
)
echo       Found: %CLIENT_PY%

echo.
echo [2/2] Registering Windows Task Scheduler entry...
python "%CLIENT_PY%" --install

echo.
echo Done! The client will now start automatically on logon.
echo To run it right now:
echo   python "%CLIENT_PY%"
echo.
pause
