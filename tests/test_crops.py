import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT = SCRIPTS / "fix_photos.py"
sys.path.insert(0, str(SCRIPTS))
import fix_photos  # noqa: E402

NAMES = ["press_3x2", "portrait_4x5", "square_1x1", "link_1.91x1"]


class CropWindowTests(unittest.TestCase):
    def test_centered_crop_uses_the_largest_window(self):
        box, focus_fits, keep = fix_photos.crop_window(3000, 2000, 1.0)
        self.assertEqual(box, (500, 0, 2500, 2000))
        self.assertTrue(focus_fits)
        self.assertIsNone(keep)

    def test_focus_stays_whole_with_a_margin_in_every_shape(self):
        focus = (60, 40, 90, 80)
        for _, ratio, _, _ in fix_photos.CROPS:
            left, top, right, bottom = fix_photos.crop_window(3000, 2000, ratio, focus)[0]
            self.assertLess(left, 1800)
            self.assertGreater(right, 2700)
            self.assertLess(top, 800)
            self.assertGreater(bottom, 1600)
            self.assertAlmostEqual((right - left) / (bottom - top), ratio, delta=0.01)
            self.assertTrue(0 <= left < right <= 3000 and 0 <= top < bottom <= 2000)

    def test_keep_is_included_only_while_people_fill_half_the_frame(self):
        focus, sign = (40, 50, 60, 90), (40, 25, 60, 30)
        box, _, kept = fix_photos.crop_window(2000, 3000, 4 / 5, focus, sign)
        self.assertTrue(kept)
        self.assertLessEqual(box[1], 750)
        box, _, kept = fix_photos.crop_window(2000, 3000, 1.91, (40, 70, 60, 90), sign)
        self.assertFalse(kept)
        self.assertGreater(box[1], 900)

    def test_focus_too_wide_for_the_shape_is_reported(self):
        _, focus_fits, _ = fix_photos.crop_window(3000, 2000, 4 / 5, (5, 30, 95, 70))
        self.assertFalse(focus_fits)


class CropOutputTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.photos = self.root / "photos"
        self.photos.mkdir()
        Image.new("RGB", (2400, 1600), (70, 90, 110)).save(self.photos / "stage.jpg")
        self.output = self.root / "output"

    def run_tool(self, *options, target=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(target or self.photos / "stage.jpg"), "--output", str(self.output),
             "--no-faces", *map(str, options)],
            capture_output=True, text=True, check=False,
        )

    def test_crops_and_pick_list_are_saved_with_fixed_names_and_sizes(self):
        completed = self.run_tool("--crop-focus", 30, 30, 70, 90)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(completed.stdout)[0]
        self.assertEqual([crop["name"] for crop in report["crops"]], NAMES)
        self.assertIn("marked regions", report["rotation_reason"])
        sizes = {}
        for crop in report["crops"]:
            self.assertEqual(crop["status"], "saved")
            self.assertNotIn("warnings", crop)
            with Image.open(crop["file"]) as image:
                sizes[crop["name"]] = image.size
                self.assertEqual(list(image.size), crop["size"])
        self.assertEqual(sizes["portrait_4x5"], (1080, 1350))
        self.assertEqual(sizes["square_1x1"], (1080, 1080))
        self.assertEqual(sizes["link_1.91x1"], (1200, 628))
        self.assertAlmostEqual(sizes["press_3x2"][0] / sizes["press_3x2"][1], 1.5, delta=0.01)
        pick_list = (self.output / "picklist.md").read_text(encoding="utf-8")
        for name in NAMES:
            self.assertIn(f"crops/stage_{name}.jpg", pick_list)

    def test_crops_without_focus_warn_and_small_photos_are_not_enlarged(self):
        Image.new("RGB", (600, 400), (70, 90, 110)).save(self.photos / "small.png")
        completed = self.run_tool("--crops", target=self.photos / "small.png")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        crops = {crop["name"]: crop for crop in json.loads(completed.stdout)[0]["crops"]}
        self.assertEqual(crops["square_1x1"]["size"], [400, 400])
        self.assertIn("no crop_focus", " ".join(crops["square_1x1"]["warnings"]))
        self.assertIn("enlargement", " ".join(crops["square_1x1"]["warnings"]))

    def test_event_plan_sets_focus_per_photo_and_plain_runs_stay_unchanged(self):
        plan = self.root / "plan.json"
        plan.write_text(json.dumps({"stage.jpg": {"crop_focus": [30, 30, 70, 90], "crop_keep": [35, 5, 65, 12]}}),
                        encoding="utf-8")
        completed = self.run_tool("--event-plan", plan, target=self.photos)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(completed.stdout)[0]
        self.assertTrue(all("keep_included" in crop for crop in report["crops"]))

        self.output = self.root / "plain"
        report = json.loads(self.run_tool().stdout)[0]
        self.assertNotIn("crops", report)
        self.assertFalse((self.output / "crops").exists())
        self.assertFalse((self.output / "picklist.md").exists())

    def test_invalid_crop_options_are_rejected(self):
        for options in (("--crop-keep", 10, 10, 20, 20),
                        ("--crop-focus", 60, 10, 20, 20),
                        ("--crop-focus", 30, 30, 70, 90, "--perspective", 10, 10, 90, 12, 90, 80, 10, 82)):
            completed = self.run_tool(*options)
            self.assertEqual(completed.returncode, 2, options)
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
