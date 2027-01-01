# yt-converter

Web app for converting YouTube links to MP3 or MP4.

## Run

Requires Python 3.9+ and [ffmpeg](https://ffmpeg.org/) on PATH.

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Converted files are saved in `downloads/` and all of them are listed on the page for download.