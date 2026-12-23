# payments-django-demo

A small **Django templates + HTMX** front-end for
[payments-grpc-lab](https://github.com/narditech/payments-grpc-lab).
No SPA, no build step, two dependencies (Django, httpx). HTMX is vendored
in `demo/static/demo/htmx.min.js`, so the demo works offline.

Django never touches money: every balance on screen comes from the
payments API (FastAPI edge → gRPC ledger → DynamoDB), which stays the
source of truth. The same idempotency design works behind any framework —
the key is born in the browser and travels as an HTTP header.

The design behind the API is documented in a **seven-part** article series:
[payments-grpc-lab on narditech.com](https://narditech.com/articles/#payments-grpc-lab).
Start with [Part 1](https://narditech.com/articles/payments-grpc-lab-1-money-moves-exactly-once/);
[Part 7](https://narditech.com/articles/payments-grpc-lab-7-django-front-end/)
introduces this Django front-end.

More from [narditech.com](https://narditech.com). The API this demo
consumes lives in
[payments-grpc-lab](https://github.com/narditech/payments-grpc-lab).

## Screens

| URL | Screen |
|---|---|
| `http://localhost:8000/` | 🏦 Bank — all accounts, live balances, total in the system |
| `http://localhost:8000/alice/` | Alice — live balance + payment form |
| `http://localhost:8000/bob/` | Bob — live balance + payment form |
| `http://localhost:8000/log/` | Ops/Log — live timestamped timeline of every action |
| `http://localhost:8000/tests/` | Tests — the 13 failure scenarios as cards, with a run button |

Balances refresh every 2 seconds (HTMX polling). The payment form
generates the `Idempotency-Key` (UUID) **once per payment intention** in
the browser, shows it on screen, and reuses it on retry/double-click —
so the second send comes back `Idempotent-Replayed: true` and no money
moves twice. “New payment intention” generates a fresh key.

## Run it

Prerequisite: the payments-grpc-lab stack is already up
(`docker compose up` in that repo; API on `http://localhost:8080`).

Clone this repository, then work from its root (the folder that contains
`manage.py`):

```bash
git clone https://github.com/narditech/payments-django-demo.git
cd payments-django-demo
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver 8000
```

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py runserver 8000
```

If PowerShell blocks the activation script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or skip activation
and call `.venv\Scripts\python.exe` directly.

Then open three windows side by side:

- `http://localhost:8000/` — bank
- `http://localhost:8000/alice/` — Alice
- `http://localhost:8000/bob/` — Bob

If the accounts do not exist yet, click **“Create demo accounts”** on the
bank screen (alice 100.00, bob 0.00).

To point at a different API address, set `PAYMENTS_API_URL` before
`runserver`:

```bash
# macOS / Linux
export PAYMENTS_API_URL="http://localhost:8080"

# Windows PowerShell
$env:PAYMENTS_API_URL = "http://localhost:8080"
```

The Tests screen looks for the payments-grpc-lab repo as a sibling folder
(`../payments-grpc-lab`) and, if found, offers a **Run the test suite**
button that executes `pytest -v` there (using the repo's `.venv` python
when present) and marks each scenario card PASSED/FAILED. Override the
location with `PAYMENTS_REPO_PATH` (a relative path such as
`../payments-grpc-lab`, or an absolute path on your machine):

```bash
# macOS / Linux
export PAYMENTS_REPO_PATH="../payments-grpc-lab"

# Windows PowerShell
$env:PAYMENTS_REPO_PATH = "..\payments-grpc-lab"
```

If the repo is not found, the screen shows the terminal command instead
(`make test`). Note: the suite needs the repo's own dependencies
installed (`make setup` in the repo) — it does not need Docker.

## The 60-second demo script

1. Bank screen: alice 100.00, bob 0.00, total 100.00.
2. On Alice's screen, point at the visible Idempotency-Key: “the key is
   born in the client, once per intention — not per attempt.”
3. Send 12.34 → **COMMITTED**, Alice 87.66. All three screens agree
   within 2 seconds; the total is still 100.00 (double-entry).
4. Press **“Send again — same key”** → **IDEMPOTENT-REPLAYED: true**,
   same `payment_id`, balances unchanged. Two POSTs, one movement.
5. Optional: change the amount but keep the key → **422**. Same key with
   a different body is key reuse, not a retry.
6. “New payment intention” → fresh key, ready for a genuinely new payment.
7. Keep `http://localhost:8000/log/` open as the fourth window and narrate
   from it: account created → payment sent (with the key) → COMMITTED →
   replay detected. Finish on `/tests/` and run the suite live.

## Layout

```
config/            Django settings/urls (minimal: no admin, no auth, no models)
demo/api.py        the only module that knows the payments API URLs
demo/views.py      bank / alice / bob / log / tests screens, HTMX partials
demo/events.py     in-memory ops timeline (timestamped events)
demo/scenarios.py  the 13 test scenarios shown as cards
demo/templates/    server-rendered templates (base, bank, account, partials)
demo/static/       vendored htmx.min.js
```

## Links

- [narditech.com](https://narditech.com)
- [payments-grpc-lab](https://github.com/narditech/payments-grpc-lab)
- [payments-grpc-lab article series](https://narditech.com/articles/#payments-grpc-lab)
- [Part 1: money moves exactly once](https://narditech.com/articles/payments-grpc-lab-1-money-moves-exactly-once/)
- [Part 7: Django front-end](https://narditech.com/articles/payments-grpc-lab-7-django-front-end/)

