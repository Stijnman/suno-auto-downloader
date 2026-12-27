"""Path-only Git ignore checks: no generated files, media or account access."""
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


def ignored(path: str) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", path],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("git check-ignore failed")
    return result.returncode == 0


class ArchiveIgnoreTests(unittest.TestCase):
    def test_custom_output_media_and_common_sidecar_paths_are_ignored(self):
        for path in (
            "synthetic-output/placeholder.mp3",
            "synthetic-output/placeholder_a1b2c3d4.mp3",
            "synthetic-output/placeholder_a1b2c3d4.txt",
            "synthetic-output/placeholder_A1B2C3D4.json",
        ):
            with self.subTest(path=path):
                self.assertTrue(ignored(path))

    def test_default_output_and_state_remain_ignored(self):
        self.assertTrue(ignored("downloads/placeholder.txt"))
        self.assertTrue(ignored("synthetic-output/.suno_state.json"))

    def test_generic_documentation_and_config_remain_trackable(self):
        for path in ("README.md", "synthetic-output/notes.txt", "fixture-config.json"):
            with self.subTest(path=path):
                self.assertFalse(ignored(path))


if __name__ == "__main__":
    unittest.main()
