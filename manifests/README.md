# Run manifests

`runs.jsonl` is created by the runner as an append-only generated record and is deliberately ignored by Git. Each line must validate against `schemas/run-manifest.schema.json`; raw outputs and derived paths named by a record must remain distinct.
