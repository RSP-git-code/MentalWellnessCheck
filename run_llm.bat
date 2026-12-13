@echo off
rem LLM mode: sends your fictional scenario to the Anthropic API. The key is never saved.
setlocal
call "%~dp0setup_env.bat" || goto end
"%PY%" -c "import anthropic" 2>nul || "%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto end
if not defined ANTHROPIC_API_KEY set /p "ANTHROPIC_API_KEY=Paste your API key and press Enter: "
"%PY%" main.py new --provider anthropic --page --save-test
:end
pause
