from django.urls import path

from . import views

urlpatterns = [
    path("", views.bank, name="bank"),
    path("alice/", views.account, {"account_id": "alice"}, name="alice"),
    path("bob/", views.account, {"account_id": "bob"}, name="bob"),
    path("log/", views.ops_log, name="log"),
    path("tests/", views.tests, name="tests"),
    path("partials/bank-balances/", views.bank_balances_partial),
    path("partials/balance/<str:account_id>/", views.balance_partial),
    path("partials/log-events/", views.ops_log_partial),
    path("pay/", views.pay, name="pay"),
    path("seed/", views.seed, name="seed"),
    path("log/clear/", views.ops_log_clear, name="log-clear"),
    path("tests/run/", views.run_tests, name="tests-run"),
]
