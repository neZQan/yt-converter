import os
import re
import threading
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from yt_dlp import YoutubeDL

BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

YOUTUBE_RE = re.compile(
    r"^https?://(www\.|m\.|music\.)?(youtube\.com|youtu\.be)/", re.IGNORECASE
)
FORMATS = {"mp3", "mp4"}

app = Flask(__name__)
jobs = {}
jobs_lock = threading.Lock()


def build_options(fmt, job_id):
    opts = {
        "outtmpl": str(DOWNLOAD_DIR / f"%(title).150B [{job_id}].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": False,
    }
    if fmt == "mp3":
        opts.update(
            format="bestaudio/best",
            postprocessors=[
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        )
    else:
        opts.update(
            format="bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            merge_output_format="mp4",
        )
    return opts


def run_job(job_id, url, fmt):
    try:
        with YoutubeDL(build_options(fmt, job_id)) as ydl:
            ydl.extract_info(url, download=True)
        matches = [p for p in DOWNLOAD_DIR.glob(f"*[[]{job_id}[]].{fmt}")]
        if not matches:
            raise RuntimeError("ไม่พบไฟล์ที่แปลงแล้ว")
        with jobs_lock:
            jobs[job_id].update(status="done", filename=matches[0].name)
    except Exception as exc:  # noqa: BLE001
        with jobs_lock:
            jobs[job_id].update(status="error", error=str(exc)[:300])


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/convert")
def convert():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    fmt = (data.get("format") or "").lower()
    if not YOUTUBE_RE.match(url):
        return jsonify(error="กรุณาใส่ลิงก์ YouTube ที่ถูกต้อง"), 400
    if fmt not in FORMATS:
        return jsonify(error="รูปแบบไฟล์ไม่รองรับ"), 400
    job_id = uuid.uuid4().hex[:8]
    with jobs_lock:
        jobs[job_id] = {"status": "running"}
    threading.Thread(target=run_job, args=(job_id, url, fmt), daemon=True).start()
    return jsonify(job_id=job_id)


@app.get("/api/status/<job_id>")
def status(job_id):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        return jsonify(error="ไม่พบงาน"), 404
    return jsonify(job)


@app.get("/api/files")
def files():
    items = sorted(
        (p for p in DOWNLOAD_DIR.iterdir() if p.suffix in {".mp3", ".mp4"}),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return jsonify(
        [
            {"name": p.name, "size": p.stat().st_size, "type": p.suffix[1:]}
            for p in items
        ]
    )


@app.get("/download/<path:filename>")
def download(filename):
    return send_from_directory(DOWNLOAD_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
