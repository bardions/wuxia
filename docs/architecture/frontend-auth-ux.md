# Alpha Frontend Authentication UX

The authentication experience is mobile-first, short, and designed to return the player to the chronicle quickly. It uses the Living Sect dark palette and shared components in `frontend/components/auth/`.

## Routes

- `/login`: email, password, login, forgot-password link, register link.
- `/register`: keeper name, email, password, terms consent, account creation.
- `/forgot-password`: future reset UI with privacy-safe confirmation; no live reset call yet.
- `/session-expired`: session recovery with a preserved destination.

## Components

- `AuthShell`: responsive brand panel and mobile-safe layout.
- `AuthCard`: stable 420px maximum form surface.
- `AuthHeader`: concise narrative title and description.
- `LoginForm`: login validation, loading, BFF submission, and error mapping.
- `RegisterForm`: registration validation, terms consent, and BFF submission.
- `SessionExpiredPanel`: explicit return path to login.
- `FieldError`: accessible inline field error.

## Validation

- email is required and must have a valid email shape
- username is required and must contain at least 3 characters
- password is required and must contain at least 10 characters
- registration requires terms consent
- invalid fields retain their values and expose `aria-invalid` and an associated error message

## Error states

The UI maps `401`, `409`, `429`, `5xx`, and network failures to human-readable messages. It does not reveal which login credential failed or whether an email exists during password recovery.

## Backend boundary

FastAPI remains authoritative for credentials, refresh rotation, revocation, active-user checks, and ownership. Next.js BFF routes set Secure, HttpOnly cookies and forward bearer credentials server-side. Forgot-password remains blocked on a backend reset contract. CSRF protection and one-refresh-only request retry are required before production rollout.

## Verification

From `frontend/`:

```bash
npm run typecheck
npm run build
```

The current PowerShell environment does not have Node/npm installed, so those checks must run in CI or a Node-enabled environment.