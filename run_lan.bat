@echo off
chcp 65001 >nul
title VieNeu-TTS Studio (Local & LAN)

cd /d "%~dp0"

set GRADIO_SERVER_NAME=0.0.0.0
set GRADIO_SERVER_PORT=7860
set GRADIO_SHARE=false
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
set PYTHONPATH=%~dp0src;%~dp0
for /f "delims=" %%f in ('dir /b /s "%LOCALAPPDATA%\Microsoft\WinGet\Packages\ffmpeg.exe" 2^>nul') do set "PATH=%%~dpf;%PATH%"

echo ============================================================
echo   VieNeu-TTS Studio - Che do Local ^& Mang noi bo (LAN)
echo ============================================================
echo.
echo   May tinh nay : http://localhost:7860
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    for /f "tokens=1" %%b in ("%%a") do (
        echo   Mang noi bo  : http://%%b:7860
    )
)
echo.
echo   Nhan Ctrl+C de dung server.
echo ============================================================
echo.

".venv\Scripts\python.exe" -m apps.gradio_main
pause
