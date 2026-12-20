@echo off
setlocal
wsl.exe --cd "%~dp0." -- bash scripts/demo.sh stop
if not "%ERRORLEVEL%"=="0" (
  echo.
  echo Demo could not stop. Check WSL 2 and Docker Desktop.
  pause
  exit /b 1
)
