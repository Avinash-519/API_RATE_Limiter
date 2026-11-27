import time
from collections import defaultdict, deque


class PureSlidingWindowLimiter:
    def __init__(self, capacity, window_seconds):
        self.capacity = capacity
        self.window_seconds = window_seconds
        self.user_requests = defaultdict(deque)

    def allow_request(self, key):
        now = time.time()
        q = self.user_requests[key]

        while q and q[0] <= now - self.window_seconds:
            q.popleft()

        if len(q) < self.capacity:
            q.append(now)
            return True
        return False

    def reset(self):
        self.user_requests.clear()
