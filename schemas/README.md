# Schemas

These JSON Schemas are the canonical machine-readable contracts for the three Phase-0 records:

- `task.schema.json` describes the metadata that accompanies each task's human-readable materials.
- `run-manifest.schema.json` describes one JSON object per line in the append-only, untracked `manifests/runs.jsonl` file.
- `annotation.schema.json` describes an evaluator's judgement of one generated output.

Task directories may retain the planned `task.yaml` filename; a future loader must parse it into an object that validates against `task.schema.json`. Schema changes after a wave begins require a protocol-version change.
