# YTGrab 🎬
> A powerful local YouTube downloader built with Python — no hosting, no cloud, runs entirely on your machine.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.x-lightgrey?style=flat-square&logo=flask)
![yt-dlp](https://img.shields.io/badge/yt--dlp-latest-red?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Mac%20%7C%20Linux-green?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

---

## What is YTGrab?

YTGrab is a locally-hosted YouTube downloader with a clean browser-based UI. You run one file, your browser opens automatically, and you can download any YouTube video in any quality — with full audio, no watermarks, no limits, no subscriptions.

Built as a personal tool for developers and power users who want full control over their downloads without relying on sketchy online sites.

---

## Features

- **Clean UI** — paste link, pick quality, download. That's it.
- **Video + Audio merged** — every video option has full audio, no silent downloads
- **Multiple resolutions** — 144p up to 4K, whatever YouTube provides
- **Audio extraction** — download as MP3, M4A, or Opus
- **Live progress** — real-time progress bar, speed, and ETA
- **Fast downloads** — 16 concurrent fragments, 10MB chunks, auto-retry on failure
- **Long video support** — handles 1-hour+ videos without timeout issues
- **Auto folder** — saves to `D:\Downloads\YTGrab` on Windows (falls back to `~/Downloads/YTGrab`)
- **One-click folder open** — open download folder directly from the UI
- **100% local** — no data leaves your machine except to YouTube

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3 + Flask |
| Downloader | yt-dlp |
| Frontend | Vanilla HTML / CSS / JS |
| Architecture | Polling-based progress (no SSE/websockets needed) |

---

## Requirements

- **Python 3.8+** — [python.org](https://www.python.org/downloads/)
- **pip** — comes with Python
- **ffmpeg** — required for merging video+audio and audio conversion

### Installing ffmpeg

**Windows:**
1. Download from [ffmpeg.org](https://ffmpeg.org/download.html)
2. Extract the zip
3. Add the `bin` folder to your system PATH
4. Verify: open CMD and run `ffmpeg -version`

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg
```

---

## Installation & Usage

### Windows
```
Double-click START.bat
```
That's it. It installs dependencies automatically and opens your browser.

### macOS / Linux
```bash
chmod +x start.sh
./start.sh
```

### Manual (any platform)
```bash
pip install flask yt-dlp
python app.py
```

Then open **http://localhost:5000** in your browser.

---

## How to Use

```
1. Paste a YouTube URL into the input box
2. Click "Fetch Info"
3. Browse available resolutions under VIDEO section
   — or pick MP3 / M4A / Opus under AUDIO ONLY
4. Click "⬇ Download"
5. Watch the live progress bar
6. Click "Open Folder" when done
```

---

## Project Structure

```
YTGrab/
├── app.py            # Flask backend — API routes, yt-dlp logic, job queue
├── index.html        # Frontend UI — single file, no build step needed
├── requirements.txt  # Python dependencies
├── START.bat         # Windows one-click launcher
├── start.sh          # macOS / Linux launcher
└── README.md         # This file
```

---

## How It Works

```
Browser                    Flask (localhost:5000)          yt-dlp
  │                               │                           │
  │── POST /api/info ────────────>│                           │
  │                               │── extract_info() ────────>│
  │                               │<─ video metadata ─────────│
  │<─ title, formats, thumbnail ──│                           │
  │                               │                           │
  │── POST /api/download ────────>│                           │
  │<─ { job_id } ─────────────────│                           │
  │                               │── Thread: ydl.download() >│
  │── GET /api/progress/job_id ──>│   (runs in background)    │
  │<─ { pct, speed, eta, status} ─│                           │
  │   (polls every 900ms)         │                           │
  │                               │<─ progress hooks ─────────│
  │<─ { status: "done" } ─────────│                           │
```

---

## Download Speed Optimizations

YTGrab is tuned for maximum speed out of the box:

- `concurrent_fragment_downloads: 16` — downloads 16 video fragments simultaneously
- `http_chunk_size: 10MB` — large chunk size reduces round trips
- `buffersize: 256KB` — fast disk writes
- `continuedl: True` — resumes interrupted downloads instead of restarting
- `retries: 10` — auto-retries on network hiccups
- `geo_bypass: True` — routes around regional CDN restrictions

---

## Notes

- This tool is for **personal use only**. Respect YouTube's Terms of Service and only download content you have the right to download.
- Audio conversion (MP3/M4A) requires ffmpeg. Video downloads work without it only if the stream already contains audio — for merged HD downloads ffmpeg is mandatory.
- YouTube occasionally changes their API. If downloads break, run `pip install yt-dlp --upgrade` to get the latest version.

---

## Built By

**Umar J** — Python Developer & AI Engineer

---

## License

MIT License — free to use, modify, and distribute.
