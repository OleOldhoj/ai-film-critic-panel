"""python3 -m unittest: a film made by ffmpeg goes through both scripts."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
S = Path(__file__).resolve().parent.parent / "skills/film-critic-panel/scripts"; sys.path.insert(0, str(S))
import evidence, verdict

def critic(score, *fixes, **k): return {"score": score, "one_line": "x", "fixes": [{"at": a, "severity": s, "what": "w", "do": "d"} for a, s in fixes], **k}

class Panel(unittest.TestCase):
    def test_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); film = d / "f.mp4"       # 2 s moving, 2 s still, 1 s black
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=180x320:d=2:r=30", "-f", "lavfi", "-i", "color=red:s=180x320:d=2:r=30", "-f", "lavfi", "-i", "color=black:s=180x320:d=1:r=30", "-f", "lavfi", "-i", "sine=440:d=5", "-filter_complex", "[0][1][2]concat=n=3[v]", "-map", "[v]", "-map", "3", "-pix_fmt", "yuv420p", str(film)], check=True)
            (d / "w.srt").write_text("1\n00:00:00,500 --> 00:00:01,500\nHello <i>you</i>\n\n2\n00:00:02,000 --> 00:00:03,000\nBye\n")
            subprocess.run([sys.executable, S / "evidence.py", film, d / "r", "--words", d / "w.srt"], check=True, capture_output=True)
            e = json.loads((d / "r/evidence.json").read_text())
            self.assertAlmostEqual(e["seconds"], 5, delta=0.2); self.assertTrue(any(a <= 2.4 and b >= 3.7 for a, b in e["still"]), e["still"]); self.assertTrue(e["black"])
            self.assertEqual([w["text"] for w in e["words"]], ["Hello you", "Bye"]); self.assertLess(e["loudness_lufs"], 0)
            self.assertTrue((d / "r/hook.jpg").stat().st_size and (d / "r/sheet-1.jpg").stat().st_size)
    def test_unreadable_film_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.mp4"; f.write_bytes(b"not a film" * 99)
            r = subprocess.run([sys.executable, evidence.__file__, str(f), d + "/r"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0); self.assertIn("ffprobe cannot read x.mp4", r.stderr); self.assertNotIn("Traceback", r.stderr)

    def test_words_without_full_stops_split_at_pauses(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "w.json"; f.write_text(json.dumps({"words": [{"text": "one", "start": 0, "end": 0.4}, {"text": "two", "start": 0.45, "end": 0.9}, {"text": "three", "start": 1.3, "end": 1.6}]}))
            self.assertEqual([w["text"] for w in evidence.words(f)], ["one two", "three"])
    def test_agreement_first_and_blocker_stops(self):
        C = {k: critic(9) for k in verdict.SEATS}; C["hook"] = critic(9, (1, "major")); C["editor"] = critic(9, (2, "minor"), (20, "major"))
        f = verdict.merge(C); self.assertEqual(f[0]["critics"], ["hook", "editor"]); self.assertEqual(verdict.judge(C, f), (9.0, "SHIP"))
        C["truth"] = critic(9, (30, "blocker")); f = verdict.merge(C); self.assertEqual(f[0]["severity"], "blocker"); self.assertEqual(verdict.judge(C, f)[1], "ONE MORE CUT")
    def test_low_critic_and_bad_film(self):
        C = {k: critic(9) for k in verdict.SEATS}; C["muted"] = critic(5); self.assertEqual(verdict.judge(C, [])[1], "ONE MORE CUT")
        self.assertEqual(verdict.judge({k: critic(3) for k in verdict.SEATS}, [])[1], "START OVER")

if __name__ == "__main__": unittest.main()
