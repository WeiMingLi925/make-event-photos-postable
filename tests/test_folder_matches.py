"""Exercise the public CLI without relying on a platform OCR service."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "sample-event"
PLAN = ROOT / "examples" / "event-plan.json"


def pixels(photo):
    with Image.open(photo) as im:
        return hashlib.sha256(im.tobytes()).hexdigest()


class FolderMatchTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.photos = shutil.copytree(SAMPLE, self.root / "event photos")
        self.wide = self.photos / "wide.jpg"
        self.near = self.photos / "closer.jpg"
        self.doc = self.photos / "agenda.txt"
        self.text = self.doc.read_text(encoding="utf-8")
        self.transcript = self.photos / "slide.transcript.json"
        self.run_id = 0

    def run_batch(self, *args, extra_inputs=()):
        self.run_id += 1
        output = self.root / f"run-{self.run_id}"
        run = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "fix_photos.py"), str(self.photos),
             *map(str, extra_inputs), "--output", str(output), "--no-ocr", "--no-faces", *map(str, args)],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        data = json.loads(run.stdout)
        self.assertTrue(all(item["status"] == "saved" for item in data))
        self.assertNotIn("Hands-on session", run.stdout)
        return next(item for item in data if Path(item["file"]).name == self.wide.name)

    def assert_blocked(self, report):
        self.assertFalse(report["slide_restored"])
        self.assertNotIn("source_edit", report)
        self.assertIn("reference_rejected", report)

    def test_finds_pair_and_document_after_renames_and_keeps_originals(self):
        self.wide = self.wide.rename(self.photos / "IMG_7138.jpg")
        self.near = self.near.rename(self.photos / "會場 2.JPG")
        self.doc = self.doc.rename(self.photos / "上午流程.TXT")
        self.transcript.rename(self.photos / "notes.TRANSCRIPT.json")
        shutil.copyfile(ROOT / "examples/corner-seat.jpg", self.photos / "unrelated.jpg")
        before = {f.name: f.read_bytes() for f in self.photos.iterdir()}
        matched = self.run_batch()
        self.assertEqual(matched["reference_photo"], self.near.name)
        self.assertEqual(matched["reference_documents"], [self.doc.name])
        self.assertEqual(matched["reference_candidate"]["target_sha256"],
                         hashlib.sha256(self.wide.read_bytes()).hexdigest())
        self.assertTrue(matched["text_verified"])
        self.assertTrue(matched["slide_restored"])
        self.assertEqual(matched["source_edit"], "same-event slide composite")
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.photos.iterdir()})
        base = self.run_batch("--no-auto-reference")
        self.assertNotIn("reference_photo", base)
        self.assertNotEqual(pixels(matched["output"]), pixels(base["output"]))
        self.doc.write_text(self.text.replace("10:00", "10:30"), encoding="utf-8")
        blocked = self.run_batch("--crops")
        self.assert_blocked(blocked)
        self.assertEqual(pixels(blocked["output"]), pixels(base["output"]))
        picklist = Path(blocked["output"]).parent / "picklist.md"
        self.assertIn(blocked["reference_rejected"], picklist.read_text(encoding="utf-8"))

    def test_stale_plan_filename_resolves_only_to_matching_document(self):
        self.doc = self.doc.rename(self.photos / "renamed agenda.txt")
        matched = self.run_batch("--event-plan", PLAN)
        self.assertTrue(matched["slide_restored"])
        self.assertEqual(matched["reference_document"], self.doc.name)
        self.doc.write_text(self.text.replace("10:00", "10:30"), encoding="utf-8")
        self.assert_blocked(self.run_batch("--event-plan", PLAN))

    def test_renamed_agenda_does_not_enable_visual_only_legacy_plan(self):
        self.doc.rename(self.photos / "revised.TXT")
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        del plan["wide.jpg"]["reference"]["text_check"]
        legacy = self.root / "legacy.json"
        legacy.write_text(json.dumps(plan), encoding="utf-8")
        self.assert_blocked(self.run_batch("--event-plan", legacy))

    def test_conflicting_second_copy_blocks_both_modes_even_when_named_copy_matches(self):
        second = self.photos / "z-final.md"
        second.write_text(self.text, encoding="utf-8")
        self.assertTrue(self.run_batch()["slide_restored"])
        second.write_text(self.text.replace("10:00", "10:30"), encoding="utf-8")
        for flags in [(), ("--event-plan", PLAN)]:
            with self.subTest(flags=flags):
                self.assert_blocked(self.run_batch(*flags))

    def test_document_alone_cannot_supply_its_own_transcript(self):
        self.transcript.unlink()
        candidate = self.run_batch()
        self.assert_blocked(candidate)
        self.assertEqual(candidate["reference_candidate"]["photo_sha256"],
                         hashlib.sha256(self.near.read_bytes()).hexdigest())
        self.assertNotIn("text_verified", candidate)

    def test_single_matching_line_or_partial_transcript_cannot_hide_a_conflict(self):
        data = json.loads(self.transcript.read_text(encoding="utf-8"))
        self.doc.write_text(self.text.replace("10:00", "10:30"), encoding="utf-8")
        for count in (1, 2):
            with self.subTest(lines=count):
                self.transcript.write_text(json.dumps(dict(data, lines=data["lines"][:count])))
                self.assert_blocked(self.run_batch())

    def test_extra_contradictory_row_is_not_ignored(self):
        self.doc.write_text(self.text + "10:30 Hands-on session\n", encoding="utf-8")
        self.assert_blocked(self.run_batch())

    def test_source_hash_and_document_are_both_required(self):
        original = self.near.read_bytes()
        self.near.write_bytes(original + b"new metadata")
        self.assert_blocked(self.run_batch())
        self.near.write_bytes(original)
        self.doc.unlink()
        self.assert_blocked(self.run_batch())

    def test_real_csv_cells_keep_time_and_title_on_one_line(self):
        self.doc = self.doc.rename(self.photos / "Schedule.CSV")
        self.doc.write_text('Workshop agenda,\n09:00,"Doors open"\n09:30,Welcome remarks\n'
                            '10:00,Hands-on session\n11:15,Audience Q&A\n', encoding="utf-8-sig")
        self.assertTrue(self.run_batch()["slide_restored"])

    def test_multiple_possible_closeups_need_review(self):
        other = self.photos / "another.jpg"
        other.write_bytes(self.near.read_bytes() + b"second file")
        result = self.run_batch()
        self.assert_blocked(result)
        self.assertCountEqual(result["reference_candidates"], [self.near.name, other.name])

    def test_no_matching_photo_no_replacement(self):
        shutil.copyfile(ROOT / "examples/corner-seat.jpg", self.near)
        result = self.run_batch()
        self.assertFalse(result["slide_restored"])
        self.assertNotIn("reference_candidate", result)

    def test_non_text_deck_and_invalid_or_oversized_files_require_review(self):
        for filename, content in [("schedule.pdf", b"%PDF"), ("schedule.txt", b"\xff"),
                                  ("schedule.txt", b"x" * (1024 * 1024 + 1)),
                                  ("broken.transcript.json", b'{"lines":[],"lines":[]}')]:
            with self.subTest(name=filename):
                other = self.photos / filename
                other.write_bytes(content)
                self.assert_blocked(self.run_batch())
                other.unlink()

    def test_unrelated_hidden_files_and_subfolders_are_not_scanned(self):
        (self.photos / ".notes.txt").write_text("private")
        (self.photos / ".private.jpg").write_bytes(b"invalid image")
        (self.photos / "other").mkdir()
        (self.photos / "other" / "agenda.txt").write_text("another event")
        self.assertTrue(self.run_batch()["slide_restored"])

    def test_private_file_never_becomes_evidence(self):
        private = self.photos / "personal-passwords.txt"
        private.write_text("do not publish")
        report = self.run_batch()
        self.assert_blocked(report)
        self.assertNotIn(private.name, json.dumps(report))
        self.assertNotIn("do not publish", json.dumps(report))

    def test_folder_scan_limits_block_blending_instead_of_dropping_documents(self):
        for index in range(32):
            (self.photos / f"schedule{index}.txt").write_text(self.text, encoding="utf-8")
        self.assert_blocked(self.run_batch())

    def test_never_matches_across_directories(self):
        second = self.root / "another-event"
        second.mkdir()
        self.near.rename(second / self.near.name)
        result = self.run_batch(extra_inputs=(second,))
        self.assertFalse(result["slide_restored"])
        self.assertNotIn("reference_candidate", result)

    def test_untrusted_document_link_cannot_satisfy_a_check(self):
        outside = self.doc.rename(self.root / "external.txt")
        try:
            (self.photos / "renamed.md").symlink_to(outside)
        except OSError as error:
            self.skipTest(str(error))
        self.assert_blocked(self.run_batch())


if __name__ == "__main__":
    unittest.main()
