"""Exercise both the saved comparison photos and the browser-to-Python handoff."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageChops, ImageStat


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "docs" / "demo"
SOURCE = ROOT / "examples"
NODE = shutil.which("node")


class BrowserDemoTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)

    def run_tool(self, inputs, name, *settings):
        out = self.work / name
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "fix_photos.py"), str(inputs),
             "--output", str(out), *map(str, settings)],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report and all(row["status"] == "saved" for row in report))
        return out, {Path(row["file"]).name: row for row in report}

    def compare_export(self, generated, published, crop=None):
        # Compare decoded pixels rather than the timestamped ICC profile.
        # Use the projected area for the slide so a swapped example cannot pass.
        with Image.open(generated) as result, Image.open(DEMO / published) as expected:
            self.assertEqual(result.size, expected.size)
            self.assertFalse(expected.getexif())
            delta = ImageChops.difference(result.convert("RGB"), expected.convert("RGB"))
            if crop:
                delta = delta.crop(crop)
            self.assertLess(max(ImageStat.Stat(delta).mean), 1.0, published)

    def test_match_and_conflict_are_real_exports(self):
        inputs = shutil.copytree(SOURCE / "sample-event", self.work / "event")
        for name in ("wide.jpg", "closer.jpg"):
            self.assertEqual((inputs / name).read_bytes(), (DEMO / name).read_bytes())
        settings = ["--event-plan", SOURCE / "event-plan.json"]
        screen = (405, 160, 605, 260)
        out, data = self.run_tool(inputs, "match", *settings)
        self.assertTrue(data["wide.jpg"]["slide_restored"])
        self.compare_export(out / "wide.jpg", "restored.jpg", screen)
        agenda = inputs / "agenda.txt"
        text = agenda.read_text(encoding="utf-8").replace("10:00", "10:30")
        agenda.write_text(text, encoding="utf-8")
        other, data = self.run_tool(inputs, "conflict", *settings)
        self.assertFalse(data["wide.jpg"]["slide_restored"])
        self.assertTrue(data["wide.jpg"]["reference_rejected"])
        self.compare_export(other / "wide.jpg", "skipped.jpg", screen)

    def test_partial_corner_correction_is_a_real_export(self):
        original = SOURCE / "corner-seat.jpg"
        self.assertEqual(original.read_bytes(), (DEMO / original.name).read_bytes())
        out, data = self.run_tool(original, "stage", "--keep-color", "--no-faces",
                                  "--perspective", 57.6, 44, 89, 36.6, 89.6, 48.6, 57.9, 52.8,
                                  "--perspective-strength", .5)
        self.assertTrue(data[original.name]["perspective_corrected"])
        self.compare_export(out / original.name, "levelled.jpg")

    @unittest.skipUnless(NODE, "Node.js is optional for the browser handoff test")
    def test_browser_plan_is_accepted_and_agrees_on_face_limit(self):
        inputs = self.work / "photos"
        inputs.mkdir()
        name = "corner-seat.jpg"
        shutil.copyfile(SOURCE / name, inputs / name)
        js = """
            const tool = require('./docs/demo/projection.js');
            const corners = [[57.6,44],[89,36.6],[89.6,48.6],[57.9,52.8]];
            const face = [[32,64],[40,78]];
            const result = tool.correction(960,640,corners,.5,face);
            console.log(JSON.stringify({
                plan: tool.plan('corner-seat.jpg',corners,.5,face),
                amount: result.amount, gap: result.gap
            }));
        """
        browser = json.loads(subprocess.check_output(
            [NODE, "-e", js], cwd=ROOT, text=True, timeout=15))
        plan = self.work / "event-plan.json"
        plan.write_text(browser["plan"], encoding="utf-8")
        _, data = self.run_tool(inputs, "protected", "--event-plan", plan)
        self.assertAlmostEqual(data[name]["perspective_strength_applied"], browser["amount"], places=4)
        self.assertAlmostEqual(data[name]["face_stretch_percent"], browser["gap"] * 100, places=2)
