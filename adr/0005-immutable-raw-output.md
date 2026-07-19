# ADR-0005: Preserve raw output immutably

**Status:** Accepted

Each response is stored append-only. Code extraction, formatting, validation, and execution results are derived artifacts and must never overwrite the raw response.
