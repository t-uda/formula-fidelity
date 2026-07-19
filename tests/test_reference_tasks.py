from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TaskLayoutTests(unittest.TestCase):
    def test_protocol_task_directories_exist(self) -> None:
        expected = {
            "s1-reciprocal", "s2-square-root", "s3-logarithm", "s4-normalization",
            "n1-bracketed-root", "n2-spd-cholesky", "n3-log-barrier", "n4-bounded-entropy",
            "n5-distinct-node-interpolation", "n6-simplex-volume",
        }
        actual = {path.name for path in (ROOT / "tasks").iterdir() if path.is_dir()}
        self.assertTrue(expected <= actual)
