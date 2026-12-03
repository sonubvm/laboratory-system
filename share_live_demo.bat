@echo off
setlocal
cd /d "%~dp0"

echo ======================================================
echo   Share Live Demo URL with Client (Public HTTPS)
echo ======================================================
echo.
echo Make sure start_lab.bat (port 8000) is running first!
echo Checking http://127.0.0.1:8000/api/health ...

powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %ERRORLEVEL% NEQ 0 (
    echo [INFO] Local server is not running yet. Starting it in background...
    start "" /B ".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
    timeout /t 3 /nobreak >nul
)

where cloudflared >nul 2>&1
if %ERRORLEVEL%==0 (
    echo Using Cloudflare Quick Tunnel...
    
    echo Copy the https://*.trycloudflare.com URL shown below and send to your client!
    echo.
    cloudflared tunnel --url http://127.0.0.1:8000
    goto :eof
)

echo cloudflared not found. Using built-in Windows SSH Tunnel (localhost.run)...
echo Copy the https://*.lhr.life URL shown below and send to your client!
echo (Press Ctrl+C to stop sharing when demo is finished.)
echo.
ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R 80:127.0.0.1:8000 nokey@localhost.run
pause
