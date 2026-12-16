"""Tests for pdfs.py (stdlib only): python3 -m unittest -v, or `just test`."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

import pdfs

BUILT = date(2026, 12, 30)


class PdfLockTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name in pdfs.tracked():
            self.write(name, f"v1 of {name}")
        pdfs.stamp(self.root, BUILT)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.root / name).write_text(text)

    def test_fresh_build_passes(self):
        self.assertEqual(pdfs.check(self.root), [])

    def test_source_edited_without_rebuild_fails(self):
        self.write("index.html", "v2")
        self.assertEqual(pdfs.check(self.root), ["index.html changed since the PDFs were last built"])

    def test_peer_feedback_source_is_tracked_too(self):
        self.write("peer-feedback.html", "v2")
        self.assertIn("peer-feedback.html changed since the PDFs were last built", pdfs.check(self.root))

    def test_rebuild_after_edit_passes(self):
        self.write("index.html", "v2")
        self.write("JonoFinger_ResumePublic.pdf", "pdf built from v2")
        pdfs.stamp(self.root, BUILT)
        self.assertEqual(pdfs.check(self.root), [])

    def test_merged_html_with_one_sides_pdf_and_lock_fails(self):
        # rebase: index.html auto-merges both branches, the binary PDF and the lock conflict and
        # one side is picked; that lock's hash of index.html can't match the merged file
        self.write("index.html", "both branches' edits")
        self.assertIn("index.html changed since the PDFs were last built", pdfs.check(self.root))

    def test_swapped_pdf_fails(self):
        self.write("JonoFinger_ResumePublic.pdf", "a PDF from some other build")
        self.assertEqual(pdfs.check(self.root), ["JonoFinger_ResumePublic.pdf changed since the PDFs were last built"])

    def test_missing_lock_fails(self):
        (self.root / pdfs.LOCK).unlink()
        self.assertEqual(pdfs.check(self.root), ["pdfs.lock is missing"])

    def test_month_is_kept_while_content_is_unchanged(self):
        # merging or rebuilding in January must not change what the PDF and page say
        self.assertEqual(pdfs.updated_month(self.root, date(2027, 1, 2)), "2026-12")
        self.write("render.py", "tooling change, not content")
        pdfs.stamp(self.root, date(2027, 1, 2))
        self.assertEqual(pdfs.updated_month(self.root, date(2027, 1, 2)), "2026-12")

    def test_month_moves_when_content_changes(self):
        self.write("index.html", "v2")
        self.assertEqual(pdfs.updated_month(self.root, date(2027, 1, 2)), "2027-01")
        pdfs.stamp(self.root, date(2027, 1, 2))
        self.assertEqual(pdfs.updated_month(self.root, date(2027, 3, 1)), "2027-01")

    def test_no_lock_means_this_month(self):
        (self.root / pdfs.LOCK).unlink()
        self.assertEqual(pdfs.updated_month(self.root, date(2027, 1, 2)), "2027-01")


if __name__ == "__main__":
    unittest.main()
