@echo off
setlocal
title Prohori AI - Local Stack Launcher
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%PROHORI_NO_PAUSE%"=="" (
    echo.
    if not "%EXIT_CODE%"=="0" (
        echo [!] Launcher exited with code %EXIT_CODE%. Review the messages above.
    ) else (
        echo [*] You may close this launcher window; background service windows keep running.
    )
    pause
)
exit /b %EXIT_CODE%
