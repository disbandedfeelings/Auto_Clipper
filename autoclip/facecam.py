"""Facecam detection: locate a streamer's webcam overlay box.

Method: YuNet face detection finds the static facecam face (same
position across many timestamps), then edge-projection finds the
overlay rectangle borders. Verified against Foltyn and TJR VODs.
"""

import os
import sys
import urllib.request

import cv2
import numpy as np

from .util import probe_size

YUNET_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/"
             "face_detection_yunet/face_detection_yunet_2023mar.onnx")
MODEL_NAME = "face_detection_yunet_2023mar.onnx"


def model_path(cache_dir: str = None) -> str:
    """Return path to the YuNet onnx, downloading it on first use."""
    cache_dir = cache_dir or os.path.join(
        os.path.expanduser("~"), ".cache", "autoclip")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, MODEL_NAME)
    if not os.path.exists(path):
        print(f"[*] downloading face detector -> {path}")
        urllib.request.urlretrieve(YUNET_URL, path)
    return path


def _face_dets(det, fr):
    h, w = fr.shape[:2]
    det.setInputSize((w, h))
    _, dets = det.detect(fr)
    return dets if dets is not None else []


def detect(src: str, n_samples: int = 10,
           model: str = None) -> tuple[int, int, int, int] | None:
    """Return facecam box (x, y, w, h) in source pixels, or None."""
    model = model or model_path()
    det = cv2.FaceDetectorYN.create(model, "", (320, 320), 0.6)

    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        sys.exit(f"cannot open video: {src}")
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    length_s = total / fps

    face_hits = []
    for i in range(n_samples):
        t = length_s * (i + 0.5) / n_samples
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        for d in _face_dets(det, fr):
            x, y, bw, bh = d[:4]
            face_hits.append((t, float(x), float(y), float(bw), float(bh)))
    cap.release()

    if not face_hits:
        print("[!] no faces detected", file=sys.stderr)
        return None

    # The facecam face recurs at the same pixel position; gameplay faces
    # move or appear once. Bucket detections by rounded center and keep
    # the bucket seen at the most timestamps.
    from collections import defaultdict
    buckets = defaultdict(list)
    for t, x, y, bw, bh in face_hits:
        key = (round((x + bw / 2) / 40), round((y + bh / 2) / 40))
        buckets[key].append((t, x, y, bw, bh))
    _, hits = max(buckets.items(), key=lambda kv: len(kv[1]))
    if len(hits) < max(3, n_samples // 3):
        print(f"[!] facecam candidate only seen {len(hits)}/{n_samples} "
              "times — verify manually", file=sys.stderr)

    xs = [h[1] for h in hits]
    ys = [h[2] for h in hits]
    ws = [h[3] for h in hits]
    hs = [h[4] for h in hits]
    fx1 = int(np.median(xs))
    fy1 = int(np.median(ys))
    fx2 = int(np.median([x + w for x, w in zip(xs, ws)]))
    fy2 = int(np.median([y + h for y, h in zip(ys, hs)]))
    print(f"[#] facecam face ~ x{fx1}-{fx2} y{fy1}-{fy2} "
          f"(seen {len(hits)}/{n_samples})", file=sys.stderr)

    # Edge-projection for the overlay rectangle on a frame containing
    # the face: vertical borders = columns where many rows show a strong
    # horizontal gradient; horizontal borders likewise.
    t_med = sorted(h[0] for h in hits)[len(hits) // 2]
    cap = cv2.VideoCapture(src)
    cap.set(cv2.CAP_PROP_POS_MSEC, t_med * 1000)
    ok, fr = cap.read()
    cap.release()
    if not ok:
        return None

    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    H, W = g.shape

    pad_y = int((fy2 - fy1) * 1.2)
    sub = g[max(0, fy1 - pad_y):min(H, fy2 + pad_y), :]
    gx = np.abs(np.diff(sub, axis=1))
    cs = (gx > 30).mean(axis=0)
    cols = [c for c in range(W - 1) if cs[c] > 0.5
            and fx1 - 300 <= c <= fx2 + 300]
    left = min(cols) if cols else fx1 - 60
    right = max(cols) if cols else fx2 + 60

    sub2 = g[:, left:right + 1]
    gy = np.abs(np.diff(sub2, axis=0))
    rs = (gy > 30).mean(axis=1)
    pad_x = 250
    rows = [r for r in range(H - 1) if rs[r] > 0.5
            and fy1 - pad_x <= r <= fy2 + pad_x]
    top = min(rows) if rows else max(0, fy1 - 60)
    bot = max(rows) if rows else min(H, fy2 + 60)

    box = (left, top, right - left + 1, bot - top + 1)
    print(f"[#] overlay box: x{left} y{top} w{box[2]} h{box[3]}",
          file=sys.stderr)
    return box


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else sys.exit(
        "usage: python -m autoclip.facecam <video>")
    box = detect(src)
    if box:
        print(f"{box[0]},{box[1]},{box[2]},{box[3]}")


if __name__ == "__main__":
    main()
