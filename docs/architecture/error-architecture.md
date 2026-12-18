# Error Architecture — GeneStudio Pro

## Taxonomy (single hierarchy)

```
GeneStudioError(Exception)
├── DomainError            # invalid domain state transitions
├── ValidationError        # boundary input rejected (parse, dialog, settings)
├── AuthError              # sign-in/sign-up/recovery failures
│   ├── InvalidCredentialsError
│   ├── AccountLockedError
│   └── WeakPasswordError
├── ServiceError           # business-logic failures (wraps repo/IO causes)
├── RepositoryError        # DuckDB/SQL failures (already exists — keep)
├── ExternalServiceError   # network/update-check failures (offline-safe)
└── ResourceError          # memory/disk/thread exhaustion
```

## Contracts per layer

| Layer | Failure style | Boundary behavior |
|---|---|---|
| algorithms/ | raise `ValueError`/`DomainError` on invalid input | pure; never swallow |
| repositories/ | raise typed `RepositoryError` subclasses with `cause` | log structured, re-raise typed |
| services/ | catch repo/domain errors → `tuple[bool, T \| str]` user message (existing convention) | log full diagnostic internally |
| viewmodels/ | translate service tuples → state + toast/error-boundary signal | never expose stack traces |
| views/ | `ErrorBoundary` wrapper per page + `show_error/show_warning` toasts | retry affordance on recoverable |

## Rules

- `raise X(...) from exc` whenever translating exceptions across layers.
- No bare `except:`/`except Exception: pass`; intentional ignores use
  `contextlib.suppress` with a comment.
- User-facing strings are actionable ("File not found: X — check path"),
  never raw exceptions; diagnostics go to `logs/genestudio_errors.log` via
  `utils/logger.py` (lazy `%s` formatting).
- Auth failures never reveal which factor failed (user vs password);
  lockout state is explicit, not an exception leak.
- Async tasks: errors always reach `on_error` callback; cancellation is a
  first-class outcome, not an error.
