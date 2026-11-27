import time
from collections import defaultdict, deque


class MultiStrategyRateLimiter:
    def __init__(self, capacity, window_seconds, strategy="sliding_window"):
        self.capacity = capacity
        self.window_seconds = window_seconds
        self.strategy = strategy
        self.user_requests = defaultdict(deque)
        self.token_buckets = {}

    def allow_request(self, key):
        now = time.time()

        if self.strategy == "sliding_window":
            q = self.user_requests[key]
            while q and q[0] <= now - self.window_seconds:
                q.popleft()

            if len(q) < self.capacity:
                q.append(now)
                return True
            return False

        if self.strategy == "token_bucket":
            if key not in self.token_buckets:
                self.token_buckets[key] = [float(self.capacity), now]

            tokens, last_time = self.token_buckets[key]
            elapsed = now - last_time
            refill_rate = self.capacity / self.window_seconds
            tokens = min(float(self.capacity), tokens + elapsed * refill_rate)

            if tokens >= 1.0:
                tokens -= 1.0
                self.token_buckets[key] = [tokens, now]
                return True

            self.token_buckets[key] = [tokens, now]
            return False

        if self.strategy == "fixed_window":
            window_key = int(now // self.window_seconds)
            q = self.user_requests[key]
            while q and q[0] != window_key:
                q.popleft()

            current_count = sum(1 for entry in q if entry == window_key)
            if current_count < self.capacity:
                q.append(window_key)
                return True
            return False

        raise ValueError(f"Unsupported rate-limiting strategy: {self.strategy}")

    def get_status(self, key):
        now = time.time()

        if self.strategy == "sliding_window":
            q = self.user_requests[key]
            while q and q[0] <= now - self.window_seconds:
                q.popleft()
            current_count = len(q)
            details = [now - timestamp for timestamp in q]
        elif self.strategy == "token_bucket":
            tokens, last_time = self.token_buckets.get(
                key,
                [float(self.capacity), now],
            )
            elapsed = now - last_time
            refill_rate = self.capacity / self.window_seconds
            tokens = min(float(self.capacity), tokens + elapsed * refill_rate)
            current_count = self.capacity - tokens
            details = f"Tokens remaining: {tokens}"
        elif self.strategy == "fixed_window":
            window_key = int(now // self.window_seconds)
            q = self.user_requests[key]
            while q and q[0] != window_key:
                q.popleft()
            current_count = sum(1 for entry in q if entry == window_key)
            details = "Fixed window counter."
        else:
            raise ValueError(f"Unsupported rate-limiting strategy: {self.strategy}")

        return {
            "current_count": current_count,
            "capacity": self.capacity,
            "window_seconds": self.window_seconds,
            "strategy": self.strategy,
            "details": details,
        }

    def update_config(self, capacity, window_seconds, strategy):
        self.capacity = capacity
        self.window_seconds = window_seconds
        self.strategy = strategy
        self.user_requests.clear()
        self.token_buckets.clear()

    def reset(self):
        self.user_requests.clear()
        self.token_buckets.clear()
