---
name: autoclip-pipeline
description: General-purpose usage of the autoclip package — download videos, pick clips by audio energy or transcript, render vertical 9:16 captioned clips with optional facecam/hook overlays, and merge compilations. Use for any clipping task not covered by a campaign-specific skill.
---

# autoclip pipeline (generic)

Package: `autoclip/` in the project root. CLI: `python -m autoclip`.
Deps: `pip install -r requirements.txt` + ffmpeg on PATH.

## Quick start

```bash
# URL or local file -> N vertical captioned clips
python -m autoclip "https://youtube.com/watch?v=XXX" -n 6 \
    --min 20 --max 45 --model small -o clips_out

# With auto facecam + hook lines + compilation
python -m autoclip video.mp4 -n 5 --facecam auto --facecam-w 300 \
    --hooks hooks.txt --concat compilation.mp4 -o clips_out

# Speech/podcast content: dump transcript first, pick quotes by hand
python -m autoclip video.mp4 --transcript transcript.txt --model small
```

## Module map

| Module | Purpose |
|---|---|
| `autoclip.download` | yt-dlp download, best mp4 <=1080p |
| `autoclip.audio` | decode to 16kHz PCM, per-second RMS energy |
| `autoclip.scenes` | `pick_clips` — energy or speech strategies |
| `autoclip.captions` | faster-whisper transcription, ASS subtitles |
| `autoclip.render` | `render_clip` (9:16 + captions + facecam + hook), `concat_clips` |
| `autoclip.facecam` | YuNet face detection + edge-projection overlay box |
| `autoclip.cli` | argparse entry (`python -m autoclip`) |

## Choosing a clip strategy

- **energy** (default): per-second RMS loudness -> hot regions. Best for
  gameplay, music, action — anything with dynamic audio.
- **speech**: ffmpeg silencedetect segments. Rarely useful alone; prefer
  transcript-first for talk content.
- **transcript-first** (recommended for speeches/podcasts): run
  `transcribe_full()`, read it, hand-pick (start,end) windows, render each
  with `render_clip()`. Quality >> auto-picks for quotes.

## Facecam workflow

1. `python -m autoclip.facecam video.mp4` -> prints `x,y,w,h`.
2. Verify the face fills the box and the box is static across the video.
3. Pass to `--facecam x,y,w,h` or `--facecam auto`.
4. Skip entirely when the subject is center-frame main content — the
   center 9:16 crop already keeps them.

## Cut-quality rules

- End cuts on sentence boundaries or pauses, never mid-thought. Use
  word-level whisper timestamps (`word_timestamps=True`) to find them.
- Leave ~0.3-0.5s tail after the last word; trim leading silence.
- For compilations: cold-open hook -> escalation -> emotional closer.

## Whisper models

`tiny` fastest/roughest, `base` ok, `small` default sweet spot,
`medium` best accuracy (slow on CPU). Model downloads once to HF cache.
