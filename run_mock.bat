@echo off
rem Mock mode: no API key and no internet needed.
call "%~dp0setup_env.bat" || goto end
:menu
echo.
echo   1. Run all sample scenarios
echo   2. Enter my own fictional scenario
echo   3. Show the review queue (most serious first)
echo   4. Record a follow-up check-in
echo   5. Exit
set "choice="
set /p "choice=Choose 1 to 5: "
if "%choice%"=="1" "%PY%" main.py run --all
if "%choice%"=="2" "%PY%" main.py new --page --save-test
if "%choice%"=="3" "%PY%" main.py queue
if "%choice%"=="4" "%PY%" main.py checkin
if "%choice%"=="5" exit /b 0
if not defined choice exit /b 0
goto menu
:end
pause
