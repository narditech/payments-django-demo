"""The 13 payments-grpc-lab test scenarios, as cards for the Tests screen.

Mirrors tests/test_payments.py in the repo (9 test functions, one of them
parametrized over 4 invalid amounts = 13 cases) and the failure-scenarios
table in its README.
"""

SCENARIOS = [
    {
        "test": "test_happy_path",
        "title": "Happy path",
        "scenario": "Alice (100.00) pays Bob 12.34 with a fresh key.",
        "expected": "201 COMMITTED; Alice 87.66, Bob 12.34.",
    },
    {
        "test": "test_replay_same_key_moves_money_once",
        "title": "Client retries the same request",
        "scenario": "The exact same payment is sent twice with one key.",
        "expected": "Same response, Idempotent-Replayed: true, money moved once.",
    },
    {
        "test": "test_same_key_different_body_is_rejected",
        "title": "Same key, different body",
        "scenario": "Key reused with a different amount (10.00 → 99.00).",
        "expected": "422 — key reuse is rejected, not silently replayed.",
    },
    {
        "test": "test_insufficient_funds_is_atomic_and_cached",
        "title": "Insufficient funds",
        "scenario": "Alice has 5.00 and tries to pay 10.00, then retries.",
        "expected": "422, no balance changes, retry gets the same cached answer.",
    },
    {
        "test": "test_unknown_account",
        "title": "Unknown account",
        "scenario": "Payment addressed to an account that does not exist.",
        "expected": "404, nothing moves.",
    },
    {
        "test": "test_amount_validation",
        "title": "Invalid amounts (×4)",
        "scenario": "Amounts 0, -1.00, 0.001 (3 decimals) and “abc”.",
        "expected": "422 for each — money is validated with Decimal, never float.",
    },
    {
        "test": "test_concurrent_double_click",
        "title": "Concurrent double-click",
        "scenario": "Two identical requests race at the same instant.",
        "expected": "One 201, one 409; money moved once.",
    },
    {
        "test": "test_ledger_idempotent_even_if_redis_is_lost",
        "title": "Redis cache wiped, client retries",
        "scenario": "The edge cache is flushed between the two sends.",
        "expected": "Ledger itself returns DUPLICATE; money moved once. "
        "Losing Redis never causes a double debit.",
    },
    {
        "test": "test_retry_on_transient_failure",
        "title": "Ledger briefly unavailable",
        "scenario": "First gRPC call fails with UNAVAILABLE, then recovers.",
        "expected": "Automatic retry with backoff + jitter succeeds (201).",
    },
    {
        "test": "test_deadline_exceeded_returns_503_and_allows_retry",
        "title": "Ledger slower than the deadline",
        "scenario": "Ledger takes 300 ms against a 100 ms deadline.",
        "expected": "503 and the key is released; retrying with the same key "
        "never moves money twice.",
    },
]
