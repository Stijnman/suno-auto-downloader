"""Synthetic local Git histories; no scans, remote access or real repository data."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.validate_scan_range import validate_scan_range


class ScanRangeTests(unittest.TestCase):
    def setUp(self):
        scope = tempfile.TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        self.repo = Path(scope.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.hooksPath", "/dev/null")
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("commit", "-q", "--allow-empty", "-m", "head")
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def test_valid_nonempty_ancestor_range(self):
        validate_scan_range(self.base, self.head, cwd=self.repo)

    def test_equal_missing_zero_or_malformed_range_fails_closed(self):
        for base, head in (
            (self.head, self.head),
            ("0" * 40, self.head),
            ("main", self.head),
            ("f" * 40, self.head),
            (self.base, "0" * 40),
        ):
            with self.subTest(base=base, head=head):
                with self.assertRaises(ValueError):
                    validate_scan_range(base, head, cwd=self.repo)

    def test_head_must_match_checkout(self):
        self.git("checkout", "-q", self.base)
        with self.assertRaisesRegex(ValueError, "checked-out"):
            validate_scan_range(self.base, self.head, cwd=self.repo)

    def test_divergent_base_fails_closed(self):
        self.git("checkout", "-q", self.base)
        self.git("commit", "-q", "--allow-empty", "-m", "alternate")
        alternate = self.git("rev-parse", "HEAD")
        with self.assertRaises(ValueError):
            validate_scan_range(self.head, alternate, cwd=self.repo)


    def test_pull_request_merge_checkout_accepts_current_base(self):
        # Simulate the merge commit checked out by a pull_request workflow.
        feature = self.head
        self.git("checkout", "-q", self.base)
        self.git("commit", "-q", "--allow-empty", "-m", "updated base")
        current_base = self.git("rev-parse", "HEAD")
        self.git("merge", "-q", "--no-ff", feature, "-m", "synthetic merge")
        merge = self.git("rev-parse", "HEAD")
        validate_scan_range(current_base, merge, cwd=self.repo)

    def test_shallow_history_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            shallow = Path(tmp) / "shallow"
            subprocess.run(
                ["git", "clone", "-q", "--depth", "1", self.repo.as_uri(), str(shallow)],
                capture_output=True,
                check=True,
            )
            with self.assertRaisesRegex(ValueError, "full history"):
                validate_scan_range(self.base, self.head, cwd=shallow)


if __name__ == "__main__":
    unittest.main()
