@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Python virtual environment not found. Running setup.bat first...
    call setup.bat
)

echo ======================================================
echo   Starting Dynamic Laboratory System...
echo   URL: http://127.0.0.1:8000
echo   Machine Listeners: HL7 Port 5100 ^| ASTM Port 5200
echo ======================================================
echo.
echo Keep this window open while using the software.
echo Close this window (or press Ctrl+C) to stop the server.
echo.

:: Background helper waits until /api/health responds, then opens Edge/Browser
start "" /B powershell -NoProfile -WindowStyle Hidden -Command ^
  "for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { break } } catch {}; Start-Sleep -Milliseconds 500 }; " ^
  "$edge = '${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe'; " ^
  "if (-not (Test-Path $edge)) { $edge = '${env:ProgramFiles}\Microsoft\Edge\Application\msedge.exe' }; " ^
  "if (Test-Path $edge) { Start-Process $edge '--app=http://127.0.0.1:8000' } else { Start-Process 'http://127.0.0.1:8000' }"

".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
