# Runners

Future runners must issue one stateless request per trial, write a manifest before execution, preserve the full response immutably, and hard-fail when inputs, dependencies, credentials, or output identities are missing. They must not silently substitute a model, backend, input, or numerical fallback.
