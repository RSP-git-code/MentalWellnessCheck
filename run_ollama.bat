@echo off
rem Local LLM mode through Ollama: free, no key, nothing leaves this computer.
call "%~dp0setup_env.bat" || goto end
echo Each case can take a few minutes on a computer without a graphics card.
"%PY%" main.py new --provider ollama --page --save-test
:end
pause
