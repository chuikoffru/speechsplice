import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from speechsplice import detect, render


class Tests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "speechsplice", *args],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_examples(self):
        for name, kinds in [("filler", ["filler", "pause"]), ("stretch", ["stretch"])]:
            src = f"examples/{name}-before.wav"
            with tempfile.TemporaryDirectory() as d:
                dst = Path(d) / "demo.wav"
                result = self.cli(src, "--pauses", "-o", dst)
                self.assertEqual(result.returncode, 0, result.stderr)
                info = json.loads(result.stdout)
                self.assertEqual([e["kind"] for e in info["edits"]], kinds)
                self.assertEqual(sf.info(dst).frames, info["frames"] - info["removed"])
                self.assertLess(
                    abs(
                        info["removed"] / 16000 - (1.368 if name == "filler" else 0.493)
                    ),
                    0.02,
                )
                original = dst.read_bytes()
                self.assertNotEqual(self.cli(src, "-o", dst).returncode, 0)
                self.assertEqual(original, dst.read_bytes())

    def test_protection(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "words.json"
            path.write_text("[[0.7,1.4]]")
            info = json.loads(
                self.cli("examples/filler-before.wav", "--protect", path).stdout
            )
            self.assertEqual(info["removed"], 0)

    def test_quiet(self):
        for n in (20, 8000):
            self.assertEqual(detect(np.zeros((n, 2)), 16000), [])

    def test_stereo(self):
        x, r = sf.read("examples/stretch-before.wav")
        a = np.column_stack([x, x * 0.5]).repeat(3, axis=0)
        edits = detect(a, r * 3)
        self.assertEqual(len(edits), 1)
        b = render(a, edits)
        np.testing.assert_allclose(b[:, 0], 2 * b[:, 1])
