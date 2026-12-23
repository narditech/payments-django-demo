"""In-memory ops timeline for the demo.

Every meaningful action (account created, payment sent, COMMITTED,
replay detected, 422 key reuse) appends a timestamped event here, and
the Ops/Log screen polls it live so the story can be narrated as it
happens. In-memory on purpose: restarting the demo clears the slate.
"""
import threading
from collections import deque
from datetime import datetime

_lock = threading.Lock()
_events: deque[dict] = deque(maxlen=200)


def log_event(kind: str, title: str, detail: str = "") -> None:
    """kind drives the colour: info | sent | ok | replay | error."""
    with _lock:
        _events.append(
            {
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "kind": kind,
                "title": title,
                "detail": detail,
            }
        )


def all_events() -> list[dict]:
    """Newest first, so the latest action is always at the top."""
    with _lock:
        return list(reversed(_events))


def clear() -> None:
    with _lock:
        _events.clear()
