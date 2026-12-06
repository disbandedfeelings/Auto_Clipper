# Auto_Clipper

Turn long videos — stream VODs, podcasts, speeches, YouTube videos — into
vertical **9:16 captioned clips** ready for TikTok, Instagram Reels and
YouTube Shorts.

![facecam clip sample](assets/sample_facecam.png)
![captioned clip sample](assets/sample_captions.png)

## Features

- **URL or file input** — paste a YouTube/Twitch link (yt-dlp) or a local mp4
- **Smart clip picking** — per-second audio-energy scoring finds the hottest
  windows automatically; a transcript-first workflow is included for
  speech-driven content
- **Burned captions** — faster-whisper transcription rendered as styled
  subtitles, no editing software needed
- **Facecam overlay** — automatic webcam detection (YuNet face detection +
  edge-projection border finding) and re-positioning into the vertical frame
- **Hook text** — optional one-line title burned at the top of each clip
- **Hype build-up** — `--hype` synthesizes a riser + impact stinger
  (rising pitch sweep, accelerating hats, noise whoosh, hit) mixed under
  the start of every clip; no audio assets needed
- **Music bed** — `--music file.mp3` loops any audio file quietly under
  the clip with fades
- **Polished audio** — fade in/out, amix, and loudnorm to -14 LUFS so
  every clip hits the same volume
- **Compilations** — merge clips into a single video with one command
- **Campaign skills** — `.devin/skills/` ships ready-made workflows for
  clipping-campaign rules (Foltyn GTA, TJR, generic)

## Install

```bash
git clone https://github.com/disbandedfeelings/Auto_Clipper.git
cd Auto_Clipper
pip install -r requirements.txt
```

You also need **ffmpeg** on your PATH
([gyan.dev builds](https://www.gyan.dev/ffmpeg/builds/) on Windows,
`apt install ffmpeg` / `brew install ffmpeg` elsewhere).

## Usage

```bash
# basic: 5 clips, 20-45s each, small whisper model
python -m autoclip "https://youtube.com/watch?v=XXXX" -n 5 -o clips_out

# full package: auto facecam + hook lines + compilation
python -m autoclip video.mp4 -n 6 --facecam auto --facecam-w 300 \
    --hooks hooks.txt --concat compilation.mp4 -o clips_out

# speech content: dump a transcript and hand-pick quote windows
python -m autoclip podcast.mp4 --transcript transcript.txt --model small
```

### Options

| Flag | Default | Description |
|---|---|---|
| `-n, --clips` | 5 | number of clips to produce |
| `--min / --max` | 20 / 45 | clip length bounds in seconds |
| `--strategy` | energy | `energy` (loudness peaks) or `speech` (silence segments) |
| `--model` | small | whisper size: tiny, base, small, medium |
| `--facecam` | — | `x,y,w,h` source box, or `auto` to detect |
| `--facecam-w` | 300 | facecam overlay width in px |
| `--hooks` | — | file with one hook line per clip |
| `--concat` | — | merge all clips into one mp4 |
| `--hype` | off | mix a synthesized hype riser + impact under clip starts |
| `--hype-vol` | 0.85 | hype riser volume |
| `--music` | — | loop an audio file as a quiet background bed |
| `--music-vol` | 0.14 | music bed volume |
| `--transcript` | — | dump timestamped transcript of the source |
| `--no-captions` | off | skip transcription/burned subs |
| `-o, --outdir` | clips | output directory |

`python autoclip.py ...` still works (compat shim).

## How clip picking works

1. **Download** — yt-dlp grabs the best mp4 ≤1080p.
2. **Score** — audio is decoded to 16kHz PCM; RMS energy is computed per
   second and smoothed. Seconds above the 65th percentile are "hot".
3. **Window** — contiguous hot regions become candidate clips sized
   `min..max`, centered on each region's peak second; top N non-overlapping
   windows win.
4. **Caption** — faster-whisper transcribes each window; words are grouped
   into ~4-word lines and burned via ASS subtitles.
5. **Render** — ffmpeg center-crops to 9:16, scales to 1080×1920, applies
   captions, facecam overlay and hook text, mixes the original audio with
   an optional hype riser and music bed, loudness-normalizes to -14 LUFS,
   encodes h264+aac.

For speech/podcast content, energy picking finds nothing — dump the
transcript (`--transcript`), read it, and render hand-picked windows via
the Python API (`autoclip.captions.transcribe`, `autoclip.render.render_clip`).
See `.devin/skills/tjr-clipper/SKILL.md` for that workflow.

## Facecam detection

```bash
python -m autoclip.facecam video.mp4
# -> [#] facecam face ~ x871-1025 y240-431 (seen 6/10)
# -> [#] overlay box: x811 y180 w275 h312
# 811,180,275,312
```

The detector samples 10 timestamps, clusters YuNet face detections by
position (the webcam face is static; gameplay faces move), then finds the
overlay rectangle via edge projections. The model onnx auto-downloads to
`~/.cache/autoclip` on first run.

## Project layout

```
autoclip/
  __init__.py      package root + version
  __main__.py      python -m autoclip entry
  cli.py           argparse CLI
  download.py      yt-dlp wrapper
  audio.py         PCM decode + RMS energy
  scenes.py        clip selection (energy / speech)
  captions.py      whisper transcription + ASS subtitles
  render.py        ffmpeg render + audio mix + concat
  hype.py          synthesized hype riser (numpy -> wav)
  facecam.py       webcam overlay detection
.devin/skills/     agent skills (campaign workflows + generic pipeline)
assets/            README sample images
```

## Skills

`.devin/skills/` contains reusable agent skills:

- `autoclip-pipeline` — generic usage of every module
- `whop-gta-clipper` — Foltyn GTA 6 Whop campaign workflow
- `tjr-clipper` — TJR campaign workflow (transcript-first)

## License

MIT — see [LICENSE](LICENSE).
