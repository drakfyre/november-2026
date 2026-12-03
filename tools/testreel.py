#!/usr/bin/env python3
"""testreel.py OUT.mp4 TITLE COMMAND LOG SHOT... : a video of a self-test
running. Left: the test's own screenshots, one after another; right: a
terminal where the test's PASS/FAIL lines type in as it goes. Only lines that
contain PASS or FAIL are shown (no paths or machine details reach the video).
"""
import subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30
MONO = "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansMono.ttf"
BOLD = "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
BG, PANEL, PINK, CYAN, GREEN, RED = (18, 8, 31), (10, 4, 20), (255, 140, 210), (130, 230, 255), (120, 255, 160), (255, 110, 110)


def main():
    out, title, cmd, log = sys.argv[1:5]
    shots = sys.argv[5:]
    lines = [l.strip() for l in open(log, errors="replace")
             if ("PASS" in l or "FAIL" in l) and not l.startswith(("WARNING", "ERROR", "   at:"))]
    f_t, f_m, f_s = ImageFont.truetype(BOLD, 30), ImageFont.truetype(MONO, 15), ImageFont.truetype(MONO, 17)
    per_shot = 1.0
    total = per_shot * len(shots) + 1.5
    nframes = int(total * FPS)
    imgs = []
    for s in shots:
        im = Image.open(s).convert("RGB")
        im.thumbnail((760, 560))
        imgs.append(im)
    term_x, term_w = 800, W - 820
    wrap = []
    for l in lines:
        for k, part in enumerate(textwrap.wrap(l, 46) or [""]):
            wrap.append(("  " if k else "") + part)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset",
                            "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    for fi in range(nframes):
        t = fi / FPS
        fr = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(fr)
        d.text((24, 16), title, font=f_t, fill=PINK)
        d.text((24, 56), "$ " + cmd, font=f_s, fill=CYAN)
        k = min(len(imgs) - 1, int(t / per_shot))
        im = imgs[k]
        fr.paste(im, (20 + (760 - im.width) // 2, 100 + (560 - im.height) // 2))
        d.rectangle((term_x, 96, W - 20, H - 24), fill=PANEL, outline=(70, 30, 90))
        shown = int(len(wrap) * min(1.0, t / max(0.1, per_shot * len(shots))))
        vis = wrap[:shown][-30:]
        for j, l in enumerate(vis):
            c = RED if "FAIL" in l else GREEN if "PASS" in l else (200, 200, 220)
            d.text((term_x + 10, 104 + j * 19), l, font=f_m, fill=c)
        if t > per_shot * len(shots):
            npass = sum("PASS" in l for l in lines)
            nfail = sum("FAIL" in l for l in lines)
            msg = "%d PASS, %d FAIL" % (npass, nfail)
            d.text((24, H - 50), msg, font=f_t, fill=GREEN if not nfail else RED)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close()
    enc.wait()
    print(out, "%.1f s" % total, len(lines), "lines")


if __name__ == "__main__":
    main()
