"""Download videos with yt-dlp (best mp4 <=1080p)."""

import os
import sys

from .util import run


def download(url: str, outdir: str) -> str:
    """Download best mp4 <=1080p with yt-dlp. Returns path."""
    out = os.path.join(outdir, "source.%(ext)s")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
        "--merge-output-format", "mp4",
        "-o", out,
        url,
    ]
    print("[*] downloading:", url)
    r = run(cmd)
    if r.returncode != 0:
        sys.exit("yt-dlp failed:\n" + r.stderr[-2000:])
    # find produced file
    for f in os.listdir(outdir):
        if f.startswith("source."):
            return os.path.join(outdir, f)
    sys.exit("download produced no file")
