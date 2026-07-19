# ADR-0001: Faithful mathematical core

**Status:** Accepted

Mathematical-core functions assume their stated preconditions and implement the specified map without unrequested clipping, epsilon addition, regularisation, or fallback. Boundary validation is a separate concern.
