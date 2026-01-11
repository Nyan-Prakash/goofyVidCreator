"""Rate limiting utilities."""

import logging
import time
from collections import deque
from threading import Lock

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple rate limiter using sliding window."""

    def __init__(self, max_requests: int, window_seconds: float):
        """Initialize the rate limiter.

        Args:
            max_requests: Maximum requests allowed in the window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._request_times: deque[float] = deque()
        self._lock = Lock()

    def acquire(self, block: bool = True) -> bool:
        """Acquire permission to make a request.

        Args:
            block: If True, wait until permission granted. If False, return immediately.

        Returns:
            True if permission granted, False if blocked (only when block=False)
        """
        while True:
            with self._lock:
                now = time.time()

                # Remove old requests outside window
                while self._request_times and now - self._request_times[0] >= self.window_seconds:
                    self._request_times.popleft()

                # Check if under limit
                if len(self._request_times) < self.max_requests:
                    self._request_times.append(now)
                    return True

                if not block:
                    return False

                # Calculate wait time
                oldest = self._request_times[0]
                wait_time = self.window_seconds - (now - oldest) + 0.01

            # Wait outside lock
            if wait_time > 0:
                logger.debug(f"Rate limit reached, waiting {wait_time:.2f}s")
                time.sleep(wait_time)

    def wait(self) -> None:
        """Wait until permission is granted.

        Equivalent to acquire(block=True) but more explicit.
        """
        self.acquire(block=True)

    @property
    def current_count(self) -> int:
        """Get current request count in window."""
        with self._lock:
            now = time.time()
            # Count non-expired requests
            return sum(1 for t in self._request_times if now - t < self.window_seconds)

    @property
    def remaining(self) -> int:
        """Get remaining requests allowed in current window."""
        return max(0, self.max_requests - self.current_count)
