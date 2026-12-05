# Budget Controller

Personal finance tracker that runs locally in the browser. Data stays on this machine in `data/finance.db` (SQLite).

## Running
Requires Docker Desktop, no local Python needed.

- `start.bat` builds the image, starts the container and opens http://127.0.0.1:8000
- `stop.bat` stops the container

The container restarts with Docker Desktop until stopped. Run `start.bat` again after code changes to rebuild.

On first run the app creates default categories and a single "Carteira" account. Add your own banks, cards and investment accounts in the Contas tab.

## Importing statements
In the Importar tab, pick an account and an OFX or CSV file exported by your bank.

- OFX is parsed automatically and is the most reliable format.
- For CSV, confirm which columns hold the date, description and amount (or debit/credit). The mapping is saved per account.
- Entries already imported are detected and skipped, so overlapping statements are safe.
- Categories are suggested by the rules in the Regras tab (case- and accent-insensitive "description contains" match; the longest pattern wins).

## Backup
Copy `data/finance.db`.

## Tests
Run `test.bat`. Both suites run in Docker and fail below 90% coverage.

- Backend (`backend/tests/`): pytest. Covers business rules, the statement parser and the API against a temporary database.
- Frontend (`frontend/tests/`): Vitest + jsdom. Covers formatting, rendering and user interactions with a mocked API.

## Structure
- `backend/`: FastAPI app (`main.py`), database layer (`db.py`), statement parser (`importer.py`), `tests/`, Python requirements and pytest config
- `frontend/`: HTML, CSS, ES modules in `js/` (one per tab plus shared helpers), charts with Chart.js, `tests/` and the Node test tooling (`package.json`, `vitest.config.js`)
- Root: Docker setup and the `start`/`stop`/`test` scripts
- `data/`: SQLite database, created on first run

## Roadmap
- [x] Phase 1: accounts, categories, transactions and dashboard
- [ ] Phase 2: statement import (OFX/CSV) and categorization rules done; recurring entries pending
- [ ] Phase 3: budgets, subscription detection, alerts, savings goals
- [ ] Phase 4: automatic backup, export, installments, multi-user/sharing
