import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from PIL.PngImagePlugin import PngInfo


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fix_photos.py"


class InputSafetyTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.photos = self.root / "photos"
        self.photos.mkdir()
        self.output = self.root / "output"
        self.original = self.photos / "frame.png"
        metadata = PngInfo()
        metadata.add_text("Comment", "temporary test metadata")
        Image.new("RGB", (80, 64), (56, 87, 105)).save(self.original, pnginfo=metadata)

    def run_tool(self, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.photos), "--output", str(self.output),
             "--no-faces", *map(str, options)],
            capture_output=True, text=True, check=False,
        )

    def run_plan(self, contents):
        plan = self.root / "plan.json"
        plan.write_text(contents, encoding="utf-8")
        return self.run_tool("--event-plan", plan)

    def test_preserves_originals_and_existing_outputs(self):
        source = self.original.read_bytes()
        first = self.run_tool()
        self.assertEqual(first.returncode, 0, first.stderr)
        saved = self.output / self.original.name
        with Image.open(saved) as image:
            self.assertNotIn("Comment", image.info)
            self.assertFalse(image.getexif())
        saved.write_bytes(b"existing output")
        second = self.run_tool()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout)[0]["status"], "skipped")
        self.assertEqual(saved.read_bytes(), b"existing output")
        self.assertEqual(self.original.read_bytes(), source)

    @unittest.skipUnless(os.name == "posix", "POSIX permissions only")
    def test_new_outputs_are_owner_only(self):
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.stat().st_mode & 0o077, 0)
        self.assertEqual((self.output / self.original.name).stat().st_mode & 0o077, 0)

    def test_reports_output_path_that_is_not_a_directory(self):
        self.output.write_bytes(b"existing file")
        result = self.run_tool()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("cannot create the output folder", result.stderr)
        self.assertEqual(self.output.read_bytes(), b"existing file")

    def test_rejects_duplicate_plan_keys(self):
        result = self.run_plan('{"frame.png": {"no_faces": true, "no_faces": false}}')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("duplicate JSON key", result.stderr)
        self.assertFalse(self.output.exists())

    def test_rejects_reference_outside_folder(self):
        quad = [10, 10, 90, 10, 90, 90, 10, 90]
        result = self.run_plan(json.dumps({"frame.png": {
            "reference": {"photo": "../outside.png", "quad": quad, "target_quad": quad}
        }}))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("original photo from this folder", result.stderr)
        self.assertFalse(self.output.exists())

    def test_rejects_excessive_regions(self):
        result = self.run_plan(json.dumps({"frame.png": {
            "screen": [[10, 10, 90, 10, 90, 90, 10, 90]] * 33
        }}))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("at most 32", result.stderr)
        self.assertFalse(self.output.exists())

    def test_rejects_plan_symlink(self):
        source = self.root / "real.json"
        source.write_text("{}", encoding="utf-8")
        link = self.root / "plan.json"
        try:
            link.symlink_to(source)
        except OSError as error:
            self.skipTest(f"symbolic links unavailable: {error}")
        result = self.run_tool("--event-plan", link)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("must not be a symbolic link", result.stderr)
        self.assertFalse(self.output.exists())

    def test_rejects_plan_over_size_limit(self):
        path = self.root / "plan.json"
        with path.open("wb") as file:
            file.truncate(1024 * 1024 + 1)
        result = self.run_tool("--event-plan", path)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("up to 1 MiB", result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
