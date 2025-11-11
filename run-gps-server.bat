@echo off
echo ╔════════════════════════════════════════════════════════╗
echo ║                                                        ║
echo ║   🌍 Starting GPS Real-Time Disaster Predictor 🌍     ║
echo ║                                                        ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo 🔍 Searching for Python installation...
echo.

REM Check common Python installation paths
set PYTHON_FOUND=0

REM Check if python is in PATH
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ Found Python in PATH
    set PYTHON_CMD=python
    set PYTHON_FOUND=1
    goto :install
)

REM Check Python in AppData
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    echo ✅ Found Python 3.12 in AppData
    set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    echo ✅ Found Python 3.11 in AppData
    set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
    echo ✅ Found Python 3.10 in AppData
    set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

if exist "%LOCALAPPDATA%\Programs\Python\Python39\python.exe" (
    echo ✅ Found Python 3.9 in AppData
    set PYTHON_CMD="%LOCALAPPDATA%\Programs\Python\Python39\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

REM Check Program Files
if exist "C:\Program Files\Python312\python.exe" (
    echo ✅ Found Python 3.12 in Program Files
    set PYTHON_CMD="C:\Program Files\Python312\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

if exist "C:\Program Files\Python311\python.exe" (
    echo ✅ Found Python 3.11 in Program Files
    set PYTHON_CMD="C:\Program Files\Python311\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

if exist "C:\Program Files\Python310\python.exe" (
    echo ✅ Found Python 3.10 in Program Files
    set PYTHON_CMD="C:\Program Files\Python310\python.exe"
    set PYTHON_FOUND=1
    goto :install
)

REM Check Downloads folder
if exist "%USERPROFILE%\Downloads\python-*\python.exe" (
    echo ✅ Found Python in Downloads
    for /d %%i in ("%USERPROFILE%\Downloads\python-*") do (
        set PYTHON_CMD="%%i\python.exe"
        set PYTHON_FOUND=1
        goto :install
    )
)

REM Check if py launcher is available
where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ Found Python Launcher (py)
    set PYTHON_CMD=py
    set PYTHON_FOUND=1
    goto :install
)

:not_found
if %PYTHON_FOUND% EQU 0 (
    echo.
    echo ❌ Python not found!
    echo.
    echo Please install Python from: https://www.python.org/downloads/
    echo.
    echo OR use the Node.js version which is already running:
    echo 👉 http://localhost:8080
    echo.
    pause
    exit /b 1
)

:install
echo.
echo 📦 Installing required packages...
echo.
cd backend
%PYTHON_CMD% -m pip install --upgrade pip
%PYTHON_CMD% -m pip install fastapi uvicorn httpx

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ⚠️  Package installation failed!
    echo.
    echo Trying alternative method...
    %PYTHON_CMD% -m ensurepip --default-pip
    %PYTHON_CMD% -m pip install fastapi uvicorn httpx
)

echo.
echo ✅ Packages installed!
echo.
echo 🚀 Starting GPS Real-Time Server...
echo.
echo ════════════════════════════════════════════════════════
echo.
echo 🌐 Server will start on: http://127.0.0.1:8000
echo 🧪 Test Page: http://127.0.0.1:8000/test
echo 📖 API Docs: http://127.0.0.1:8000/docs
echo.
echo 💡 Click "Detect My Location" to use GPS!
echo.
echo ════════════════════════════════════════════════════════
echo.

%PYTHON_CMD% realtime_gps.py

pause
