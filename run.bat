@echo off
title Harumanis Check - Server FastAPI
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Membuat virtual environment dan memasang paket...
    py -3.12 -m venv .venv 2>nul || python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo.
echo ============================================
echo   Harumanis Check berjalan di:
echo   http://127.0.0.1:8000
echo   Dokumentasi API: http://127.0.0.1:8000/docs
echo.
echo   Tekan Ctrl+C untuk menghentikan server.
echo ============================================
echo.

start "" /min cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
