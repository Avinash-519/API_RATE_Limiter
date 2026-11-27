import time


class NaiveRateLimiter:
    def __init__(self, capacity, window_seconds):
        self.capacity = capacity
        self.window_seconds = window_seconds
        self.requests = {}

    def allow_request(self, key):
        now = time.time()
        if key not in self.requests:
            self.requests[key] = []

        valid_requests = [
            timestamp
            for timestamp in self.requests[key]
            if timestamp > now - self.window_seconds
        ]
        self.requests[key] = valid_requests

        if len(valid_requests) < self.capacity:
            self.requests[key].append(now)
            return True
        return False
