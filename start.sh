#!/bin/bash
echo ""
echo " ============================================="
echo "  YTGrab - Local YouTube Downloader"
echo "  Installing/updating dependencies..."
echo " ============================================="
echo ""
pip3 install flask yt-dlp --upgrade -q
echo ""
echo " Starting server... Browser will open shortly."
echo " Press Ctrl+C to stop."
echo ""
python3 app.py
