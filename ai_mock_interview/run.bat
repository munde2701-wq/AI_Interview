@echo off
setlocal
cd /d "%~dp0"
title AI Mock Interview System

where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or not in PATH.
  echo Install Python 3.10+ from https://www.python.org/downloads/ and tick "Add Python to PATH".
  pause
  exit /b 1
)

if not exist venv\Scripts\activate.bat (
  echo Creating virtual environment, please wait...
  python -m venv venv
  if errorlevel 1 (
    echo Could not create the virtual environment.
    pause
    exit /b 1
  )
)

call venv\Scripts\activate.bat

if not exist venv\.installed (
  echo Installing libraries - first time only, needs internet...
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Installation failed. Check your internet connection and run this file again.
    pause
    exit /b 1
  )
  echo done> venv\.installed
)

echo.
echo ================================================
echo   AI Mock Interview System is starting...
echo   Open:  http://localhost:8501
echo   Stop:  press Ctrl+C in this window
echo ================================================
echo.

if /i "%~1"=="network" (
  echo Other devices on the same WiFi can open one of these links:
  for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo    http://%%a:8501
  echo.
  streamlit run app.py --server.address 0.0.0.0 --server.port 8501
) else (
  streamlit run app.py --server.port 8501
)

pause
