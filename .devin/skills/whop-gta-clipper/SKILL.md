---
name: whop-gta-clipper
description: Clip Foltyn GTA 6 YouTube videos into vertical 9:16 captioned clips with facecam overlay and hook text, per the Whop clipping campaign rules. Use when the user asks to clip Foltyn/GTA 6 content, run autoclip, or prepare Whop clip submissions.
---

# Whop GTA Clipper (Foltyn campaign)

Tool: `autoclip` package in the project root. Run as `python -m autoclip`.
Requires: ffmpeg + `pip install -r requirements.txt`.

## Campaign rules (Foltyn GTA Clipper Guide)

- Content: ANY NEW GTA 6 videos on Foltyn's YouTube. NO GTA 5.
- Tag Foltyn on ALL posts, FIRST LINE:
  - IG: @realfoltyn | YT: @FoltynFamily | TT: @klfoltyn
- Min 0.75% engagement to be approved. T1 audience required.
- NO story-share or collab posts. No external logos (Stake, Rainbet, Kalshi...).
  Verify visually — do not assume.
- NO repeating clips, NO low-effort submissions, quality > quantity.
- NO stealing captions — every post caption must be uniquely worded.
  Never copy another clipper's caption or lightly reword it.
- No negativity toward Foltyn.

## Pipeline

```bash
python -m autoclip "https://youtube.com/watch?v=XXX" -n 6 --min 20 --max 45 \
    --model small -o clips_<name> --facecam auto --facecam-w 300 \
    --hooks clips_<name>/hooks.txt --concat compilation.mp4
```

- `--facecam auto` detects the webcam box automatically (YuNet + edge
  projection). Pass `x,y,w,h` to override, or omit for no overlay.
- `--hooks file` = one catchy one-line hook per clip, line i -> clip i.
  Keep each under ~55 chars or it overflows the 1080px frame.
- `--model small` is the sweet spot; `tiny` for speed, `medium` for accuracy.
- `--concat FILE` merges all clips into one compilation mp4.
- Clip selection is per-second RMS energy — gameplay audio has no
  silences, so do NOT use --strategy speech for VODs.
- Output: `clips_<name>/clip_NN_<timestamp>s.mp4`, 1080x1920, h264+aac.

## Facecam notes

Foltyn's setup: webcam overlay top-LEFT of the 16:9 source (~x27-438,
y28-386), re-overlaid top-right of the vertical frame at 300px wide.
Position can change between videos — always run `--facecam auto` or
`python -m autoclip.facecam video.mp4` on each new VOD and sanity-check
the printed box. Detection verifies the box is static across timestamps.

## Post-production checklist

- Watch each clip start-to-finish before posting (campaign requires it).
- Check for external logos, cursing, dead air at clip edges.
- Write a UNIQUE post caption per clip; first line = all three Foltyn tags.
- Save draft captions in `clips_<name>/post_captions.txt`.

## Re-rendering without re-transcribing

Use the Python API directly:

```python
from autoclip.render import render_clip
render_clip(src, s, e, out, ass_path, facecam=(x,y,w,h),
            facecam_w=300, hook="...", tmpdir=tmp)
```
