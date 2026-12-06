import time


class Throttle:
    """Counts events per key inside a sliding time window."""

    def __init__(self, limit: int, window: float, clock=time.monotonic, max_keys: int = 10_000):
        self.limit = limit
        self.window = window
        self.max_keys = max_keys
        self._clock = clock
        self._events: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = self._clock() - self.window
        recent = [moment for moment in self._events.pop(key, []) if moment > cutoff]
        if recent:
            self._events[key] = recent
        return recent

    def blocked(self, key: str) -> bool:
        return len(self._recent(key)) >= self.limit

    def record(self, key: str) -> None:
        self._events[key] = [*self._recent(key), self._clock()]
        if len(self._events) > self.max_keys:
            self._forget_expired()

    def _forget_expired(self) -> None:
        cutoff = self._clock() - self.window
        self._events = {key: moments for key, moments in self._events.items() if moments[-1] > cutoff}

    def reset(self, key: str) -> None:
        self._events.pop(key, None)

    def clear(self) -> None:
        self._events.clear()

    def __len__(self) -> int:
        return len(self._events)
