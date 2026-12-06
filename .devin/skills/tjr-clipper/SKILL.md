---
name: tjr-clipper
description: Clip TJR videos (motivational speeches, podcasts, talking-head content) into vertical 9:16 captioned clips for the TJR clipping campaign. Use when the user asks to clip TJR content or prepare TJR clip submissions.
---

# TJR Clipper

Tool: `autoclip` package (`python -m autoclip`). Requires ffmpeg +
`pip install -r requirements.txt`.

## Campaign rules (TJR)

- Content: TJR's social media — funny moments, memorable quotes,
  reactions. Videos must FEATURE TJR.
- Hashtag `#TJR` REQUIRED in every caption.
- Post only on TikTok, Instagram Reels, YouTube Shorts.
- Audience must be 50%+ US/CA/AU/UK/NZ; stay in niche.
- NO logos of any kind in the video. No collab/repost/engagement manipulation.
- 5,000 views minimum for payout. No negativity/false narratives about TJR.
- Write UNIQUE captions — never copy another clipper's wording.

## Workflow — transcript-first, NOT energy-first

TJR content is talking-head/podcast material: audio energy is uniform,
so `--strategy energy` finds nothing useful (learned the hard way —
it returned a single blob on a 9.5-min speech).

1. Download the video (or use a local file in `sources/`).
2. Dump the transcript:

```bash
python -m autoclip sources/VIDEO.mp4 --transcript transcript.txt \
    --no-captions -n 1 -o /tmp/dummy
```

(or just call `autoclip.captions.transcribe_full(path, out_path=...)`)

3. READ the transcript and hand-pick quote-worthy windows (20-45s).
   Look for: bold claims, confessions, quotable one-liners, emotional
   beats. Write down (start, end) per clip.
4. Render each pick with captions AND the motivation music bed
   (`music/motivation_bed.mp3` — local file, gitignored; regenerate with
   yt-dlp + `-ss 00:01:26` if missing). TJR content is motivation, so
   always pass it as the `--music` bed:

```python
from autoclip.captions import transcribe, make_ass_file
from autoclip.hype import make_hype_riser
from autoclip.render import render_clip, concat_clips
words = transcribe(src, s, e, "small")
make_ass_file(words, s, ass_path)
hype = make_hype_riser(os.path.join(tmp, "hype.wav"))
render_clip(src, s, e, out, ass_path,
            hype=hype, music="music/motivation_bed.mp3")
```

5. For compilations: order clips as cold-open hook -> strongest quote ->
   escalation -> emotional closer. `concat_clips(paths, out)` merges them.

## Cut-boundary rule (important)

Cuts MUST land on sentence boundaries or natural pauses — never mid-
sentence. Use word/segment timestamps from faster-whisper
(`word_timestamps=True`) to find exact sentence ends, then add ~0.3-0.5s
tail. Mid-thought cuts are the #1 reason compilations feel "choppy".

## Facecam

TJR is usually the main subject center-frame — check first with
`python -m autoclip.facecam video.mp4`. If the detected "face" is just
him talking to camera (no bordered overlay), skip --facecam entirely;
the center 9:16 crop keeps him in frame.

## Post-production checklist

- Captions must include `#TJR`.
- Check for logos/branding overlays before posting.
- Write unique post captions per clip.
- Keep compilations under 3 min for Shorts/Reels safety.
