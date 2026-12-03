#!/usr/bin/env python3
"""montage.py OUT.mp4 IMG...: quick stills montage for the reel (0.8 s each,
slow zoom, letterboxed on the reel's purple)."""
import subprocess, sys
from PIL import Image
W, H, FPS, PER = 1280, 720, 30, 0.8
out, imgs = sys.argv[1], [Image.open(p).convert("RGB") for p in sys.argv[2:]]
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                        "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
n = int(PER * FPS)
for im in imgs:
    for f in range(n):
        z = 1.0 + 0.06 * f / n
        s = min(W / im.width, H / im.height) * z
        r = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
        fr = Image.new("RGB", (W, H), (18, 8, 31))
        fr.paste(r, ((W - r.width) // 2, (H - r.height) // 2))
        enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
