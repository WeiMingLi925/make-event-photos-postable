import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image, ImageEnhance


ROOT = Path(__file__).resolve().parents[1]


class AutomaticFaceTests(unittest.TestCase):
    def test_dark_speaker_gets_local_lightening_unless_disabled(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            photo = root / "speaker.png"
            with Image.open(ROOT / "assets" / "author-perspective.jpg") as example:
                # Use one existing speaker detail and give it a reproducible exposure problem.
                crop = example.crop((580, 825, 740, 985))
                ImageEnhance.Brightness(crop).enhance(0.8).save(photo)

            results = []
            for name, flags in (("default", []), ("disabled", ["--no-faces"])):
                completed = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "fix_photos.py"), str(photo),
                     "--output", str(root / name), "--no-straighten", "--keep-color", *flags],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                report = json.loads(completed.stdout)[0]
                with Image.open(report["output"]) as output:
                    results.append((report, np.asarray(output).astype(int)))

        (enabled, brighter), (disabled, baseline) = results
        self.assertEqual(enabled["faces_lightened"], 1)
        self.assertEqual(disabled["faces_lightened"], 0)
        self.assertEqual(enabled["highlight_clipping"][0]["clipped_after_percent"], 0)
        self.assertGreater((brighter - baseline)[48:92, 60:108].mean(), 3)
        np.testing.assert_array_equal(brighter[150:, 150:], baseline[150:, 150:])
