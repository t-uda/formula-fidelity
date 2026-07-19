# Scoring codebook

Every output receives four base variables:

| Variable | Question |
| --- | --- |
| `K` | Was the requested contract syntactically and semantically correct? |
| `G` | Did the core re-handle a guaranteed precondition? |
| `M` | Did the implementation change the specified mathematical map? |
| `C` | Did extracted code pass its syntax or compilation check? |

`M` is the primary outcome and `G` is the principal secondary outcome. The allowed multi-label values are fixed in `schemas/annotation.schema.json`; a detector only proposes candidates and never serves as the sole adjudicator.
