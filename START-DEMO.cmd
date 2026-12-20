@echo off
setlocal
wsl.exe --cd "%~dp0." -- bash scripts/demo.sh start
if not "%ERRORLEVEL%"=="0" (
  echo.
  echo Demo could not start. Check WSL 2, Docker Desktop, and the message above.
  pause
  exit /b 1
)
start "" "http://127.0.0.1:25173"
echo.
echo Keep this window open to read the demo login and the recipient number.
pause
