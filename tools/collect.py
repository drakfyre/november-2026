#!/usr/bin/env python3
"""collect.py: per-project, per-day commit counts (Nov 1 - Dec 3 2026) for the
site's calendar + timeline -> docs/data/commits.json. Only commits authored by
the local git identity (git config user.email) (her repos hold co-authored Claude work under it; the
Godot fork's upstream commits are someone else's). Counts and dates only: no
commit messages, emails or paths leave this machine."""
import json, os, subprocess, collections
ROOT = os.path.expanduser("~/ClaudeProjects")
ME = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True, text=True).stdout.strip()
SINCE, UNTIL = "2026-11-01", "2026-12-04"
SKIP = {"november-2026", "apk-backups-2026-12-01", "memory-sky"}
# more repos to leave out, one per line, in an untracked file (kept off the public repo)
_sk = os.path.join(os.path.dirname(__file__), "skip.local")
if os.path.exists(_sk):
    SKIP |= {l.strip() for l in open(_sk) if l.strip()}
out = {}
for d in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, d)
    if d in SKIP or not os.path.isdir(os.path.join(p, ".git")):
        continue
    r = subprocess.run(["git", "-C", p, "log", "--all", "--since", SINCE, "--until", UNTIL,
                        "--author", ME, "--format=%ad", "--date=short"],
                       capture_output=True, text=True)
    days = collections.Counter(r.stdout.split())
    if days:
        out[d] = dict(sorted(days.items()))
json.dump(out, open(os.path.join(os.path.dirname(__file__), "../docs/data/commits.json"), "w"), indent=1)
tot = sum(sum(v.values()) for v in out.values())
print(len(out), "projects,", tot, "commits")
for k, v in sorted(out.items(), key=lambda kv: -sum(kv[1].values())):
    print("%-26s %4d  %s .. %s" % (k, sum(v.values()), min(v), max(v)))
