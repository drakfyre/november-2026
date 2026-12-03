#!/usr/bin/env python3
"""reel.py WORKDIR OUT.mp4 [--sheet]: the November sizzle reel.

Cuts short, terminal-free moments out of Jazzy's own headset recordings
(Oculus/VideoShots), muted (her mic may be in them), crops them to 16:9,
adds a caption, joins them with title cards and test-reel clips, and lays an
original synth track (tools/music.py) under it. --sheet: only render a
start/middle/end contact sheet of every segment (privacy check before use).
"""
import json, os, subprocess, sys

VS = "/storage/emulated/0/Oculus/VideoShots/"
FONT = "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
W, H, FPS = 1280, 720, 30
HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "../docs/media")

# (source, start s, duration s, caption[, "low"]): "low" = take the bottom 16:9 band of a
# square recording (the controller) instead of the centre. Sources without a package
# name are com.example.* apps.
SEG = [
    ("tekkicontroller-20261122-231050", 300, 4.0, "Steel Battalion, recompiled to run on a Quest 3"),
    ("tekkicontroller-20261123-220602", 150, 3.5, "a working VR copy of its 40-button controller"),
    ("tekkicontroller-20261121-093239", 598, 3.5, "every lamp, lever and pedal"),
    ("tekkicontroller-20261123-220602", 28, 3.0, ""),
    ("tekkicontroller-20261123-220602", 102.9, 2.2, "flip the ignition switch...", "low"),
    ("tekkicontroller-20261123-220602", 114.6, 2.6, "...and the controller runs its light test", "low"),
    ("signal9-20261122-164712", 58, 4.0, "Signal 9: Jazzy's story, first scene"),
    ("signal9-20261122-164712", 140, 3.0, ""),
    ("stillwater-20261202-003500", 147, 3.0, "Still Water: ripples round little dragon toes"),
    ("stillwater-20261202-003500", 1640, 3.0, ""),
    ("stillwater-20261202-003500", 1700, 3.0, "...then fly into the sun"),
    ("stillwater-20261202-003500", 2262, 3.0, ""),
    ("fathomreef-20261117-021115", 520, 3.5, "Fathom Reef: built live, from inside the headset"),
    ("fathomreef-20261117-021115", 600, 3.0, ""),
    ("com.oculus.vrshell-20261126-161421", 11.6, 3.5, "Tidepool: an app launcher full of reef fish"),
    ("com.oculus.vrshell-20261126-161421", 28.6, 3.5, "...that swims in passthrough too"),
    ("dragonmech-20261114-125636", 12, 3.5, "Dragon Mech: climb the ladder..."),
    ("dragonmech-20261114-125636", 20.5, 2.5, "...into the cockpit..."),
    ("dragonmech-20261114-125636", 51, 3.5, "...link up and blast"),
]

NSB = 6  # the Steel Battalion / Tekki segments that open the reel


def run(*a):
    subprocess.run(a, check=True)


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")


def cap_filter(text):
    if not text:
        return ""
    return (",drawtext=fontfile=%s:text='%s':fontsize=34:fontcolor=white:borderw=3:"
            "bordercolor=0x2a0a3a:x=(w-text_w)/2:y=h-72" % (FONT, esc(text)))


def src_path(src):
    return VS + ("" if src.startswith("com.") else "com.example.") + src + "-0.mp4"


def crop(band):
    # square 1024 recordings: centre 16:9 band (or the bottom one); 1920x1080 ones: as is
    c = "crop='min(iw,ih*16/9)':'min(ih,iw*9/16)'"
    return c + (":0:'ih-oh'" if band == "low" else "")


def segment(i, src, ss, dur, cap, work, band=""):
    f = src_path(src)
    out = os.path.join(work, "seg%02d.mp4" % i)
    vf = (crop(band) + ",scale=%d:%d,fps=%d,setsar=1"
          ",fade=in:st=0:d=0.25,fade=out:st=%.2f:d=0.25" % (W, H, FPS, dur - 0.25)) + cap_filter(cap)
    run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", f, "-t", str(dur), "-an",
        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out)
    return out


def card(name, lines, dur, work, sub=""):
    out = os.path.join(work, name + ".mp4")
    vf = "fade=in:st=0:d=0.4,fade=out:st=%.2f:d=0.4" % (dur - 0.4)
    y = H // 2 - 40 * len(lines)
    for k, t in enumerate(lines):
        vf += (",drawtext=fontfile=%s:text='%s':fontsize=%d:fontcolor=0xffb3e6:"
               "x=(w-text_w)/2:y=%d" % (FONT, esc(t), 64 if k == 0 else 40, y + k * 80))
    if sub:
        vf += (",drawtext=fontfile=%s:text='%s':fontsize=28:fontcolor=0x9fe8ff:"
               "x=(w-text_w)/2:y=%d" % (FONT, esc(sub), y + len(lines) * 80 + 20))
    run("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
        "gradients=s=%dx%d:c0=0x1a0630:c1=0x0b2a4a:x0=0:y0=0:x1=%d:y1=%d:d=%s:r=%d" % (W, H, W, H, dur, FPS),
        "-vf", vf, "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", out)
    return out


def norm(name, src, dur, work, start=0, speed=1.0, cap=""):
    """an existing clip (test reel) conformed to the reel's format; speed > 1 = faster"""
    out = os.path.join(work, name + ".mp4")
    vf = ("setpts=PTS/%g,scale" % speed + "=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:0x12081f,"
          "fps=%d,setsar=1,fade=in:st=0:d=0.25,fade=out:st=%.2f:d=0.25" % (W, H, W, H, FPS, dur - 0.25)) + cap_filter(cap)
    run("ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", src, "-t", str(dur), "-an", "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out)
    return out


def sheet(work):
    from PIL import Image, ImageDraw
    tiles = []
    for i, (src, ss, dur, cap, *band) in enumerate(SEG):
        for t in (ss + 0.1, ss + dur / 2, ss + dur - 0.1):
            p = os.path.join(work, "chk%02d_%.1f.jpg" % (i, t))
            run("ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src_path(src),
                "-frames:v", "1", "-vf", crop(band[0] if band else "") + ",scale=320:180", p)
            tiles.append((i, p))
    o = Image.new("RGB", (960, 190 * len(SEG)), "black")
    d = ImageDraw.Draw(o)
    for k, (i, p) in enumerate(tiles):
        x, y = (k % 3) * 320, (k // 3) * 190
        o.paste(Image.open(p), (x, y + 10))
        d.text((x + 2, y - 1), "%d %s" % (i, SEG[i][0][:28]), fill="yellow")
    o.save(os.path.join(work, "segments-sheet.jpg"))


def main():
    work, out = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    if "--sheet" in sys.argv:
        sheet(work)
        return
    parts = [card("c0", ["November 2026", "a month of making things"], 3.5, work,
                  "Jazzy the pink dragon + Claude, on a Quest 3 and a flip phone")]
    parts += [segment(i, *s[:4], work, *s[4:]) for i, s in enumerate(SEG[:NSB])]
    if os.path.exists(os.path.join(MEDIA, "tekki-buttons.mp4")):
        parts.append(norm("bt", os.path.join(MEDIA, "tekki-buttons.mp4"), 6.0, work, start=4.5, speed=2.0,
                          cap="every button, pressed for real"))
    parts += [card("c1", ["...and it tests itself"], 2.0, work)]
    for name, f, d in (("t1", "test-tekki.mp4", 5.0), ("t2", "test-stereo.mp4", 4.0)):
        if os.path.exists(os.path.join(MEDIA, f)):
            parts.append(norm(name, os.path.join(MEDIA, f), d, work))
    parts += [segment(i + NSB, *s[:4], work, *s[4:]) for i, s in enumerate(SEG[NSB:])]
    if os.path.exists(os.path.join(MEDIA, "stills-montage.mp4")):
        parts.append(norm("st", os.path.join(MEDIA, "stills-montage.mp4"), 8.0, work))
    nproj = sum(1 for p in json.load(open(os.path.join(MEDIA, "../data/projects.json"))) if p.get("name"))
    parts += [card("c9", ["%d projects" % nproj, "1,000+ commits", "33 days"], 3.5, work,
                   "made with love on Fathom and Origami")]
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % p for p in parts))
    silent = os.path.join(work, "silent.mp4")
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                "csv=p=0", silent], capture_output=True, text=True).stdout)
    wav = os.path.join(work, "music.wav")
    run(sys.executable, "-I", os.path.join(HERE, "music.py"), wav, "%.2f" % dur)
    run("ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
        "-b:a", "128k", "-shortest", "-movflags", "+faststart", out)
    print("reel", out, "%.1f s" % dur)


if __name__ == "__main__":
    main()
