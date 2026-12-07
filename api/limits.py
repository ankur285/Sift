"""Daily usage caps: the public demo spends the owner's API credits.

In memory only, so a restart resets them; the monthly spend limit on the API key is the backstop.
"""

import threading
from datetime import date


class ClientQuota:
    """At most `per_client` uses per client per day, and at most `total` across everyone (0 = no cap)."""

    def __init__(self, per_client: int, total: int = 0):
        self.per_client, self.total = per_client, total
        self._day: date | None = None
        self._used: dict[str, int] = {}
        self._lock = threading.Lock()

    def _roll(self, today: date) -> None:
        if self._day != today:
            self._day, self._used = today, {}

    def remaining(self, client: str, today: date) -> int | None:
        """Uses left for this client today; None means unlimited."""
        with self._lock:
            self._roll(today)
            left = []
            if self.per_client:
                left.append(self.per_client - self._used.get(client, 0))
            if self.total:
                left.append(self.total - sum(self._used.values()))
            return max(0, min(left)) if left else None

    def try_take(self, client: str, today: date) -> bool:
        """Use one if any is left. Count before the paid call: a failed call may still be billed."""
        with self._lock:
            self._roll(today)
            if self.per_client and self._used.get(client, 0) >= self.per_client:
                return False
            if self.total and sum(self._used.values()) >= self.total:
                return False
            self._used[client] = self._used.get(client, 0) + 1
            return True
