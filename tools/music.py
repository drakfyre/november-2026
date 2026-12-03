#!/usr/bin/env python3
"""music.py OUT.wav SECONDS: an original synthwave-ish loop for the reel,
made from scratch with numpy (no samples): warm detuned-saw pads on a
i-VI-III-VII progression in A minor, a plucky arpeggio, soft kick + hats,
a slow fade in and out. 96 BPM."""
import sys, wave
import numpy as np

SR = 44100
out, secs = sys.argv[1], float(sys.argv[2])
n = int(SR * secs)
t = np.arange(n) / SR
BPM = 96.0
beat = 60.0 / BPM
bar = 4 * beat
mix = np.zeros((n, 2))


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def saw(f, tt):
    return 2.0 * ((tt * f) % 1.0) - 1.0


def env(length, a=0.01, r=0.3):
    k = np.arange(length) / SR
    e = np.minimum(1.0, k / a) * np.exp(-k / r)
    return e


# A minor: Am, F, C, G (root midi notes, octave 3)
chords = [(57, [0, 3, 7]), (53, [0, 4, 7]), (48, [0, 4, 7]), (55, [0, 4, 7])]

# pads: one chord per bar, detuned saws through a crude low-pass (moving average)
for b in range(int(secs / bar) + 1):
    root, iv = chords[b % 4]
    s0, s1 = int(b * bar * SR), min(n, int((b + 1) * bar * SR) + int(0.3 * SR))
    if s0 >= n:
        break
    tt = t[s0:s1] - t[s0]
    pad = np.zeros(s1 - s0)
    for i in iv + [12]:
        f = note(root + i)
        pad += saw(f * 0.997, tt) + saw(f * 1.003, tt)
    k = 24
    pad = np.convolve(pad, np.ones(k) / k, mode="same")
    shape = np.minimum(1.0, tt / 0.4) * np.minimum(1.0, (tt[-1] - tt + 1e-3) / 0.3)
    pad *= 0.035 * shape
    mix[s0:s1, 0] += pad
    mix[s0:s1, 1] += np.roll(pad, 200)

# arpeggio: 16th notes over the chord, two octaves up, plucky square
step = beat / 4
pattern = [0, 1, 2, 3, 2, 1, 0, 2]
for k in range(int(secs / step)):
    b = int(k * step / bar)
    root, iv = chords[b % 4]
    tones = iv + [12]
    m = root + 24 + tones[pattern[k % len(pattern)]]
    s0 = int(k * step * SR)
    L = int(0.22 * SR)
    if s0 + L > n:
        break
    tt = np.arange(L) / SR
    sq = np.sign(np.sin(2 * np.pi * note(m) * tt)) * 0.5 + np.sin(2 * np.pi * note(m) * tt) * 0.5
    v = sq * env(L, 0.003, 0.07) * 0.05
    pan = 0.5 + 0.35 * np.sin(k * 0.7)
    mix[s0:s0 + L, 0] += v * (1 - pan)
    mix[s0:s0 + L, 1] += v * pan

# drums: kick on every beat after bar 2, hats on off-beats
for k in range(int(secs / beat)):
    s0 = int(k * beat * SR)
    if k >= 8:
        L = int(0.35 * SR)
        if s0 + L <= n:
            tt = np.arange(L) / SR
            f = 50 + 90 * np.exp(-tt * 30)
            kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.25
            mix[s0:s0 + L] += kick[:, None]
    h0 = s0 + int(beat / 2 * SR)
    L = int(0.05 * SR)
    if k >= 4 and h0 + L <= n:
        rng = np.random.default_rng(k)
        hat = np.diff(rng.standard_normal(L + 1)) * np.exp(-np.arange(L) / SR * 80) * 0.03
        mix[h0:h0 + L, 0] += hat * 0.8
        mix[h0:h0 + L, 1] += hat

# master: fade in/out, soft clip, normalise
fade = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (secs - t) / 2.0)
mix *= fade[:, None]
mix = np.tanh(mix * 1.6)
mix /= max(1e-6, np.abs(mix).max()) / 0.85
pcm = (mix * 32767).astype("<i2")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music", out, secs, "s")
