import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "fix_photos.py"
EXAMPLES = ROOT / "examples"


class SlideVerificationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.photos = shutil.copytree(EXAMPLES / "sample-event", self.root / "photos")
        self.agenda = self.photos / "agenda.txt"
        self.plan = json.loads((EXAMPLES / "event-plan.json").read_text(encoding="utf-8"))
        self.reference = self.plan["wide.jpg"]["reference"]
        self.output = self.root / "output"

    def run_plan(self, expected_exit=0):
        plan = self.root / "plan.json"
        plan.write_text(json.dumps(self.plan), encoding="utf-8")
        run = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.photos), "--event-plan", str(plan),
             "--output", str(self.output), "--crops"],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, expected_exit, run.stderr)
        if expected_exit:
            return run.stderr
        results = json.loads(run.stdout)
        self.assertTrue(all(item["status"] == "saved" for item in results))
        return next(item for item in results if Path(item["file"]).name == "wide.jpg")

    def assert_rejected(self, result):
        self.assertFalse(result["slide_restored"])
        self.assertNotIn("source_edit", result)
        self.assertIn("reference_rejected", result)
        pick_list = (self.output / "picklist.md").read_text(encoding="utf-8")
        self.assertEqual(pick_list.count(result["reference_rejected"]), 5)

    def test_match_with_different_spacing_and_unicode_filename(self):
        text = self.agenda.read_text(encoding="utf-8").replace("10:00 ", "10:00\t  ")
        document = self.photos / "活動議程.txt"
        self.agenda.rename(document)
        document.write_text(text, encoding="utf-8-sig")
        self.reference["text_check"]["document"] = document.name
        result = self.run_plan()
        self.assertTrue(result["slide_restored"])
        self.assertEqual(result["reference_document"], document.name)
        self.assertEqual(result["source_edit"], "same-event slide composite")

    def test_same_title_and_different_time_preserves_the_noncomposite_edit(self):
        original = self.agenda.read_text(encoding="utf-8")
        self.agenda.write_text(original.replace("10:00", "12:30") + "10:00 Another talk\n", encoding="utf-8")
        result = self.run_plan()
        self.assert_rejected(result)
        self.assertNotIn("12:30", json.dumps(result))
        self.output = self.root / "baseline"
        del self.plan["wide.jpg"]["reference"]
        plain = self.run_plan()
        with Image.open(result["output"]) as reviewed, Image.open(plain["output"]) as baseline:
            self.assertEqual(reviewed.size, baseline.size)
            self.assertEqual(reviewed.tobytes(), baseline.tobytes())

    def test_changed_name_in_the_transcript_blocks_replacement(self):
        self.reference["text_check"]["lines"][3] = "10:00 Annual meeting"
        self.assert_rejected(self.run_plan())

    def test_another_photo_under_the_same_name_needs_a_new_review(self):
        photo = self.photos / "closer.jpg"
        # Still the same decodable pixels, so a visual match alone would pass.
        photo.write_bytes(photo.read_bytes() + b"changed")
        result = self.run_plan()
        self.assert_rejected(result)
        self.assertIn("changed", result["reference_rejected"])

    def test_unavailable_document_keeps_the_original_slide(self):
        self.agenda.unlink()
        self.assert_rejected(self.run_plan())

    def test_text_check_rejects_an_outside_document_or_empty_lines(self):
        for field, value in (("document", "../other.txt"), ("document", ".private.txt"),
                             ("document", "C:\\other.txt"), ("lines", []), ("photo_sha256", "x")):
            with self.subTest(field=field, value=value):
                check = self.reference["text_check"]
                original = check[field]
                check[field] = value
                self.assertIn("text_check", self.run_plan(expected_exit=2))
                self.assertFalse(self.output.exists())
                check[field] = original

    def test_document_symlink_cannot_supply_a_match(self):
        outside = self.root / "outside.txt"
        self.agenda.rename(outside)
        try:
            self.agenda.symlink_to(outside)
        except OSError as error:
            self.skipTest(f"symbolic links unavailable: {error}")
        self.assert_rejected(self.run_plan())

    def test_older_plans_cannot_silently_ignore_an_agenda(self):
        del self.reference["text_check"]
        self.assert_rejected(self.run_plan())
        self.agenda.unlink()
        self.output = self.root / "photos-only"
        result = self.run_plan()
        self.assertTrue(result["slide_restored"])
        self.assertIn("reference_warning", result)

    def test_local_change_in_a_sharp_photo_with_the_same_layout(self):
        del self.reference["text_check"]
        self.agenda.unlink()
        photo = self.photos / "closer.jpg"
        with Image.open(photo) as original:
            changed = original.copy()
        # Alter only one time in the photographed agenda.
        draw = ImageDraw.Draw(changed)
        draw.rectangle((151, 325, 216, 350), fill=(167, 175, 205))
        draw.text((153, 324), "12:30", fill=(103, 119, 154), font_size=23)
        changed.save(photo, quality=95)
        result = self.run_plan()
        self.assert_rejected(result)
        self.assertIn("local slide detail", result["reference_rejected"])

    def test_recompressed_matching_photo_is_usable_after_review(self):
        del self.reference["text_check"]
        self.agenda.unlink()
        photo = self.photos / "closer.jpg"
        with Image.open(photo) as original:
            recompressed = original.copy()
        recompressed.save(photo, quality=80)
        result = self.run_plan()
        self.assertTrue(result["slide_restored"])
        self.assertIn("reference_warning", result)


if __name__ == "__main__":
    unittest.main()
