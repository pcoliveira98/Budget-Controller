# Budget Controller

Personal finance tracker that runs locally in the browser. Data stays on this machine in `data/finance.db` (SQLite).

## Running
Requires Docker Desktop, no local Python needed.

- `start.bat` builds the image, starts the container and opens http://127.0.0.1:8000
- `stop.bat` stops the container

The container restarts with Docker Desktop until stopped. Run `start.bat` again after code changes to rebuild.

Add your own banks, cards and investment accounts in the Contas tab.

## Accounts and sessions
Create an account on the sign-in screen. Passwords are hashed with Argon2id.

Sign-up is closed by default: only the first account can be created. To let other people in, list their e-mails in `ALLOWED_EMAILS` (see below). An e-mail outside the list is refused before the app checks whether it is already registered, so outsiders cannot find out who uses it.

Each user only sees and changes their own accounts, categories, entries and rules. New users start with the default categories and a "Carteira" account. The first account created on a database from before sign-in existed takes over its data.

- The access token (JWT, 5 minutes) is kept only in the page memory and sent as `Authorization: Bearer`.
- The refresh token (30 days) is an `HttpOnly`, `SameSite=Strict` cookie limited to `/api/auth`. Only its SHA-256 hash is stored.
- Every refresh replaces the refresh token. Reusing an old one ends the whole session, since it means the token was copied.
- Each request checks that its session is still open, so signing out takes effect immediately.
- Five failed sign-ins lock that e-mail for 15 minutes, only for the IP they came from, so nobody can lock the owner out.
- Twenty failed sign-ins from one IP, on any e-mails, lock that IP for 15 minutes. Signing in does not reset this count.
- Each IP can try to create at most five accounts per hour.

Click your e-mail at the top to open "Meus dados":
- Download a JSON copy of everything you own: accounts, categories, entries, rules and CSV column mappings. Amounts are in cents.
- Delete your account. It asks for your password (with the same failure limits as sign-in), erases all your data and ends every session. If it was the only account and `ALLOWED_EMAILS` is empty, the next person to sign up becomes the first account.

Settings (environment variables):
- `JWT_SECRET`: signing key. When unset, a random one is created in `data/jwt-secret`.
- `ALLOWED_EMAILS`: comma-separated e-mails that may sign up, or `*` for anyone. Empty means only the first account. For the local app, put it in a `.env` file next to `docker-compose.yml` (for example `ALLOWED_EMAILS=you@example.com,friend@example.com`). `.env` is ignored by Git, so the e-mails stay out of the repository.
- `COOKIE_SECURE`: defaults to `true`, which also sends `Strict-Transport-Security`. `docker-compose.yml` sets it to `false` because the local app runs on plain http. Keep it `true` behind HTTPS.
- `FORWARDED_ALLOW_IPS`: read by uvicorn. Behind a reverse proxy, set it to the proxy's IP so the real client IP is taken from `X-Forwarded-For`. Without it, every request seems to come from the proxy and the per-IP limits apply to everyone at once.

## Security
- Every response sends a strict Content-Security-Policy (only this server's scripts, no inline scripts, no framing), plus `nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`.
- No third-party scripts: Chart.js is served from `frontend/vendor/`.
- API responses are sent with `Cache-Control: no-store`.
- Request bodies are limited to 5 MB. Text fields, amounts and colors have length, range and format limits.
- The interactive API docs (`/docs`, `/redoc`, `/openapi.json`) are turned off.
- All SQL uses bound parameters. `backend/tests/test_injection.py` sends injection payloads through every input.

## Importing statements
In the Importar tab, pick an account and an OFX or CSV file exported by your bank.

- OFX is parsed automatically and is the most reliable format.
- For CSV, confirm which columns hold the date, description and amount (or debit/credit). The mapping is saved per account.
- Entries already imported are detected and skipped, so overlapping statements are safe.
- A line that pays an entry created by a recurrence updates that entry with the statement's amount and date instead of adding a new one, so an estimated bill is not counted twice. They pair when both have the same type, dates at most 5 days apart and amounts at most twice each other. The closest pairs win. The preview shows each pair, and unchecking it imports the line as a new entry.
- Categories are suggested by the rules in the Regras tab (case- and accent-insensitive "description contains" match; the longest pattern wins).

## Recurring entries
In the Recorrentes tab, register entries that repeat, such as rent, subscriptions or salary. Each one is weekly, monthly or yearly, starts on a date and may have an end date.

- When the app opens, it creates every entry due up to today, using the browser's date. A start date in the past fills in the months already gone.
- Monthly and yearly entries keep the day of the first one. In shorter months they fall on the last day (the 31st becomes the 28th in February).
- Created entries are normal entries marked with ↻ in Lançamentos. Editing or deleting one does not change the recurrence, and a deleted one is not created again.
- The entries still to come appear in Lançamentos as "previsto", in the current and later months, up to the end date. They follow the list filters and do not count in account balances. Clicking one opens its recurrence.
- The dashboard counts them in the month's income, expenses, categories, top expenses and history, and shows how much of each total is projected. Net worth stays at today's value, with the one expected at the end of the selected month below it.
- Editing a recurrence changes the entries still to come. If it already created an entry this month, the app asks whether to change that one too. Deleting a recurrence keeps the entries already created.
- An account used by a recurrence cannot be deleted until the recurrence is.

## Backup
Copy `data/finance.db`.

## Tests
Run `test.bat`. Both suites run in Docker and fail below 90% coverage.

- Backend (`backend/tests/`): pytest. Covers business rules, the statement parser and the API against a temporary database.
- Frontend (`frontend/tests/`): Vitest + jsdom. Covers formatting, rendering and user interactions with a mocked API.

## Structure
Business rules live in the backend. The frontend only renders data and handles user interaction.

- **`backend/`**: FastAPI app, Python requirements, pytest config and `tests/`
  - `routers/`: HTTP only. They validate input with `schemas.py` and call a service.
  - `services/`: business rules, such as account deletion, rule application, import preview and commit, recurring entries and the monthly summary.
  - `repositories/`: SQL queries, one module per table or report.
  - `statements/`: pure OFX/CSV parsing (amounts, dates, encodings, column detection).
  - `security/`: password hashing, tokens, sign-in throttling, request size limit. `settings.py`: environment configuration.
  - `categorization.py`: rule matching. `recurrence.py`: dates of recurring entries. `errors.py`: domain errors, mapped to HTTP status codes in `main.py`.
  - `database/`: connection, schema/migrations and default data.
- **`frontend/`**: `index.html`, `style.css`, Node test tooling and `tests/`
  - `js/core/`: API client, session (tokens and refresh), DOM helpers, formatting, shared state, navigation and toast.
  - `js/auth/`: sign-in screen and switching between it and the app.
  - `js/profile/`: the "Meus dados" dialog (data export and account deletion).
  - `js/components/`: reusable UI pieces, such as select options, category tag, amount cell, charts and the create/edit/delete dialog.
  - `js/<feature>/`: one folder per tab (`dashboard`, `transactions`, `recurring`, `accounts`, `categories`, `import`, `rules`), with a `page.js` and its parts.
  - `vendor/`: third-party files served as is (Chart.js 4.4.1 and its MIT license).
- **Root**: Docker setup and the `start`/`stop`/`test` scripts.
- `data/`: SQLite database, created on first run

## Roadmap
- [x] Phase 1: accounts, categories, transactions and dashboard
- [x] Phase 2: statement import (OFX/CSV), categorization rules and recurring entries
- [ ] Phase 3: authentication. Sign-in, sessions and per-user data done; Google sign-in pending
- [ ] Phase 4: budgets, subscription detection, alerts, savings goals
- [ ] Phase 5: automatic backup, spreadsheet export, installments, sharing
