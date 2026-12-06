"""Command-line interface: python -m autoclip <input> [options]."""

import argparse
import os
import sys
import tempfile

from .captions import make_ass_file, transcribe, transcribe_full
from .download import download
from .facecam import detect as detect_facecam
from .hype import make_hype_riser
from .render import concat_clips, render_clip
from .scenes import CLIP_MAX, CLIP_MIN, pick_clips


def _parse_facecam(arg):
    """'auto' -> detect; 'x,y,w,h' -> tuple; None -> None."""
    if arg is None:
        return None
    if arg == "auto":
        return "auto"
    box = tuple(int(v) for v in arg.split(","))
    if len(box) != 4:
        sys.exit("--facecam must be 'auto' or x,y,w,h")
    return box


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="autoclip",
        description="Auto clipper: URL/file -> vertical captioned clips")
    ap.add_argument("input", help="video URL or local file path")
    ap.add_argument("-n", "--clips", type=int, default=5,
                    help="number of clips")
    ap.add_argument("--min", type=float, default=CLIP_MIN)
    ap.add_argument("--max", type=float, default=CLIP_MAX)
    ap.add_argument("--strategy", choices=["energy", "speech"],
                    default="energy",
                    help="clip selection strategy (default: energy)")
    ap.add_argument("--model", default="small",
                    help="whisper model size (tiny/base/small/medium)")
    ap.add_argument("--transcript", metavar="FILE", default=None,
                    help="also dump a timestamped transcript of the source")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--facecam", default=None,
                    help="facecam box 'x,y,w,h' in source pixels, or 'auto' "
                         "to detect it")
    ap.add_argument("--facecam-w", type=int, default=300,
                    help="facecam overlay width in px (default 300)")
    ap.add_argument("--hooks", default=None,
                    help="file with one hook line per clip (line i -> clip i)")
    ap.add_argument("--concat", metavar="FILE", default=None,
                    help="also merge all clips into one compilation FILE")
    ap.add_argument("--hype", action="store_true",
                    help="mix a synthesized hype build-up riser + impact "
                         "under the start of every clip")
    ap.add_argument("--hype-vol", type=float, default=0.85,
                    help="hype riser volume (default 0.85)")
    ap.add_argument("--music", metavar="FILE", default=None,
                    help="loop an audio file as a quiet background bed")
    ap.add_argument("--music-vol", type=float, default=0.14,
                    help="music bed volume (default 0.14)")
    ap.add_argument("-o", "--outdir", default="clips")
    args = ap.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="autoclip_")

    if args.input.startswith("http"):
        src = download(args.input, tmp)
    else:
        src = args.input
        if not os.path.exists(src):
            sys.exit(f"file not found: {src}")

    facecam = _parse_facecam(args.facecam)
    if facecam == "auto":
        print("[*] detecting facecam automatically")
        facecam = detect_facecam(src)
        if facecam is None:
            print("[!] auto-detect failed — continuing without facecam")

    if args.transcript:
        transcribe_full(src, args.model, args.transcript)

    hooks = []
    if args.hooks:
        with open(args.hooks, encoding="utf-8") as f:
            hooks = [ln.strip() for ln in f if ln.strip()]

    clips = pick_clips(src, args.clips, args.min, args.max, tmp,
                       strategy=args.strategy)
    if not clips:
        sys.exit("no suitable segments found")
    print(f"[*] rendering {len(clips)} clips")

    hype_wav = None
    if args.hype:
        hype_wav = make_hype_riser(os.path.join(tmp, "hype_riser.wav"))
        print("[*] synthesized hype riser ->", hype_wav)

    outputs = []
    for i, (s, e) in enumerate(clips, 1):
        out = os.path.join(args.outdir, f"clip_{i:02d}_{int(s)}s.mp4")
        ass = None
        if not args.no_captions:
            print(f"[*] clip {i}: transcribing {s:.0f}-{e:.0f}s")
            try:
                words = transcribe(src, s, e, args.model)
                ass = os.path.join(tmp, f"cap_{i}.ass")
                make_ass_file(words, s, ass)
            except Exception as ex:
                print("    transcription failed:", ex)
        print(f"[*] clip {i}: {s:.1f}-{e:.1f}s -> {out}")
        hook = hooks[i - 1] if i - 1 < len(hooks) else None
        if render_clip(src, s, e, out, ass, facecam=facecam,
                       facecam_w=args.facecam_w, hook=hook, tmpdir=tmp,
                       hype=hype_wav, music=args.music,
                       hype_vol=args.hype_vol, music_vol=args.music_vol):
            outputs.append(out)

    if args.concat and outputs:
        concat_path = os.path.join(args.outdir, args.concat)
        if concat_clips(outputs, concat_path):
            print(f"[+] compilation -> {concat_path}")

    print(f"\n[+] done: {len(outputs)} clips in {args.outdir}/")


if __name__ == "__main__":
    main()
