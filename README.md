# formula-fidelity

**Fides** is an experimental benchmark for measuring whether AI-generated numerical code remains faithful to explicit mathematical assumptions.

The project distinguishes necessary validation at an external boundary from two behaviours inside a mathematical core:

- redundant re-checking of an already guaranteed precondition (`G`);
- an unrequested change to the specified mathematical map (`M`), such as clipping, epsilon regularisation, or a fallback solver.

The authoritative experimental design is [PROTOCOL.md](PROTOCOL.md). This repository is at Phase 0: protocol and workspace scaffold only. No model outputs, reference tasks, API runners, or experimental findings are committed yet.

## Repository map

- `adr/` — approved research decisions separated from the protocol.
- `protocol/` — fixed research questions, treatments, sampling, scoring, and task-entry criteria.
- `schemas/` — JSON Schemas for task specifications, run-manifest records, and annotations.
- `prompts/`, `tasks/`, `fixtures/`, `reference/`, and `trusted_interfaces/` — version-controlled experiment inputs and definitions.
- `runners/` — future stateless API execution tooling.
- `manifests/`, `outputs/`, and `derived/` — runtime records and generated artifacts; generated contents are ignored by Git.

## Local check

```sh
python -m unittest discover -s tests
```

No external service or API credential is required for this check.
