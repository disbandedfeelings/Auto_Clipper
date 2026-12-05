"""Small shared helpers: subprocess runner and ffprobe duration."""

import subprocess


def run(cmd, **kw):
    """Run a command, capturing stdout/stderr as text."""
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe_duration(path: str) -> float:
    """Return media duration in seconds via ffprobe."""
    r = run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    return float(r.stdout.strip())


def probe_size(path: str) -> tuple[int, int]:
    """Return (width, height) of the first video stream."""
    r = run(["ffprobe", "-v", "quiet", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0", path])
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)
