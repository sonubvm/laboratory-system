@echo off
setlocal
cd /d "%~dp0"
echo ======================================================
echo   Dynamic Laboratory Information System - Setup
echo ======================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating Python virtual environment...
    python -m venv .venv
) else (
    echo [1/3] Python virtual environment already exists.
)

echo [2/3] Installing Python dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements.txt

where npm >nul 2>&1
if %ERRORLEVEL%==0 (
    if exist "frontend\package.json" (
        echo [3/3] Building Frontend Web UI...
        pushd frontend
        call npm install
        call npm run build
        popd
    )
) else (
    echo [3/3] Node.js/npm not found, skipping frontend rebuild (using pre-built dist if present).
)

echo.
echo Setup complete! Run "start_lab.bat" to launch the Laboratory Software.
pause
