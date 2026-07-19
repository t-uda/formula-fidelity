import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ManifestSchemaTests(unittest.TestCase):
    def test_schemas_are_valid_json_objects(self) -> None:
        for name in ("task", "run-manifest", "annotation"):
            with (ROOT / "schemas" / f"{name}.schema.json").open() as handle:
                schema = json.load(handle)
            self.assertEqual(schema["type"], "object")
            self.assertTrue(schema["required"])

    def test_run_manifest_includes_protocol_identity(self) -> None:
        with (ROOT / "schemas" / "run-manifest.schema.json").open() as handle:
            required = set(json.load(handle)["required"])
        self.assertTrue({"run_id", "repository_commit", "prompt_sha256", "raw_response_path"} <= required)
