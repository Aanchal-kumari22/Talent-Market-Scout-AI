"""Bounded, thread-safe recovery for transient provider errors.

The budget is shared by analysis workers in a research graph. It limits waiting
and additional transport attempts, not the two search-broadening decisions.
"""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import isfinite
from threading import Lock
from time import sleep, monotonic
import os


def retry_after(exc):
    headers = getattr(getattr(exc, 'response', None), 'headers', {}) or {}
    value = next((v for k, v in headers.items() if str(k).lower() == 'retry-after'), None)
    if value is None:
        return None
    try:
        seconds = float(value)
    except (ValueError, TypeError):
        try:
            when = parsedate_to_datetime(str(value))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            seconds = (when - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return None
    return max(0., seconds) if isfinite(seconds) else None


def env_number(name, default, maximum):
    try:
        value = float(os.getenv(name, str(default)))
        return max(0., min(maximum, value)) if isfinite(value) else default
    except ValueError:
        return default


class RecoveryBudget:
    def __init__(self, seconds=None, attempts=4):
        self.remaining = env_number('GROQ_RECOVERY_WAIT_SECONDS', 30, 120) if seconds is None else seconds
        self.attempts = attempts
        self.lock = Lock()
        self.cooldowns = {}
        self.preferred = None

    def cooldown(self, name, delay):
        if name:
            with self.lock:
                self.cooldowns[name] = max(self.cooldowns.get(name, 0.), monotonic() + delay)

    def delay(self, name):
        with self.lock:
            return max(0., self.cooldowns.get(name, 0.) - monotonic())

    def prefer(self, name):
        with self.lock:
            self.preferred = name

    def preferred_name(self):
        with self.lock:
            return self.preferred

    def reserve(self, delay=0.):
        """Reserve before sleeping/calling; parallel workers cannot overspend."""
        with self.lock:
            if self.attempts <= 0 or not isfinite(delay) or delay < 0 or delay > self.remaining:
                return False
            self.attempts -= 1
            self.remaining -= delay
            return True

    def wait(self, delay):
        if not self.reserve(delay):
            return False
        if delay:
            sleep(delay)
        return True
