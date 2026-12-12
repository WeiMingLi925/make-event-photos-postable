import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image, ImageDraw


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fix_photos.py"
SUBJECT = ("--subject", 25, 25, 75, 75)


class SubjectAndReportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def run_tool(self, image, *options):
        photo = self.root / "frame.png"
        image.save(photo)
        output = self.root / f"output-{len(list(self.root.iterdir()))}"
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), str(photo), "--output", str(output), "--no-faces",
             *map(str, options)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(completed.stdout)[0]
        return report, np.asarray(Image.open(report["output"]).convert("RGB")).astype(int)

    def stage_frame(self, skin):
        """A dark stage with a subject patch whose brightness ramps left to right."""
        frame = np.full((200, 200, 3), (30, 12, 14), np.uint8)
        ramp = np.linspace(0.55, 1.0, 100)[None, :, None]
        frame[50:150, 50:150] = np.clip(np.asarray(skin) * ramp, 0, 255).astype(np.uint8)
        return Image.fromarray(frame)

    def test_subject_lift_under_red_light_does_not_add_clipping(self):
        report, fixed = self.run_tool(self.stage_frame((262, 120, 105)), "--keep-color", *SUBJECT)
        entry = report["highlight_clipping"][0]
        self.assertEqual(entry["region"], "subject")
        self.assertGreater(entry["clipped_before_percent"], 0)
        self.assertLessEqual(entry["clipped_after_percent"], entry["clipped_before_percent"] + 1)
        self.assertNotIn("highlight_warning", report)
        self.assertGreater(report["subject_cast_eased"], 0)
        center = fixed[95:105, 140:148].mean(axis=(0, 1))
        self.assertLess(center[0] - center[1], 250 - 114)

    def test_subject_lift_still_brightens_a_dark_neutral_subject(self):
        image = self.stage_frame((120, 100, 90))
        before = np.asarray(image).astype(int)[80:120, 80:120].mean()
        report, fixed = self.run_tool(image, "--keep-color", "--shadow-lift", 0, *SUBJECT)
        plain, base = self.run_tool(image, "--keep-color", "--shadow-lift", 0, "--no-straighten")
        self.assertGreater(fixed[80:120, 80:120].mean(), base[80:120, 80:120].mean() + 2)
        self.assertGreater(fixed[80:120, 80:120].mean(), before)
        self.assertNotIn("subject_cast_eased", report)
        self.assertNotIn("highlight_clipping", plain)

    def test_report_explains_why_a_photo_was_not_rotated(self):
        flat = Image.new("RGB", (400, 300), (90, 90, 90))
        report, _ = self.run_tool(flat)
        self.assertEqual(report["rotation_degrees"], 0)
        self.assertIn("no long straight lines", report["rotation_reason"])

        report, _ = self.run_tool(flat, "--no-straighten")
        self.assertIn("turned off", report["rotation_reason"])

        report, _ = self.run_tool(flat, *SUBJECT)
        self.assertIn("marked regions", report["rotation_reason"])

        level = flat.copy()
        draw = ImageDraw.Draw(level)
        for row in (40, 110, 180, 250):
            draw.line((20, row, 380, row), fill=(240, 240, 240), width=3)
        report, _ = self.run_tool(level)
        self.assertEqual(report["rotation_degrees"], 0)
        self.assertIn("already level", report["rotation_reason"])

    def test_report_names_the_reason_when_a_tilt_is_corrected(self):
        tilted = Image.new("RGB", (800, 600), (90, 90, 90))
        draw = ImageDraw.Draw(tilted)
        for row in (80, 220, 360, 500):
            draw.line((40, row, 760, row + 20), fill=(240, 240, 240), width=4)
        report, _ = self.run_tool(tilted)
        self.assertAlmostEqual(abs(report["rotation_degrees"]), 1.59, delta=0.3)
        self.assertIn("straightened", report["rotation_reason"])


if __name__ == "__main__":
    unittest.main()
