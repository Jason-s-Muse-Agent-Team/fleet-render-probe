import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("GEMINI_API_KEY", None)
import runner
from brain import gemini_free as brain

class RunnerTest(unittest.TestCase):
    def run_one(self, task):
        d = tempfile.mkdtemp()
        return runner.run_task(task, Path(d)/"out", Path(d)/"state.json"), Path(d)
    def test_hold_no_key_gate_12(self):
        r, d = self.run_one(dict(id="t1", nonce="n-123", prompt="say hi"))
        self.assertEqual(r["brain_status"], "HOLD"); self.assertEqual(r["status"], "hold")
        self.assertEqual(r["gate"]["passed"], 12, r["gate"]["defects"])
        self.assertIn("n-123", (d/"out/output.txt").read_text())
    def test_video_refused(self):
        r, _ = self.run_one(dict(id="t2", nonce="n-v", prompt="make video", kind="video"))
        self.assertEqual(r["brain_status"], "HOLD"); self.assertFalse(r["video_generated"])
        self.assertEqual(r["gate"]["passed"], 12, r["gate"]["defects"])
    def test_brain_ok_mocked(self):
        orig = brain.generate
        brain.generate = lambda p, model="gemini-helium", kind="text": "brain reply"
        try:
            r, _ = self.run_one(dict(id="t3", nonce="n-ok", prompt="hi"))
        finally: brain.generate = orig
        self.assertEqual((r["brain_status"], r["status"]), ("OK", "done"))
        self.assertEqual(r["gate"]["passed"], 12, r["gate"]["defects"])
    def test_sha_tamper_fails_gate(self):
        r, d = self.run_one(dict(id="t4", nonce="n-s", prompt="hi"))
        (d/"out/output.txt").write_text("tampered")
        g = runner.evaluate_gate(r, d/"out", d/"state.json")
        self.assertIn("5_sha256_matches", g["defects"]); self.assertLess(g["passed"], 12)
    def test_watchdog_and_brain_preflight(self):
        self.assertTrue(runner.watchdog("/nonexistent/q.json", "/nonexistent/s.json")["ok"])
        with self.assertRaises(brain.Hold): brain.preflight(kind="video")
        with self.assertRaises(brain.Hold): brain.preflight(model="gemini-4-carbon")
        with self.assertRaises(brain.Hold): brain.preflight()  # no key
    def test_cli_nonce(self):
        d = tempfile.mkdtemp()
        rc = runner.main(["--nonce","cli-1","--prompt","hi","--out",d+"/out","--state",d+"/state.json"])
        self.assertEqual(rc, 0)
        r = json.loads((Path(d)/"out/task-cli-1/result.json").read_text())
        self.assertEqual(r["nonce"], "cli-1"); self.assertEqual(r["gate"]["passed"], 12)

if __name__ == "__main__": unittest.main()
