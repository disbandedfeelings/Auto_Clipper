"""Audio energy analysis: decode to PCM, score per-second RMS loudness."""

import os
import sys
import wave

import numpy as np

from .util import run

SAMPLE_RATE = 16000


def rms_per_second(path: str, outdir: str) -> list[float]:
    """Decode to 16kHz mono wav, return RMS energy per 1-second window."""
    wav = os.path.join(outdir, "audio.wav")
    r = run(["ffmpeg", "-y", "-i", path, "-ac", "1", "-ar", str(SAMPLE_RATE),
             "-f", "wav", wav])
    if r.returncode != 0:
        sys.exit("audio decode failed:\n" + r.stderr[-1000:])
    with wave.open(wav, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    hop = SAMPLE_RATE
    return [
        float(np.sqrt(np.mean(samples[i:i + hop] ** 2)))
        for i in range(0, len(samples) - hop + 1, hop)
    ]


def smooth(vals: list[float], k: int = 3) -> list[float]:
    """Centered moving average with window size k."""
    out = []
    for i in range(len(vals)):
        lo = max(0, i - k // 2)
        hi = min(len(vals), i + k // 2 + 1)
        out.append(sum(vals[lo:hi]) / (hi - lo))
    return out
