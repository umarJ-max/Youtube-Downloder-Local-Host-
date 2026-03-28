@echo off
title YTGrab — YouTube Downloader
echo.
echo  =============================================
echo   YTGrab - Local YouTube Downloader
echo  =============================================
echo.

REM Try py launcher first (standard on Windows), then python
where py >nul 2>&1
if %errorlevel% == 0 (
    echo  Installing dependencies via py...
    py -m pip install flask yt-dlp --upgrade -q
    echo.
    echo  Starting server — browser will open shortly.
    echo  Press Ctrl+C to stop.
    echo.
    py app.py
) else (
    where python >nul 2>&1
    if %errorlevel% == 0 (
        echo  Installing dependencies via python...
        python -m pip install flask yt-dlp --upgrade -q
        echo.
        echo  Starting server — browser will open shortly.
        echo  Press Ctrl+C to stop.
        echo.
        python app.py
    ) else (
        echo  ERROR: Python not found!
        echo  Please install Python from https://www.python.org/downloads/
        echo  Make sure to check "Add Python to PATH" during install.
        echo.
        pause
        exit /b 1
    )
)
pause
