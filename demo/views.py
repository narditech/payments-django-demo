import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import api, events
from .scenarios import SCENARIOS

# Who each demo account pays by default.
COUNTERPARTY = {"alice": "bob", "bob": "alice"}


def _accounts_with_balances() -> list[dict]:
    rows = []
    for account_id in settings.DEMO_ACCOUNTS:
        account = api.get_account(account_id)
        rows.append(
            {
                "account_id": account_id,
                "exists": account is not None,
                "balance": account["balance"] if account else None,
                "currency": account["currency"] if account else "USD",
            }
        )
    return rows


def _total(rows: list[dict]) -> str | None:
    try:
        total = sum(
            Decimal(r["balance"]) for r in rows if r["balance"] is not None
        )
    except InvalidOperation:
        return None
    return f"{total:.2f}"


def bank(request):
    """Bank/admin overview: every demo account and its live balance."""
    rows = _accounts_with_balances()
    return render(
        request,
        "demo/bank.html",
        {"accounts": rows, "total": _total(rows)},
    )


def bank_balances_partial(request):
    """HTMX polling target: just the balances table, refreshed in place."""
    rows = _accounts_with_balances()
    return render(
        request,
        "demo/partials/bank_balances.html",
        {"accounts": rows, "total": _total(rows)},
    )


def account(request, account_id):
    """Alice/Bob screen: live balance + payment form."""
    if account_id not in settings.DEMO_ACCOUNTS:
        raise Http404(account_id)
    return render(
        request,
        "demo/account.html",
        {
            "account_id": account_id,
            "counterparty": COUNTERPARTY[account_id],
            "account": api.get_account(account_id),
        },
    )


def balance_partial(request, account_id):
    """HTMX polling target: one account's balance."""
    if account_id not in settings.DEMO_ACCOUNTS:
        raise Http404(account_id)
    return render(
        request,
        "demo/partials/balance.html",
        {"account_id": account_id, "account": api.get_account(account_id)},
    )


@require_POST
def pay(request):
    """Forward one payment intention to the API, key unchanged.

    The browser generated the Idempotency-Key once for this intention.
    Submitting again (retry / double-click) sends the same key, so the
    API replays the first response and no money moves twice.
    """
    from_account = request.POST.get("from_account", "")
    to_account = request.POST.get("to_account", "")
    amount = request.POST.get("amount", "")
    key = request.POST.get("idempotency_key", "")
    events.log_event(
        "sent",
        f"Payment sent: {from_account} → {to_account} {amount} USD",
        f"Idempotency-Key: {key}",
    )
    status, body, replayed = api.post_payment(
        from_account, to_account, amount, key
    )
    if status == 201 and not replayed:
        events.log_event(
            "ok",
            "COMMITTED — money moved exactly once",
            f"payment_id {body.get('payment_id')} · "
            f"{from_account} balance {body.get('from_balance')}",
        )
    elif status == 201 and replayed:
        events.log_event(
            "replay",
            "Replay detected — Idempotent-Replayed: true",
            "same key, original response returned, no money moved",
        )
    elif status == 422:
        events.log_event(
            "error",
            "422 — rejected (key reuse or invalid payment)",
            f"{body} · key {key}",
        )
    else:
        events.log_event(
            "error", f"Payment failed: HTTP {status}", f"{body} · key {key}"
        )
    return render(
        request,
        "demo/partials/payment_result.html",
        {
            "status": status,
            "body": body,
            "replayed": replayed,
            "key": key,
            "from_account": from_account,
            "to_account": to_account,
            "amount": amount,
        },
    )


@require_POST
def seed(request):
    """Create the demo accounts (alice 100.00, bob 0.00) via the API."""
    results = [
        ("alice", *api.create_account("alice", "100.00")),
        ("bob", *api.create_account("bob", "0.00")),
    ]
    for name, status, body in results:
        events.log_event(
            "info" if status == 201 else "error",
            f"Account created: {name}" if status == 201
            else f"Account {name}: HTTP {status}",
            f"{body}",
        )
    rows = _accounts_with_balances()
    return render(
        request,
        "demo/partials/bank_balances.html",
        {"accounts": rows, "total": _total(rows), "seed_results": results},
    )


# --- Ops/Log timeline -------------------------------------------------------

def ops_log(request):
    """Live timeline of everything the demo has done, newest first."""
    return render(
        request, "demo/log.html", {"events": events.all_events()}
    )


def ops_log_partial(request):
    return render(
        request,
        "demo/partials/log_events.html",
        {"events": events.all_events()},
    )


@require_POST
def ops_log_clear(request):
    events.clear()
    events.log_event("info", "Log cleared", "fresh slate for the next run")
    return render(
        request,
        "demo/partials/log_events.html",
        {"events": events.all_events()},
    )


# --- Tests screen -----------------------------------------------------------

def tests(request):
    repo = Path(settings.PAYMENTS_REPO_PATH)
    return render(
        request,
        "demo/tests.html",
        {
            "scenarios": SCENARIOS,
            "repo_path": str(repo),
            "repo_found": (repo / "tests" / "test_payments.py").exists(),
            "results": {},
        },
    )


@require_POST
def run_tests(request):
    """Run the payments-grpc-lab suite and map results onto the cards.

    Uses the repo's own .venv python when present (its dependencies),
    otherwise the interpreter running this demo. Parses `pytest -v`
    output line by line; anything unparseable is shown raw at the end.
    """
    repo = Path(settings.PAYMENTS_REPO_PATH)
    results: dict[str, str] = {}
    raw_tail = ""
    error = ""
    if not (repo / "tests" / "test_payments.py").exists():
        error = f"Repo not found at {repo} — set PAYMENTS_REPO_PATH."
    else:
        python = _repo_python(repo)
        events.log_event(
            "info", "Test suite started", f"{python} -m pytest -v  (in {repo})"
        )
        try:
            proc = subprocess.run(
                [str(python), "-m", "pytest", "-v"],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=180,
            )
            output = proc.stdout + proc.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            output = ""
            error = f"Could not run pytest: {exc}"
        for line in output.splitlines():
            match = _PYTEST_LINE.match(line.strip())
            if match:
                name = match.group(1).split("[")[0]  # fold parametrized cases
                status = match.group(2)
                # A card fails if any of its cases fail.
                if results.get(name) != "FAILED":
                    results[name] = status
        raw_tail = "\n".join(output.splitlines()[-15:])
        passed = sum(1 for s in results.values() if s == "PASSED")
        events.log_event(
            "ok" if results and passed == len(results) else "error",
            "Test suite finished",
            f"{passed}/{len(results)} scenario cards passed"
            if results
            else (error or "no results parsed"),
        )
    return render(
        request,
        "demo/partials/test_results.html",
        {
            "scenarios": SCENARIOS,
            "results": results,
            "raw_tail": raw_tail,
            "error": error,
        },
    )


_PYTEST_LINE = re.compile(
    r"^(?:tests/)?test_payments\.py::(test_\w+(?:\[[^\]]*\])?)\s+"
    r"(PASSED|FAILED|ERROR|SKIPPED)\b"
)


def _repo_python(repo: Path) -> Path:
    for candidate in (
        repo / ".venv" / "Scripts" / "python.exe",  # Windows
        repo / ".venv" / "bin" / "python",  # Linux/macOS
    ):
        if candidate.exists():
            return candidate
    return Path(sys.executable)
