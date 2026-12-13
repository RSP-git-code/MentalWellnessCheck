@echo off
rem Used by the other .bat files. Creates .venv the first time.
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" exit /b 0
set "BASE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%BASE%" set "BASE=python"
echo First run: creating the virtual environment...
"%BASE%" -m venv .venv
if errorlevel 1 (
    echo Could not create it. Install Python 3.10 or newer, then try again.
    exit /b 1
)
exit /b 0
