#!/usr/bin/env python3
"""evidence.py FILM OUTDIR [--words FILE]: what the critics may look at. Contact sheets with the time on every frame, and measurements in evidence.json.
Needs ffmpeg and ffprobe. --words: .srt, .vtt, or .json with words: [{text, start, end}]."""
import argparse, json, re, subprocess, sys
from pathlib import Path

COLS, ROWS, STILL = 6, 4, 0.35          # STILL: mean brightness change (0-255) between two frames 0.1 s apart that counts as "nothing moves"


def run(*a):
    p = subprocess.run([str(x) for x in a], capture_output=True, text=True, errors="replace")
    if p.returncode: sys.exit(f"{a[0]} failed: {p.stderr[-400:]}")
    return p.stdout + p.stderr


def seconds(s):
    p = [float(x) for x in s.replace(",", ".").split(":")]
    return round(sum(x * 60 ** i for i, x in enumerate(reversed(p))), 3)


def words(path):
    """[{start, end, text}] from subtitles (one entry per cue) or a word list (split at a full stop or a pause)."""
    if path.suffix == ".json":
        out = []
        for w in json.loads(path.read_text(encoding="utf-8"))["words"]:
            if out and not re.search(r"[.!?]$", out[-1]["text"]) and w["start"] - out[-1]["end"] < 0.25: out[-1]["text"] += " " + w["text"].strip(); out[-1]["end"] = w["end"]
            else: out.append({"start": w["start"], "end": w["end"], "text": w["text"].strip()})
        return out
    cue = re.compile(r"((?:\d+:)?\d+:\d+[.,]\d+)\s*-->\s*((?:\d+:)?\d+:\d+[.,]\d+)[^\n]*\n(.*?)(?=\n\s*\n|\Z)", re.S)
    return [{"start": seconds(a), "end": seconds(b), "text": " ".join(re.sub(r"<[^>]+>", "", t).split())} for a, b, t in cue.findall(path.read_text(encoding="utf-8-sig").replace("\r", ""))]


def stretches(times, step, least):
    """Join samples that follow each other into [from, to], keep those of at least `least` seconds."""
    out = []
    for t in times:
        if out and t - out[-1][1] <= step * 1.5: out[-1][1] = t
        else: out.append([t - step, t])
    return [[round(a, 1), round(b, 1)] for a, b in out if b - a >= least - 1e-6]


def sheets(film, out, name, step, n, cols, length):
    """Read the film once and tile every n frames, step seconds apart, with their times, into name-1.jpg, name-2.jpg... Without a drawtext filter the times are only in evidence.json."""
    for old in out.glob(f"{name}-*.jpg"): old.unlink()
    rows = -(-n // cols)
    stamp = "drawtext=text='%{pts\\:flt}':x=8:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=6,"
    for s in (stamp, ""):
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", str(length), "-i", str(film), "-an", "-vf", f"fps={1 / step},scale='if(gt(iw,ih),480,300)':-2,{s}tile={cols}x{rows}:padding=4", "-fps_mode", "passthrough", "-q:v", "3", str(out / f"{name}-%d.jpg")], capture_output=True, text=True)
        made = len(list(out.glob(f"{name}-*.jpg")))
        if p.returncode == 0 and made: return made, bool(s)
    sys.exit(f"no contact sheet: {p.stderr[-300:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("film", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--words", type=Path)
    a = ap.parse_args()
    if not a.film.is_file(): sys.exit(f"no such film: {a.film}")
    a.out.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(a.film)], capture_output=True, text=True)
    if p.returncode: sys.exit(f"ffprobe cannot read {a.film.name}: {p.stderr.strip().splitlines()[-1] if p.stderr.strip() else 'unknown error'}. If the film plays elsewhere, your ffmpeg was built without its decoder: install a full build.")
    info = json.loads(p.stdout)
    v = next((s for s in info.get("streams", []) if s["codec_type"] == "video"), None)
    if not v: sys.exit("no picture in this file")
    sound = any(s["codec_type"] == "audio" for s in info["streams"]); dur = float(info["format"]["duration"])
    log = run("ffmpeg", "-hide_banner", "-i", a.film, "-an", "-vf", "fps=10,scale=320:-2,format=gray,blackdetect=d=0.2:pix_th=0.06,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-")
    diff = [float(x) for x in re.findall(r"YAVG=([\d.]+)", log)]
    e = {"film": str(a.film.resolve()), "seconds": round(dur, 2), "size": f"{v['width']}x{v['height']}", "sound": sound,
         "still": stretches([round((i + 1) / 10, 1) for i, d in enumerate(diff) if d < STILL], 0.1, 0.6),
         "cuts": [round((i + 1) / 10, 1) for i, d in enumerate(diff) if d > 18 and (i == 0 or diff[i - 1] <= 18)],
         "black": [[float(x), float(y)] for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]}
    if sound:
        log = run("ffmpeg", "-hide_banner", "-i", a.film, "-vn", "-af", "silencedetect=n=-45dB:d=0.7,ebur128=peak=true", "-f", "null", "-"); end = log[log.rfind("Summary:"):]
        num = lambda k: (lambda m: float(m.group(1)) if m else None)(re.search(rf"\b{k}:\s+(-?[\d.]+)", end))
        e |= {"loudness_lufs": num("I"), "loudness_range_lu": num("LRA"), "true_peak_db": num("Peak"), "silences": [[float(x), float(y)] for x, y in re.findall(r"silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)", log)]}
    e["words"] = words(a.words) if a.words else None
    if e["words"]: (a.out / "hook-words.txt").write_text("\n".join(f"{w['start']:g} {w['text']}" for w in e["words"] if w["start"] < 5) + "\n", encoding="utf-8")   # the hook critic must not read on
    per = COLS * ROWS; step = max(0.5, dur / (per * 8))                  # a long film gets fewer frames a second, never more than 8 sheets
    sheets(a.film, a.out, "hook", 0.25, 12, 6, 3); (a.out / "hook-1.jpg").replace(a.out / "hook.jpg")
    n, stamped = sheets(a.film, a.out, "sheet", step, per, COLS, dur)
    e["sheets"] = {"count": n, "seconds_between_frames": round(step, 3), "frames_per_sheet": per, "time_on_frames": stamped}
    (a.out / "evidence.json").write_text(json.dumps(e, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: x for k, x in e.items() if k != "words"}, indent=1))


if __name__ == "__main__": main()
