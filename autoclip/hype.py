"""Hype stinger synthesis: a "build-up" riser that resolves in an impact.

Generates a short WAV (default ~2.6 s) entirely in numpy — rising pitch
sweep, accelerating hat ticks, a noise whoosh and a sub-drop impact —
meant to be mixed under the first seconds of a clip so the edit hits hard.
No samples or downloads required.
"""

import wave

import numpy as np

SR = 44100


def _env_adsr(n, a, d, s, r, total):
    """Simple attack/decay/sustain/release envelope over n samples."""
    env = np.ones(n, dtype=np.float32)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    ns = max(0, n - na - nd - nr)
    if na:
        env[:na] = np.linspace(0, 1, na)
    if nd:
        env[na:na + nd] = np.linspace(1, s, nd)
    if ns:
        env[na + nd:na + nd + ns] = s
    if nr:
        env[-nr:] = np.linspace(s, 0, nr)
    return env


def make_hype_riser(path: str, seconds: float = 2.6) -> str:
    """Write a hype build-up riser to `path` (16-bit mono wav) and return it.

    Structure: riser builds 0 -> ~2.0 s (rising saw stack + noise sweep +
    accelerating ticks), impact hit at ~2.0 s, tail decays to `seconds`.
    """
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)

    IMPACT_T = min(2.0, seconds * 0.78)

    # --- riser pad: harmonics of a sawtooth gliding 110 -> 880 Hz ---------
    u = np.clip(t / IMPACT_T, 0, 1)
    freq = 110.0 * np.exp(np.log(8.0) * u)          # exponential glide
    phase = 2 * np.pi * np.cumsum(freq) / SR
    pad = np.zeros(n, dtype=np.float32)
    for k in range(1, 7):                            # saw-ish stack
        pad += np.sin(phase * k) / k
    pad *= (u ** 2.4) * 0.16
    pad *= _env_adsr(n, 0.05, 0.4, 0.8, 0.5, seconds)
    out += pad

    # --- noise whoosh: white noise through a rising one-pole lowpass -------
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n).astype(np.float32)
    whoosh = np.zeros(n, dtype=np.float32)
    y = 0.0
    for i in range(n):
        fc = 300.0 + 9000.0 * (u[i] ** 1.6)
        a = 1.0 - np.exp(-2 * np.pi * fc / SR)
        y += a * (noise[i] - y)
        whoosh[i] = y
    whoosh *= (u ** 1.8) * 0.35
    whoosh *= _env_adsr(n, 0.08, 0.3, 0.85, 0.45, seconds)
    out += whoosh

    # --- accelerating hat ticks -------------------------------------------
    interval = 0.34
    tt = 0.3
    tick = 0
    while tt < IMPACT_T - 0.05 and tt < seconds:
        i0 = int(tt * SR)
        length = int(0.045 * SR)
        idx = np.arange(length) / SR
        # highpassed blip: square-ish minus its mean -> thin tick
        sq = np.sign(np.sin(2 * np.pi * 6500 * idx))
        env = np.exp(-idx * 90)
        gain = 0.10 + 0.30 * (tt / IMPACT_T) ** 2
        seg = sq * env * gain
        if i0 + length <= n:
            out[i0:i0 + length] += seg
        tt += interval
        interval *= 0.86                                # accelerating
        tick += 1

    # --- impact: sub drop + noise burst + sparkle -------------------------
    i_imp = int(IMPACT_T * SR)
    length = min(n - i_imp, int(0.9 * SR))
    if length > 0:
        idx = np.arange(length) / SR
        # pitch-dropping sine thump
        f0, f1 = 130.0, 36.0
        phase = 2 * np.pi * (f0 * idx + (f1 - f0) / (2 * 0.55) * idx ** 2)
        thump = np.sin(phase) * np.exp(-idx * 7.0) * 0.9
        # noise crash
        crash_n = rng.standard_normal(length).astype(np.float32)
        crash = crash_n * np.exp(-idx * 9.0) * 0.5
        # sparkle: fast high sine shimmer
        sparkle = np.sin(2 * np.pi * (1400 + 2400 * np.exp(-idx * 4)) * idx) * np.exp(-idx * 6) * 0.12
        seg = thump + crash + sparkle
        out[i_imp:i_imp + length] += seg

    # --- master: soft clip + normalize ------------------------------------
    out = np.tanh(out * 1.4) * 0.89
    peak = float(np.max(np.abs(out)))
    if peak > 0:
        out *= 0.89 / peak

    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path
