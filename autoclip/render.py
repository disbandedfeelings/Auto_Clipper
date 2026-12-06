"""Render 9:16 vertical clips with ffmpeg: crop, scale, captions,
optional facecam overlay, hook text, hype stinger and music bed.
Also concat helpers."""

import os
import tempfile

from .util import run

# drawtext needs a font file on most ffmpeg builds. Arial ships with
# Windows; override with the AUTCLIP_FONTFILE env var or --font.
DEFAULT_FONT = r"C\:/Windows/Fonts/arial.ttf"

VF_BASE = ("crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',"
           "scale=1080:1920:force_original_aspect_ratio=decrease,"
           "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black")

ENCODE_ARGS = ["-c:v", "libx264", "-preset", "veryfast",
               "-c:a", "aac", "-b:a", "160k",
               "-movflags", "+faststart", "-shortest"]

HYPE_SECONDS = 2.6   # keep in sync with hype.make_hype_riser default


def _esc_filter_path(p: str) -> str:
    return p.replace(os.sep, "/").replace(":", "\\:")


def render_clip(src: str, s: float, e: float, out: str,
                ass_path: str = None, facecam=None, facecam_w: int = 300,
                hook: str = None, font: str = DEFAULT_FONT,
                tmpdir: str = None,
                hype: str = None, music: str = None,
                hype_vol: float = 0.85, music_vol: float = 0.14):
    """Cut segment, center-crop to 9:16, scale to 1080x1920.

    facecam: optional (x, y, w, h) box in SOURCE pixels, overlaid
    scaled to facecam_w px wide at the top-right of the frame.
    hook: optional one-line text burned at top-left.
    hype: optional path to a hype-riser wav (autoclip.hype.make_hype_riser),
        mixed under the clip start at hype_vol.
    music: optional path to an audio file looped as a quiet bed at music_vol,
        faded in/out across the clip.
    """
    dur = max(0.1, e - s)

    # ---------------- video chain ----------------
    vf = VF_BASE
    if hook:
        hookfile = os.path.join(tmpdir or tempfile.gettempdir(),
                                f"hook_{abs(hash(hook))}.txt")
        with open(hookfile, "w", encoding="utf-8") as f:
            f.write(hook)
        vf += (f",drawtext=fontfile='{font}':"
               f"textfile='{_esc_filter_path(hookfile)}':"
               "fontsize=54:fontcolor=white:borderw=4:bordercolor=black:"
               "x=40:y=50")
    if ass_path and os.path.exists(ass_path):
        vf += f",ass='{_esc_filter_path(ass_path)}'"

    fc = []
    if facecam:
        fc.append("[0:v]split[bg][fcsrc];")
        fx, fy, fw, fh = facecam
        fc.append(f"[bg]{vf}[bgout];")
        fc.append(f"[fcsrc]crop={fw}:{fh}:{fx}:{fy},scale={facecam_w}:-2[fc];")
        fc.append("[bgout][fc]overlay=W-w-50:50[v];")
    else:
        fc.append(f"[0:v]{vf}[v];")

    # ---------------- audio chain ----------------
    # original: gentle fades so cuts don't click, then it feeds the mix
    fade_out_st = max(0.0, dur - 0.08)
    fc.append(f"[0:a]afade=t=in:d=0.08,afade=t=out:st={fade_out_st:.3f}:d=0.08[amain];")

    mix_labels = ["[amain]"]
    inputs = ["-ss", str(s), "-to", str(e), "-i", src]
    idx = 1
    if hype and os.path.exists(hype):
        hfade = max(0.2, HYPE_SECONDS - 0.4)
        fc.append(f"[{idx}:a]volume={hype_vol},"
                  f"afade=t=in:d=0.04,afade=t=out:st={hfade:.2f}:d=0.4[ahype];")
        mix_labels.append("[ahype]")
        inputs += ["-i", hype]
        idx += 1
    if music and os.path.exists(music):
        mfade_in = min(0.6, dur * 0.15)
        mfade_out_st = max(0.0, dur - 1.2)
        fc.append(f"[{idx}:a]volume={music_vol},"
                  f"afade=t=in:d={mfade_in:.2f},"
                  f"afade=t=out:st={mfade_out_st:.3f}:d=1.2[amus];")
        mix_labels.append("[amus]")
        # -stream_loop must precede the -i for this input
        inputs += ["-stream_loop", "-1", "-i", music]
        idx += 1

    if len(mix_labels) > 1:
        ins = "".join(mix_labels)
        fc.append(f"{ins}amix=inputs={len(mix_labels)}:normalize=0:"
                  "duration=first:dropout_transition=0[am];")
        fc.append("[am]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    else:
        fc.append("[amain]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    cmd = (["ffmpeg", "-y"] + inputs +
           ["-filter_complex", "".join(fc).rstrip(";")] +
           ["-map", "[v]", "-map", "[aout]"] + ENCODE_ARGS + [out])

    r = run(cmd)
    if r.returncode != 0:
        print("ffmpeg error:", r.stderr[-1500:])
        return False
    return True


def concat_clips(paths: list[str], out: str) -> bool:
    """Concatenate same-codec clips into one mp4 via the concat demuxer."""
    if len(paths) == 1:
        return paths[0] == out or _copy_one(paths[0], out)
    listfile = os.path.join(tempfile.gettempdir(), "autoclip_concat.txt")
    base = os.path.dirname(os.path.abspath(out))
    with open(listfile, "w", encoding="utf-8") as f:
        for p in paths:
            rel = os.path.relpath(os.path.abspath(p), base)
            f.write(f"file '{rel.replace(os.sep, '/')}'\n")
    r = run(["ffmpeg", "-y", "-v", "warning", "-f", "concat",
             "-safe", "0", "-i", listfile, "-c", "copy", out])
    if r.returncode != 0:
        print("concat failed:", r.stderr[-1500:])
        return False
    return True


def _copy_one(src: str, out: str) -> bool:
    import shutil
    if os.path.abspath(src) == os.path.abspath(out):
        return True
    shutil.copy2(src, out)
    return True
