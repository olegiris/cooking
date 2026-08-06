import time
from collections import defaultdict
from config import ADMIN_ID, RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW
from logging_config import logger


class RateLimiter:
    def __init__(self, max_requests=RATE_LIMIT_REQUESTS, time_window=RATE_LIMIT_WINDOW):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = defaultdict(list)
        self.blocked = {}
        self.block_duration = 300

    def is_allowed(self, user_id: int) -> bool:
        if user_id == ADMIN_ID:
            return True
        if user_id in self.blocked:
            if time.time() - self.blocked[user_id] < self.block_duration:
                logger.warning(f"🚫 Заблокирован пользователь {user_id} (флуд)")
                return False
            del self.blocked[user_id]

        now = time.time()
        self.requests[user_id] = [t for t in self.requests[user_id] if now - t < self.time_window]
        if len(self.requests[user_id]) >= self.max_requests:
            self.blocked[user_id] = now
            logger.warning(f"🚫 Пользователь {user_id} заблокирован за флуд")
            return False
        self.requests[user_id].append(now)
        return True

    def get_remaining(self, user_id: int) -> int:
        if user_id == ADMIN_ID:
            return float('inf')
        now = time.time()
        self.requests[user_id] = [t for t in self.requests[user_id] if now - t < self.time_window]
        return max(0, self.max_requests - len(self.requests[user_id]))


rate_limiter = RateLimiter()
