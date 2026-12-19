import os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from virality.pipeline import (title_signals, text_signals, parse_transcript,
                               retention_csv, analyze, clamp)

class TestSignals(unittest.TestCase):
    def test_title_curiosity_and_length(self):
        s = title_signals("Why Nobody Told You This Secret?")
        self.assertTrue(s["curiosity_hits"]); self.assertEqual(s["chars"], 32)
    def test_title_duplication(self):
        s = title_signals("He Lost An Arm", thumb_text="HE LOST AN ARM?!")
        self.assertGreater(s["thumb_duplication"], 0.6)
    def test_text_emotion_arabic(self):
        s = text_signals("تعبت سنين وخوف وفشل وبعدين نجاح؟")
        self.assertGreaterEqual(s["emotion_hits"], 3); self.assertEqual(s["questions"], 1)
    def test_parse_srt(self):
        with tempfile.NamedTemporaryFile("w", suffix=".srt", delete=False) as f:
            f.write("1\n00:00:00,000 --> 00:00:02,000\nStop. Why do you fail?\n\n"
                    "2\n00:00:02,000 --> 00:00:05,000\nBecause fear wins.\n")
            name = f.name
        cues = parse_transcript(name)
        self.assertEqual(len(cues), 2); self.assertEqual(cues[0]["start"], 0.0)
    def test_retention_csv(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("second,pct\n0,100\n1,80\n2,79\n3,50\n"); name = f.name
        r = retention_csv(name)
        self.assertTrue(r["available"]); self.assertEqual(r["biggest_drops"][0]["at"], 2.0)
    def test_clamp(self): self.assertEqual(clamp(150), 100); self.assertEqual(clamp(-5), 0)

class TestScriptMode(unittest.TestCase):
    def test_script_scores_and_gates(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("Stop! Why do you fail every time? Fear wins when you wait. "
                    "You lose 365 days. But hope plus action wins. Which one are you?")
            name = f.name
        r = analyze(name, script=name, title="Why Fear Wins Every Time?")
        self.assertTrue(0 <= r["score"] <= 100)
        self.assertEqual(len(r["dimensions"]), 11)
        self.assertLessEqual(r["viral_probability_interval_pct"][1], 35)
        self.assertIn("verdict", r)
    def test_arabic_garble_veto(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("Why do you fail? Fear wins. Which one are you?"); name = f.name
        r = analyze(name, script=name, arabic_garbled=True)
        self.assertIn("veto", r["verdict"])

    def test_script_mode_no_visual_penalties(self):
        # BEFORE gate: frames do not exist yet, so black-frame/dead-zone
        # penalties must not fire; advice comes from text dimensions.
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("You worked for years and nothing grew? Why? "
                    "Fear made you run from your dream. Which one are you?")
            name = f.name
        r = analyze(name, script=name, title="Years of work, nothing grew?")
        reasons = " ".join(x["reason"] for x in r["penalties"])
        self.assertNotIn("Black", reasons)
        self.assertNotIn("Dead zone", reasons)
        self.assertGreater(r["score"], 40)

class TestCLI(unittest.TestCase):
    def test_cli_script_exit_code(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("Stop! Why? Fear and hope. Which one are you?"); name = f.name
        root = os.path.join(os.path.dirname(__file__), "..")
        p = subprocess.run([sys.executable, "-m", "virality", "analyze",
                            "--script", name, "--title", "Why Fear Wins?"],
                           cwd=root, capture_output=True, text=True)
        self.assertIn("Virality Report", p.stdout)
        self.assertIn(p.returncode, (0, 2, 3))

if __name__ == "__main__":
    unittest.main()
