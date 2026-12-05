"""Transcription (faster-whisper) and ASS subtitle generation."""

import os
import re

from .util import run  # noqa: F401  (kept for future audio probes)

_MODEL = None


def _model(model_size: str):
    global _MODEL
    if _MODEL is None:
        from faster_whisper import WhisperModel
        print(f"[*] loading whisper model '{model_size}' "
              "(first run downloads it)")
        _MODEL = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _MODEL


def transcribe(path: str, s: float, e: float, model_size: str = "small",
               words_out: bool = True):
    """Transcribe a time window. Returns list of (start, end, word)."""
    model = _model(model_size)
    segs, _ = model.transcribe(path, clip_timestamps=f"{s},{e}",
                               word_timestamps=True, vad_filter=True)
    words = []
    for seg in segs:
        for w in (seg.words or []):
            words.append((w.start, w.end, w.word))
    return words


def transcribe_full(path: str, model_size: str = "small",
                    out_path: str = None) -> str:
    """Transcribe the whole file to timestamped text.

    Useful for speech-driven content (podcasts, speeches) where clip
    boundaries should be chosen from the transcript, not loudness.
    """
    model = _model(model_size)
    segs, _ = model.transcribe(path, word_timestamps=False,
                               vad_filter=True)
    lines = [f"[{int(sg.start // 60):02d}:{int(sg.start % 60):02d}] "
             f"{sg.text.strip()}" for sg in segs]
    text = "\n".join(lines)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"[*] transcript -> {out_path}")
    return text


def fmt_ass(t: float) -> str:
    """Seconds -> ASS timestamp h:mm:ss.cc"""
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int((t % 1) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def words_to_ass(words, offset: float) -> str:
    """Group words into caption lines -> ASS Dialogue events."""
    if not words:
        return ""
    lines = []
    cur = []
    for st, en, w in words:
        cur.append((st, en, w.strip()))
        if len(cur) >= 4 or re.search(r"[.!?]$", w):
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    events = []
    for line in lines:
        t0 = max(0.0, line[0][0] - offset)
        t1 = line[-1][1] - offset
        text = " ".join(w for _, _, w in line)
        events.append(
            f"Dialogue: 0,{fmt_ass(t0)},{fmt_ass(t1)},Cap,,0,0,0,,{text}")
    return "\n".join(events)


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def make_ass_file(words, offset, path):
    """Write an ASS subtitle file for a clip window."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(ASS_HEADER + words_to_ass(words, offset) + "\n")
