"""Read the evidence for a same-folder slide replacement, without guessing a filename."""

import csv
import io
import json
from itertools import zip_longest
import os
from pathlib import Path
import re
import stat
from unicodedata import normalize


MAX_PLAN_BYTES = 1024 * 1024
MAX_DOCUMENTS = 32
MAX_TOTAL_BYTES = 4 * MAX_PLAN_BYTES
TEXT_TYPES = {".txt", ".md", ".csv", ".tsv"}
REVIEW_TYPES = {".doc", ".docx", ".key", ".pdf", ".ppt", ".pptx", ".rtf", ".xlsx", ".xls", ".odt", ".odp"}
TRANSCRIPT_SUFFIX = ".transcript.json"
SENSITIVE_NAME = re.compile(
    r"(?:^|[^a-z])(?:passwords?|secrets?|credentials?|tokens?|private[-_ ]?keys?|api[-_ ]?keys?)(?:[^a-z]|$)"
    r"|密碼|金鑰|密钥", re.IGNORECASE,
)


class ReferenceMismatch(ValueError):
    """Insufficient evidence to replace a projection. Other adjustments may continue."""


def open_regular_file(path, flags):
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    return os.open(path, flags, 0o600)


def unique_plan_object(pairs):
    settings = {}
    for name, value in pairs:
        if name in settings:
            raise ValueError("duplicate JSON key")
        settings[name] = value
    return settings


def validate_text_check(check, *, transcript=False):
    keys = {"lines", "photo_sha256"}
    allowed = keys if transcript else keys | {"document"}
    if not isinstance(check, dict) or not keys <= check.keys() <= allowed:
        raise ValueError("reference.text_check requires lines and photo_sha256")
    if "document" in check:
        name = check["document"]
        if (not isinstance(name, str) or name.startswith(".") or Path(name).suffix.lower() not in TEXT_TYPES
                or any(char in name for char in ("/", "\\", ":", "\x00"))):
            raise ValueError("text_check.document must be a plain text filename in the event folder")
    lines = check["lines"]
    if (not isinstance(lines, list) or not lines
            or any(not isinstance(line, str) or not line.strip() or len(line.splitlines()) != 1
                   for line in lines)):
        raise ValueError("text_check.lines must contain complete, nonempty slide lines")
    if not isinstance(check["photo_sha256"], str) or not re.fullmatch("[0-9a-f]{64}", check["photo_sha256"]):
        raise ValueError("text_check.photo_sha256 must be the lowercase SHA-256 of the reference photo")


def normalized(line):
    return " ".join(normalize("NFC", line).split())


def read_text(path):
    if path.is_symlink() or not path.is_file():
        raise ReferenceMismatch("a document is not a regular file in the event folder")
    with open(path, "rb", opener=open_regular_file) as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ReferenceMismatch("a document is not a regular file")
        data = source.read(MAX_PLAN_BYTES + 1)
    if len(data) > MAX_PLAN_BYTES:
        raise ReferenceMismatch("a document exceeds 1 MiB")
    if b"\x00" in data:
        raise ReferenceMismatch("expected a UTF-8 text document")
    return data.decode("utf-8-sig"), len(data)


def document_rows(text, suffix):
    if suffix in {".csv", ".tsv"}:
        delimiter = "," if suffix == ".csv" else "\t"
        for row in csv.reader(io.StringIO(text), delimiter=delimiter, strict=True):
            yield normalized(" ".join(row))
    else:
        for line in text.splitlines():
            yield normalized(line)


class EventFiles:
    """One directory per batch. A transcript must come from the photo, never the agenda."""

    def __init__(self, folder):
        self.documents = []
        self.transcripts = []
        self.review = []
        self.problem = None
        try:
            total = 0
            for path in folder.iterdir():
                if path.name.startswith("."):
                    continue
                suffix = path.suffix.lower()
                transcript = path.name.lower().endswith(TRANSCRIPT_SUFFIX)
                if suffix not in TEXT_TYPES | REVIEW_TYPES and not transcript:
                    continue
                if SENSITIVE_NAME.search(path.name):
                    self.problem = "separate private files from event documents before matching"
                    break
                if transcript:
                    self.transcripts.append(path)
                elif suffix in TEXT_TYPES:
                    self.documents.append(path)
                elif suffix in REVIEW_TYPES:
                    self.review.append(path)
                if len(self.documents) + len(self.transcripts) + len(self.review) > MAX_DOCUMENTS:
                    self.problem = "over 32 documents or transcripts; split the event into smaller folders"
                    break
                if transcript or suffix in TEXT_TYPES:
                    info = path.lstat()
                    if not stat.S_ISREG(info.st_mode):
                        self.problem = "a document is not a regular file"
                        break
                    total += info.st_size
                    if total > MAX_TOTAL_BYTES:
                        self.problem = "event text exceeds 4 MiB; split the event into smaller folders"
                        break
        except OSError:
            self.problem = "cannot inventory the event folder"
        self.documents.sort()
        self.transcripts.sort()
        self.review.sort()

    def _texts(self, paths):
        total = 0
        for path in paths:
            try:
                text, size = read_text(path)
            except (OSError, UnicodeError) as error:
                raise ReferenceMismatch("cannot read a UTF-8 event document") from error
            total += size
            if total > MAX_TOTAL_BYTES:
                raise ReferenceMismatch("event text exceeds 4 MiB; split the event into smaller folders")
            yield path, text

    def transcript(self, digest):
        """Locate the independent transcript by photo content, even after a rename."""
        found = None
        for path, text in self._texts(self.transcripts):
            try:
                entry = json.loads(text, object_pairs_hook=unique_plan_object)
                validate_text_check(entry, transcript=True)
            except (ValueError, RecursionError) as error:
                raise ReferenceMismatch("invalid photo transcript; review the event folder") from error
            if entry["photo_sha256"] == digest:
                if found is not None:
                    raise ReferenceMismatch("multiple transcripts for one photo; review them first")
                found = (entry, path.name)
        return found

    def preflight(self, report):
        if self.documents:
            report["reference_documents"] = [path.name for path in self.documents]
        if self.review:
            report["documents_for_review"] = [path.name for path in self.review]
        if self.problem:
            raise ReferenceMismatch(self.problem)
        if self.review:
            raise ReferenceMismatch("review the source documents and use UTF-8 extracts in a separate folder")

    def verify(self, check, report):
        """A renamed or second agenda cannot be bypassed by naming a more convenient file."""
        if not self.documents:
            raise ReferenceMismatch("no text document available to check the slide")
        if check is None:
            raise ReferenceMismatch("event documents require an independent photo transcript or reference.text_check")
        names = report["reference_documents"]
        requested = check.get("document")
        if requested and requested not in names and len(names) > 1:
            raise ReferenceMismatch("named document missing; more than one possible replacement")
        report["reference_document"] = requested if requested in names else names[0]
        lines = [normalized(line) for line in check["lines"]]
        automatic = "reference_candidate" in report
        if automatic and len(set(lines)) < 2:
            raise ReferenceMismatch("automatic verification needs at least two distinct lines")
        for index, (path, text) in enumerate(self._texts(self.documents), 1):
            # Require complete rows in order, all in the same document. Do not pool fragments.
            rows = (row for row in document_rows(text, path.suffix.lower()) if row)
            try:
                if automatic:
                    # Partial OCR must not hide a conflicting agenda entry further down.
                    for number, (line, row) in enumerate(zip_longest(lines, rows), 1):
                        if line != row:
                            raise ReferenceMismatch(f"slide line {number} conflicts with event document {index}")
                else:
                    # A reviewed plan can select a subset of a longer conference program.
                    for number, line in enumerate(lines, 1):
                        if line not in rows:
                            raise ReferenceMismatch(
                                f"slide line {number} conflicts with or is missing from event document {index}")
                    for _ in rows:
                        pass  # Validate trailing CSV records too.
            except csv.Error as error:
                raise ReferenceMismatch("invalid delimited event document") from error
        report["text_verified"] = True
