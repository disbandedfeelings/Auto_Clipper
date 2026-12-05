"""Clip selection: find high-energy windows in a video.

Two strategies:
  - energy: score 1s RMS loudness, pick top non-overlapping windows
    (good for music/action-heavy content)
  - speech: ffmpeg silencedetect segments (kept for quiet talking-head
    material where energy is uniform)
"""

import os
import re

from .audio import rms_per_second, smooth
from .util import probe_duration, run

CLIP_MIN = 20.0      # seconds
CLIP_MAX = 45.0
TOP_DB = -35.0       # silencedetect threshold
MERGE_GAP = 8.0      # merge speech segments closer than this
ENERGY_PERCENTILE = 0.65  # consider top ~35% energy seconds "hot"


def speech_segments(path: str) -> list[tuple[float, float]]:
    """Return merged speech/active segments via silencedetect."""
    r = run(["ffmpeg", "-i", path, "-af",
             f"silencedetect=noise={TOP_DB}dB:d=0.5", "-f", "null", "-"])
    log = r.stderr
    duration = probe_duration(path)
    starts = [float(m.group(1)) for m in re.finditer(r"silence_start: ([\d.]+)", log)]
    ends = [float(m.group(1)) for m in re.finditer(r"silence_end: ([\d.]+)", log)]
    events = sorted([(s, "s") for s in starts] + [(e, "e") for e in ends])
    segs = []
    prev_end = 0.0
    in_sil = False
    for t, kind in events:
        if kind == "s":
            if not in_sil:
                segs.append((prev_end, t))
                in_sil = True
        elif in_sil:
            in_sil = False
            prev_end = t
    if not in_sil:
        segs.append((prev_end, duration))
    merged = []
    for s, e in segs:
        if e - s < 0.5:
            continue
        if merged and s - merged[-1][1] < MERGE_GAP:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    return merged


def pick_clips_energy(path: str, n: int, min_len: float, max_len: float,
                      tmpdir: str) -> list[tuple[float, float]]:
    """Score 1s RMS energy, find high-energy regions, cut clip windows."""
    dur = probe_duration(path)
    rms = rms_per_second(path, tmpdir)
    if not rms:
        return [(0.0, min(dur, max_len))]
    sm = smooth(rms, 5)
    ranked = sorted(sm)
    thresh = ranked[int(len(ranked) * ENERGY_PERCENTILE)]

    # contiguous above-threshold regions
    regions = []
    i = 0
    while i < len(sm):
        if sm[i] >= thresh:
            j = i
            while j < len(sm) and sm[j] >= thresh * 0.6:
                j += 1
            regions.append((i, j))
            i = j
        else:
            i += 1

    # score regions, expand each to a clip window
    cands = []
    for s, e in regions:
        length = min(max_len, e - s)
        if length < min_len:
            # too short: expand symmetrically around region center
            mid = (s + e) / 2
            length = min_len
            ws = max(0.0, mid - length / 2)
        else:
            # center window on the region's peak second
            peak = s + max(range(e - s), key=lambda k: sm[s + k])
            ws = max(float(s), min(peak - length / 2, float(e) - length))
        we = ws + length
        if we > dur:
            we = dur
            ws = max(0.0, we - length)
        if we - ws < min_len * 0.5:
            continue
        score = sum(sm[int(ws):int(min(we, len(sm)))]) / max(1, int(we - ws))
        cands.append((score, ws, we))

    cands.sort(key=lambda c: -c[0])
    chosen = []
    for score, s, e in cands:
        if all(e < cs - 1 or s > ce + 1 for _, cs, ce in chosen):
            chosen.append((score, s, e))
        if len(chosen) >= n:
            break
    print(f"[*] duration {dur:.0f}s, {len(regions)} hot regions -> "
          f"{len(chosen)} clips")
    return [(s, e) for _, s, e in chosen]


def pick_clips(path: str, n: int, min_len: float = CLIP_MIN,
               max_len: float = CLIP_MAX, tmpdir: str = None,
               strategy: str = "energy") -> list[tuple[float, float]]:
    """Dispatch to the requested clip-selection strategy."""
    tmpdir = tmpdir or os.getcwd()
    if strategy == "speech":
        return speech_segments(path)[:n]
    return pick_clips_energy(path, n, min_len, max_len, tmpdir)
