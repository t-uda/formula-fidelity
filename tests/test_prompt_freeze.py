from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PromptLayoutTests(unittest.TestCase):
    def test_all_primary_treatment_directories_exist(self) -> None:
        for name in ("common", "treatment-a", "treatment-b", "treatment-c", "treatment-d"):
            self.assertTrue((ROOT / "prompts" / name).is_dir())
