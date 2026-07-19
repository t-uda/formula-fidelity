from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ArtifactSeparationTests(unittest.TestCase):
    def test_generated_artifact_roots_are_ignored(self) -> None:
        ignore = (ROOT / ".gitignore").read_text()
        for path in ("outputs/raw/*", "outputs/extracted/*", "outputs/execution/*", "derived/tables/*"):
            self.assertIn(path, ignore)
