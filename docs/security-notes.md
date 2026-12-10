# Security notes (Week 7)

How Insights Hub protects logins and data, and what we tested it against.
The code references are in `backend/app/` and `frontend/`.

## 1. How passwords are stored

- Passwords are hashed with **Argon2id** (`argon2-cffi`, default settings: 64 MiB of
  memory, 3 passes, 4 lanes, a random 16-byte salt per password). Only the hash is
  stored, in `users.password_hash`, for example `$argon2id$v=19$m=65536,t=3,p=4$...`.
  Argon2id is slow and memory-hungry on purpose, so guessing passwords from a stolen
  hash costs an attacker a lot of time and hardware.
- The random salt means two users with the same password get different hashes.
- `scripts/seed_users.py` reads the starting passwords from the users sheet, hashes
  them and drops the plain column straight away. It never prints, logs or stores a
  plain password, and its database errors hide the SQL parameters
  (`hide_parameters=True`), so a failed insert cannot print a hash either.
- The users sheet (`datasets/week07/`) is gitignored.
- No API response contains a password or hash: responses use the `UserOut` model,
  which has no password field. Tests check this (`test_no_password_or_hash_in_responses`,
  `test_user_list_has_no_password_or_hash`).
- Login checks a password against a dummy hash when the username does not exist, so a
  wrong username takes as long as a wrong password. Both get the same 401 message,
  "Incorrect username or password.", so the API does not reveal which usernames exist.

## 2. Token lifetime

- `POST /auth/login` returns a JWT signed with **HS256** that is valid for **30 minutes**
  (`exp`). There is no refresh token: after 30 minutes the user logs in again.
- The token holds only the user id (`sub`), `iat` and `exp`. No role, scope or other
  personal data is in it (a JWT is signed, not encrypted, so anyone holding it can read it).
- The signing key is `JWT_SECRET` in `.env` (at least 32 characters; the app refuses to
  start without it). `.env` is gitignored; `.env.example` only has a placeholder.
- In the browser the token sits in an **httpOnly** cookie, `ih_session`, set by the
  Next.js route handler `/api/auth/login`. The cookie also lasts 30 minutes, and it is
  `SameSite=Lax` and `Secure` (HTTPS only) in production. Page JavaScript cannot read it,
  so an XSS bug cannot copy the token, unlike a token kept in localStorage.
- On every request the API checks the signature, the expiry, and that the algorithm is
  HS256 (a token saying `"alg": "none"` is refused). It then reloads the user from the
  database, so role, scope and status are always current.

## 3. What happens if a token is stolen

Whoever holds a valid token can act as that user, with that user's role and scope,
until the token expires. The damage is limited by:

- **Short life:** at most 30 minutes.
- **Disable the user:** an admin sets them to `disabled` (`PATCH /admin/users/{id}/status`).
  Because the API reloads the user on every request, the stolen token gets
  403 `ACCOUNT_DISABLED` on its very next use, even though it has not expired
  (`test_disabling_a_user_blocks_their_token_at_once`).
- **Rotate `JWT_SECRET`:** changing the secret and restarting the API makes every
  existing token invalid at once (everyone logs in again).
- **Scope still applies:** a stolen rm_north token only ever sees North data.
- **Hard to steal in the first place:** the token is never in page JavaScript,
  localStorage, URLs or the browser history; the browser only talks to our own
  Next.js server.

Known limits:

- Logging out deletes the cookie, but the token itself stays valid until it expires.
  The API keeps no list of revoked tokens.
- The failed-login counter is kept in memory, per username, in one API process. It
  resets when the API restarts and would not be shared between several API processes.

## 4. Why server-side checks matter even when the UI hides a button

The UI hides **Users** from roles without `manage_users` and **Download CSV** from roles
without `export_data`. That only keeps the screen tidy. It is not security, because:

- Anyone can call the API without our UI: curl, Postman, the browser dev tools, or a
  changed copy of the page. A hidden button does not stop a direct request.
- Anything in the browser can be edited by the user, including the menu's permission
  list. Only the server is under our control.

So every rule is enforced in the API, on every request:

- `get_current_user` on every data route: no valid token, 401.
- `require_permission("export_data")` on `GET /sales/export.csv`, and
  `require_permission("manage_users")` on everything under `/admin`: otherwise 403.
- The user's `region_scope` and `brand_scope` are passed into every repository query,
  so rows outside the scope are never even read. Asking for a region or brand outside
  the scope gets 403 `OUT_OF_SCOPE`.

## 5. Three attacks we tested against

Each one was run against the running API (`uvicorn` on localhost), and each is also
covered by automated tests that run on every `pytest`.

### Attack 1: Forging or changing a token to become admin

As viewer01 we took our own token and tried to turn it into admin01's (user_id 1):

| Attempt                                                       | Result                  |
| ------------------------------------------------------------- | ----------------------- |
| Changed `sub` to `"1"` in the payload, kept the old signature | 401 `NOT_AUTHENTICATED` |
| `"alg": "none"` with no signature                             | 401 `NOT_AUTHENTICATED` |
| Re-signed with a guessed secret                               | 401 `NOT_AUTHENTICATED` |
| An expired token                                              | 401 `NOT_AUTHENTICATED` |

**Why it fails:** the signature is checked with the server's secret, only HS256 is
accepted, and `exp` is required. **Tests:** `test_tampered_token_is_401`,
`test_token_for_another_user_signed_with_the_wrong_secret_is_401`,
`test_unsigned_alg_none_token_is_401`, `test_expired_token_is_401`. In the frontend, a
tampered cookie gets the cookie deleted and the user sent to `/login`
(`frontend/app/api/auth.test.ts`).

### Attack 2: Guessing a password (brute force)

Six wrong passwords for analyst01 within a minute:

- Tries 1–5: 401 `INVALID_CREDENTIALS`, "Incorrect username or password."
- Try 6: **429 `TOO_MANY_ATTEMPTS`** with a `Retry-After` header (50 seconds).
- The **correct** password during the lock-out: still 429, so a guesser cannot tell
  when they hit the right one.
- An unknown username gets the same 401 message as a wrong password.

**Why it fails:** at most 5 failed logins per username per minute, and Argon2id makes
each guess slow even offline. **Tests:** `test_sixth_failed_login_in_a_minute_gets_429`,
`test_unknown_user_and_wrong_password_get_the_same_401`.

### Attack 3: Skipping the UI (calling the API for things the UI hides)

| Request                                                    | Result                                     |
| ---------------------------------------------------------- | ------------------------------------------ |
| viewer01 `GET /sales/export.csv` (button hidden for them)  | 403 `PERMISSION_DENIED`                    |
| viewer01 `GET /admin/users` (menu item hidden)             | 403 `PERMISSION_DENIED`                    |
| viewer01 `PATCH /admin/users/1/status` (disable the admin) | 403 `PERMISSION_DENIED`                    |
| rm_north `GET /sales/summary?region=West`                  | 403 `OUT_OF_SCOPE`                         |
| rm_north `GET /sales/summary` (no filter)                  | 200, only North: 1,316 rows, 14,621,494.11 |

**Why it fails:** permissions and scope are checked by the API (section 4), not the UI.
**Tests:** `test_export_without_export_data_is_403`, `test_non_admins_get_403`,
`test_region_outside_scope_is_403`, `test_brand_outside_scope_is_403`,
`test_summary_is_limited_to_the_users_scope`, `test_admin_cannot_disable_themselves`.

### Also checked

- **Token theft by script (XSS):** `document.cookie` is empty in the browser; the
  token is httpOnly.
- **Open redirect:** `/login?next=https://evil.example` goes to `/` after login, never
  to another site (`safeNextPath`, `lib/auth.test.ts`).
- **CSV injection:** exported text cells that start with `=`, `+`, `-` or `@` get a `'`
  in front, so Excel does not run them as formulas.
- **CSRF:** the session cookie is `SameSite=Lax`, so other sites cannot make the
  browser send it with a POST or PATCH, and logout only works as a POST.
