# Budget Controller

Personal finance tracker that runs locally in the browser. Data stays on this machine in `data/finance.db` (SQLite).

## Running
Requires Docker Desktop, no local Python needed.

- `start.bat` builds the image, starts the container and opens http://127.0.0.1:8000
- `stop.bat` stops the container

The container restarts with Docker Desktop until stopped. Run `start.bat` again after code changes to rebuild.

On first run the app creates default categories and a single "Carteira" account. Add your own banks, cards and investment accounts in the Contas tab.

## Backup
Copy `data/finance.db`.

## Structure
- `backend/`: FastAPI app (`main.py`) and database layer (`db.py`)
- `frontend/`: HTML, CSS and JS UI, charts with Chart.js
- `data/`: SQLite database, created on first run

## Roadmap
- [x] Phase 1: accounts, categories, transactions and dashboard
- [ ] Phase 2: bank statement import (CSV/OFX from banks, brokers and exchanges), categorization rules, recurring entries
- [ ] Phase 3: budgets, subscription detection, alerts, savings goals
- [ ] Phase 4: automatic backup, export, installments, multi-user/sharing
