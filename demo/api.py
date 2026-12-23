"""Thin client for the payments-grpc-lab HTTP API (FastAPI edge).

Django never touches money or balances itself: every number on screen
comes from the API, which talks gRPC to the ledger. This module is the
only place that knows the API's URLs.
"""
import httpx
from django.conf import settings


def _client() -> httpx.Client:
    # trust_env=False: the API is local; never route it through a proxy
    # that happens to be configured in the environment.
    return httpx.Client(
        base_url=settings.PAYMENTS_API_URL, timeout=5.0, trust_env=False
    )


def get_account(account_id: str) -> dict | None:
    """Return {account_id, balance, currency} or None if it does not exist."""
    try:
        with _client() as client:
            resp = client.get(f"/accounts/{account_id}")
    except httpx.HTTPError:
        return None
    if resp.status_code != 200:
        return None
    return resp.json()


def create_account(account_id: str, initial: str) -> tuple[int, dict]:
    try:
        with _client() as client:
            resp = client.post(
                "/accounts",
                json={"account_id": account_id, "initial": initial},
            )
    except httpx.HTTPError as exc:
        return 0, {"detail": f"payments API unreachable: {exc}"}
    return resp.status_code, _safe_json(resp)


def post_payment(
    from_account: str, to_account: str, amount: str, idempotency_key: str
) -> tuple[int, dict, bool]:
    """POST /payments. Returns (status, body, replayed).

    The Idempotency-Key is generated in the browser, once per payment
    intention, and forwarded unchanged. A retry or double-click reuses
    the same key, so the API replays the original response instead of
    moving money twice, and says so via the Idempotent-Replayed header.
    """
    try:
        with _client() as client:
            resp = client.post(
                "/payments",
                json={
                    "from_account": from_account,
                    "to_account": to_account,
                    "amount": amount,
                },
                headers={"Idempotency-Key": idempotency_key},
            )
    except httpx.HTTPError as exc:
        return 0, {"detail": f"payments API unreachable: {exc}"}, False
    replayed = resp.headers.get("idempotent-replayed", "").lower() == "true"
    return resp.status_code, _safe_json(resp), replayed


def _safe_json(resp: httpx.Response) -> dict:
    try:
        data = resp.json()
    except ValueError:
        return {"detail": resp.text}
    return data if isinstance(data, dict) else {"detail": data}
