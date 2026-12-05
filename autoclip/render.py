"""Render 9:16 vertical clips with ffmpeg: crop, scale, captions,
optional facecam overlay and hook text. Also concat helpers."""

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


def _esc_filter_path(p: str) -> str:
    return p.replace(os.sep, "/").replace(":", "\\:")


def render_clip(src: str, s: float, e: float, out: str,
                ass_path: str = None, facecam=None, facecam_w: int = 300,
                hook: str = None, font: str = DEFAULT_FONT,
                tmpdir: str = None):
    """Cut segment, center-crop to 9:16, scale to 1080x1920.

    facecam: optional (x, y, w, h) box in SOURCE pixels, overlaid
    scaled to facecam_w px wide at the top-right of the frame.
    hook: optional one-line text burned at top-left.
    """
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

    if facecam:
        fx, fy, fw, fh = facecam
        fcrop = f"crop={fw}:{fh}:{fx}:{fy},scale={facecam_w}:-2"
        filter_complex = (
            "[0:v]split[bg][fcsrc];"
            f"[bg]{vf}[bgout];"
            f"[fcsrc]{fcrop}[fc];"
            "[bgout][fc]overlay=W-w-50:50[v]"
        )
        cmd = (["ffmpeg", "-y", "-ss", str(s), "-to", str(e), "-i", src,
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "0:a?"] + ENCODE_ARGS + [out])
    else:
        cmd = (["ffmpeg", "-y", "-ss", str(s), "-to", str(e), "-i", src,
                "-vf", vf] + ENCODE_ARGS + [out])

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
