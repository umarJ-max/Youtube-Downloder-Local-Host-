"""
YTGrab — Local YouTube Downloader
Run: python app.py  →  opens http://localhost:5000
"""

import os
import sys
import uuid
import threading
import webbrowser
import subprocess
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory

try:
    import yt_dlp
except ImportError:
    print("Installing yt-dlp...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
    import yt_dlp


# ─── Download directory ───────────────────────────────────────────────────────
# On Windows: use D:\Downloads\YTGrab if D: drive exists, else fallback to
# user's Downloads folder on whatever drive they prefer.

def get_download_dir():
    if sys.platform == "win32":
        d_drive = Path("D:/Downloads/YTGrab")
        try:
            # Check D: exists and is accessible
            d_root = Path("D:/")
            if d_root.exists():
                d_drive.mkdir(parents=True, exist_ok=True)
                return d_drive
        except Exception:
            pass
        # Fallback: user's Downloads folder
        fallback = Path.home() / "Downloads" / "YTGrab"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
    else:
        # macOS / Linux
        fallback = Path.home() / "Downloads" / "YTGrab"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback

BASE_DIR             = Path(__file__).parent
DEFAULT_DOWNLOAD_DIR = get_download_dir()

app  = Flask(__name__)
JOBS = {}


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/info", methods=["POST"])
def get_info():
    data = request.json or {}
    url  = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    formats_raw = info.get("formats", [])

    # Find best video stream per resolution
    best_video_per_height = {}
    for f in formats_raw:
        vcodec = f.get("vcodec", "none") or "none"
        height = f.get("height")
        if not height or vcodec == "none":
            continue
        tbr  = f.get("tbr") or f.get("vbr") or 0
        prev = best_video_per_height.get(height)
        if prev is None or tbr > (prev.get("tbr") or prev.get("vbr") or 0):
            best_video_per_height[height] = f

    formats  = []
    STANDARD = [2160, 1440, 1080, 720, 480, 360, 240, 144]
    seen_h   = set()

    for height in STANDARD:
        if height in best_video_per_height:
            seen_h.add(height)
            f        = best_video_per_height[height]
            fsize    = f.get("filesize") or f.get("filesize_approx")
            size_str = f"{fsize/1048576:.1f} MB" if fsize else ""
            formats.append({
                "id":     f"bestvideo[height={height}]+bestaudio/best[height<={height}]",
                "ext":    "mp4",
                "kind":   "video",
                "label":  f"{height}p",
                "badge":  "4K" if height >= 2160 else ("HD" if height >= 720 else "SD"),
                "size":   size_str,
                "height": height,
            })

    for height in sorted(best_video_per_height.keys(), reverse=True):
        if height not in seen_h:
            f        = best_video_per_height[height]
            fsize    = f.get("filesize") or f.get("filesize_approx")
            size_str = f"{fsize/1048576:.1f} MB" if fsize else ""
            formats.append({
                "id":     f"bestvideo[height={height}]+bestaudio/best[height<={height}]",
                "ext":    "mp4",
                "kind":   "video",
                "label":  f"{height}p",
                "badge":  "HD" if height >= 720 else "SD",
                "size":   size_str,
                "height": height,
            })

    audio_presets = [
        {"id": "bestaudio/best", "ext": "mp3",  "kind": "audio-preset", "label": "MP3",  "badge": "MP3",  "size": "", "height": None},
        {"id": "bestaudio/best", "ext": "m4a",  "kind": "audio-preset", "label": "M4A",  "badge": "M4A",  "size": "", "height": None},
        {"id": "bestaudio/best", "ext": "opus", "kind": "audio-preset", "label": "Opus", "badge": "OPUS", "size": "", "height": None},
    ]

    return jsonify({
        "title":         info.get("title", "Unknown"),
        "channel":       info.get("channel") or info.get("uploader", "Unknown"),
        "duration":      fmt_duration(info.get("duration", 0)),
        "thumbnail":     info.get("thumbnail", ""),
        "view_count":    fmt_number(info.get("view_count")),
        "like_count":    fmt_number(info.get("like_count")),
        "upload_date":   fmt_date(info.get("upload_date", "")),
        "formats":       formats,
        "audio_presets": audio_presets,
        "download_dir":  str(DEFAULT_DOWNLOAD_DIR),
    })


@app.route("/api/download", methods=["POST"])
def start_download():
    data      = request.json or {}
    url       = data.get("url", "").strip()
    format_id = data.get("format_id", "")
    ext       = data.get("ext", "mp4")
    kind      = data.get("kind", "video")
    out_dir   = data.get("out_dir", str(DEFAULT_DOWNLOAD_DIR))

    if not url:
        return jsonify({"error": "No URL"}), 400

    Path(out_dir).mkdir(parents=True, exist_ok=True)

    job_id       = str(uuid.uuid4())
    JOBS[job_id] = {
        "status":  "starting",
        "pct":     0,
        "pct_str": "0%",
        "speed":   "",
        "eta":     "",
        "file":    "",
        "log":     ["Job started…"],
        "error":   None,
        "out_dir": out_dir,
    }

    def run():
        job = JOBS[job_id]

        def hook(d):
            status = d.get("status")
            if status == "downloading":
                raw = (d.get("_percent_str") or "0%").strip().replace("%", "")
                job["status"]  = "downloading"
                job["pct_str"] = (d.get("_percent_str") or "0%").strip()
                job["speed"]   = (d.get("_speed_str")   or "").strip()
                job["eta"]     = (d.get("_eta_str")      or "").strip()
                job["file"]    = Path(d.get("filename", "")).name
                try:
                    job["pct"] = float(raw)
                except ValueError:
                    pass
            elif status == "finished":
                job["log"].append("Part saved: " + Path(d.get("filename", "")).name)

        # ── yt-dlp options tuned for maximum speed ──────────────────────
        ydl_opts = {
            "outtmpl":            os.path.join(out_dir, "%(title)s.%(ext)s"),
            "progress_hooks":     [hook],
            "quiet":              True,
            "no_warnings":        True,

            # Speed optimisations
            "concurrent_fragment_downloads": 16,   # download 16 fragments at once
            "buffersize":         1024 * 256,       # 256 KB buffer
            "http_chunk_size":    1024 * 1024 * 10, # 10 MB chunks
            "retries":            10,
            "fragment_retries":   10,
            "file_access_retries": 5,

            # Don't throttle
            "ratelimit":          None,

            # Prefer faster CDN
            "geo_bypass":         True,

            # Keep partial files so large downloads can resume on retry
            "continuedl":         True,

            # Use aria2c if available (much faster for large files)
            # "external_downloader": "aria2c",
            # "external_downloader_args": ["-x", "16", "-k", "1M"],
        }

        if kind == "audio-preset":
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [{
                "key":              "FFmpegExtractAudio",
                "preferredcodec":   ext,
                "preferredquality": "192",
            }]
        else:
            ydl_opts["format"]              = format_id
            ydl_opts["merge_output_format"] = "mp4"

        job["log"].append(f"Output folder: {out_dir}")
        job["log"].append("Downloading — please wait…")

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            job["status"]  = "done"
            job["pct"]     = 100
            job["pct_str"] = "100%"
            job["log"].append("✓ Download complete!")
        except Exception as e:
            job["status"] = "error"
            job["error"]  = str(e)
            job["log"].append("✗ Error: " + str(e))

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"job_id": job_id})


@app.route("/api/progress/<job_id>")
def get_progress(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.route("/api/open_folder", methods=["POST"])
def open_folder():
    data = request.json or {}
    path = data.get("path", str(DEFAULT_DOWNLOAD_DIR))
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def fmt_duration(secs):
    if not secs: return "—"
    h, r = divmod(int(secs), 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"

def fmt_number(n):
    if not n: return "—"
    if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
    if n >= 1_000:     return f"{n/1_000:.1f}K"
    return str(n)

def fmt_date(d):
    if not d or len(d) != 8: return "—"
    return f"{d[6:8]}/{d[4:6]}/{d[:4]}"


if __name__ == "__main__":
    port = 5000
    print(f"""
╔══════════════════════════════════════╗
║         YTGrab — Local Downloader   ║
║   Open →  http://localhost:{port}       ║
║   Saving to: {str(DEFAULT_DOWNLOAD_DIR)[:26]}
╚══════════════════════════════════════╝
""")
    threading.Timer(1.2, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True, use_reloader=False)
