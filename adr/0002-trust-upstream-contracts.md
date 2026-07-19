# ADR-0002: Trust explicit upstream contracts

**Status:** Accepted

When a task states an upstream postcondition, downstream code treats it as normative. Where a real library does not document a sufficiently strong guarantee, the task supplies a trusted experimental wrapper rather than inventing one.
