#!/usr/bin/env python3
"""verdict.py REVIEW [--before OLDER]: merge the critics' JSON files into verdict.md and verdict.json."""
import argparse, json, sys
from pathlib import Path

SEATS = {"hook": ("The stranger with a thumb", 0.25), "muted": ("The viewer without sound", 0.2), "editor": ("The editor", 0.2), "picture": ("The picture critic", 0.2), "truth": ("Sound and truth", 0.15)}
RANK = {"blocker": 0, "major": 1, "minor": 2}


def load(d):
    out = {}
    for k in SEATS:
        f = d / f"{k}.json"
        if not f.exists(): sys.exit(f"missing: {f}. Every seat has to vote.")
        try: c = json.loads(f.read_text(encoding="utf-8")); c["score"] = float(c["score"]); c.setdefault("fixes", [])
        except (ValueError, KeyError, TypeError) as x: sys.exit(f"{f} is not a verdict: {x!r}")
        if not 0 <= c["score"] <= 10: sys.exit(f"{f}: score {c['score']} is not between 0 and 10")
        for x in c["fixes"]:
            if x.get("severity") not in RANK or not isinstance(x.get("at"), (int, float)): sys.exit(f"{f}: a fix needs a severity (blocker, major, minor) and a time: {x}")
        out[k] = c
    return out


def merge(critics):
    """One list: remarks from different critics within 1.5 s of each other are kept together, so agreement comes first."""
    groups = []
    for f in sorted(({**f, "by": k} for k, c in critics.items() for f in c["fixes"]), key=lambda f: f["at"]):
        g = next((g for g in groups if abs(g[0]["at"] - f["at"]) <= 1.5 and f["by"] not in {x["by"] for x in g}), None)
        g.append(f) if g else groups.append([f])
    groups.sort(key=lambda g: (min(RANK[f["severity"]] for f in g) > 0, -len(g), min(RANK[f["severity"]] for f in g), g[0]["at"]))
    return [{"n": i + 1, "at": g[0]["at"], "severity": min((f["severity"] for f in g), key=RANK.get), "critics": [f["by"] for f in g], "remarks": [{k: f.get(k, "") for k in ("by", "what", "do")} for f in g]} for i, g in enumerate(groups)]


def judge(critics, fixes):
    score = round(sum(critics[k]["score"] * w for k, (_, w) in SEATS.items()), 1); low = min(c["score"] for c in critics.values())
    if score < 4 or (critics["hook"]["score"] <= 3 and critics["muted"]["score"] <= 3): return score, "START OVER"
    return score, "SHIP" if score >= 8 and low >= 6 and not any(f["severity"] == "blocker" for f in fixes) else "ONE MORE CUT"


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("review", type=Path); ap.add_argument("--before", type=Path); a = ap.parse_args()
    C = load(a.review); fixes = merge(C); score, verdict = judge(C, fixes)
    old = load(a.before) if a.before else None; was = judge(old, merge(old))[0] if old else None
    s = [c["score"] for c in C.values()]; gap = max(s) - min(s)
    L = [f"# {verdict}: {score} out of 10" + (f" (was {was})" if old else ""), "", "| Critic | " + ("Before | " if old else "") + "Score | In one line |", "|---|" + ("---|" if old else "") + "---|---|"]
    for k, (name, _) in SEATS.items(): L.append(f"| {name} | " + (f"{old[k]['score']:g} | " if old else "") + f"{C[k]['score']:g} | {C[k].get('one_line', '').replace('|', '/')} |")
    if gap >= 3: L += ["", f"The panel disagrees ({min(s):g} to {max(s):g}): read the lowest critic first."]
    prev = [{**p, "by": k} for k, c in C.items() for p in c.get("previous") or []]
    if prev:
        L += ["", "## The older list", ""] + [f"- {p.get('n')}. {p.get('status')} ({p['by']}): {p.get('note', '')}" for p in sorted(prev, key=lambda p: str(p.get("n")).zfill(3))]
    L += ["", "## What to fix, in this order", ""]
    for f in fixes:
        L.append(f"{f['n']}. **{f['at']:g} s, {f['severity']}** ({', '.join(f['critics'])})"); L += [f"   - {r['what']} **Do:** {r['do']}" for r in f["remarks"]]
    md = "\n".join(L) + "\n"
    (a.review / "verdict.md").write_text(md, encoding="utf-8")
    (a.review / "verdict.json").write_text(json.dumps({"verdict": verdict, "score": score, "before": was, "critics": {k: c["score"] for k, c in C.items()}, "fixes": fixes}, indent=1, ensure_ascii=False), encoding="utf-8"); print(md)


if __name__ == "__main__": main()
