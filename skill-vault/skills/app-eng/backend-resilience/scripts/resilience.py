#!/usr/bin/env python3
"""Reference implementation: bounded retry with full jitter and a deadline, Retry-After parsing,
and a circuit breaker with a half-open probe. Stdlib only; copy or import and adapt.

  from resilience import retry_call, CircuitBreaker, parse_retry_after, CircuitOpenError

  breaker = CircuitBreaker(failure_threshold=5, reset_timeout=30.0)
  data = retry_call(lambda: breaker.call(fetch), is_retryable=is_transient, max_attempts=3, deadline=10.0)

Put the breaker inside the retried callable (as above) so an open breaker raises CircuitOpenError,
which is not retryable, and stops the loop immediately.

Run the built-in checks:  python3 resilience.py --self-test
"""
import random
import sys
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

RETRYABLE_STATUS = frozenset({408, 429, 502, 503, 504})   # add 500 only if the dependency documents it as transient


class CircuitOpenError(Exception):
    """Raised without calling the dependency while the breaker is open. Not retryable."""


def parse_retry_after(value, now=None):
    """Seconds to wait from a Retry-After value (delta-seconds or HTTP-date); None if absent or invalid."""
    if value is None:
        return None
    value = str(value).strip()
    if value.isdigit():
        return float(value)
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return max(0.0, (when - now).total_seconds())


def full_jitter(attempt, base, cap, rng=random.random):
    """Delay before retry number `attempt` (1-based): uniform in [0, min(cap, base * 2**(attempt-1))]."""
    return rng() * min(cap, base * (2 ** (attempt - 1)))


def retry_call(fn, *, is_retryable, max_attempts=3, base=0.2, cap=10.0, deadline=None,
               retry_after_of=None, on_retry=None, sleep=time.sleep, clock=time.monotonic, rng=random.random):
    """Call fn() until it succeeds, fails with a non-retryable error, runs out of attempts, or the
    next wait would cross the deadline (seconds from the first call). Re-raises the last error."""
    start = clock()
    attempt = 0
    while True:
        attempt += 1
        try:
            return fn()
        except Exception as exc:
            if isinstance(exc, CircuitOpenError) or attempt >= max_attempts or not is_retryable(exc):
                raise
            delay = full_jitter(attempt, base, cap, rng)
            hinted = retry_after_of(exc) if retry_after_of else None
            if hinted is not None:
                delay = max(delay, hinted)
            if deadline is not None and (clock() - start) + delay >= deadline:
                raise
            if on_retry:
                on_retry(attempt, delay, exc)
            sleep(delay)


class CircuitBreaker:
    """Closed -> open after `failure_threshold` consecutive counted failures; open -> half-open after
    `reset_timeout` seconds; half-open lets `half_open_max_calls` probes through; a probe success
    closes, a probe failure reopens. `counts_as_failure(exc)` decides which errors reflect dependency
    health (timeouts, 5xx), so client errors do not trip the breaker."""

    CLOSED, OPEN, HALF_OPEN = "closed", "open", "half_open"

    def __init__(self, failure_threshold=5, reset_timeout=30.0, half_open_max_calls=1,
                 counts_as_failure=lambda exc: True, clock=time.monotonic, on_state_change=None):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.half_open_max_calls = half_open_max_calls
        self.counts_as_failure = counts_as_failure
        self.clock = clock
        self.on_state_change = on_state_change
        self._lock = threading.Lock()
        self._state = self.CLOSED
        self._failures = 0
        self._opened_at = 0.0
        self._probes = 0

    @property
    def state(self):
        with self._lock:
            self._maybe_half_open()
            return self._state

    def _set(self, state):
        if state != self._state:
            old, self._state = self._state, state
            if self.on_state_change:
                self.on_state_change(old, state)

    def _maybe_half_open(self):
        if self._state == self.OPEN and self.clock() - self._opened_at >= self.reset_timeout:
            self._set(self.HALF_OPEN)
            self._probes = 0

    def call(self, fn):
        with self._lock:
            self._maybe_half_open()
            if self._state == self.OPEN:
                raise CircuitOpenError("circuit open")
            if self._state == self.HALF_OPEN:
                if self._probes >= self.half_open_max_calls:
                    raise CircuitOpenError("circuit half-open, probe in flight")
                self._probes += 1
        try:
            result = fn()
        except Exception as exc:
            with self._lock:
                if self.counts_as_failure(exc):
                    self._failures += 1
                    if self._state == self.HALF_OPEN or self._failures >= self.failure_threshold:
                        self._set(self.OPEN)
                        self._opened_at = self.clock()
                        self._failures = 0
                elif self._state == self.HALF_OPEN:
                    self._probes -= 1          # healthy answer (e.g. 404): free the probe slot
            raise
        with self._lock:
            self._failures = 0
            if self._state == self.HALF_OPEN:
                self._set(self.CLOSED)
        return result


# ---------------------------------------------------------------- self-test

class _Transient(Exception):
    pass


class _Permanent(Exception):
    pass


class _FakeClock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


def _flaky(failures, exc=_Transient):
    state = {"calls": 0}

    def fn():
        state["calls"] += 1
        if state["calls"] <= failures:
            raise exc("boom")
        return "ok"
    return fn, state


def self_test():
    results = []

    def check(label, cond):
        results.append((label, bool(cond)))

    transient = lambda e: isinstance(e, _Transient)

    clk = _FakeClock()
    fn, st = _flaky(2)
    out = retry_call(fn, is_retryable=transient, max_attempts=3, sleep=clk.sleep, clock=clk, rng=lambda: 1.0)
    check("transient, transient, success -> 3 calls", out == "ok" and st["calls"] == 3)
    check("full jitter upper bounds 0.2 s then 0.4 s", clk.sleeps == [0.2, 0.4])

    clk = _FakeClock()
    fn, st = _flaky(5, _Permanent)
    try:
        retry_call(fn, is_retryable=transient, sleep=clk.sleep, clock=clk)
        check("permanent error raises", False)
    except _Permanent:
        check("permanent error -> 1 call, no sleep", st["calls"] == 1 and clk.sleeps == [])

    clk = _FakeClock()
    fn, st = _flaky(10)
    try:
        retry_call(fn, is_retryable=transient, max_attempts=3, sleep=clk.sleep, clock=clk)
    except _Transient:
        check("attempt cap respected", st["calls"] == 3)

    clk = _FakeClock()
    fn, st = _flaky(10)
    try:
        retry_call(fn, is_retryable=transient, max_attempts=10, base=1.0, cap=8.0, deadline=5.0,
                   sleep=clk.sleep, clock=clk, rng=lambda: 1.0)
    except _Transient:
        check("deadline stops before crossing 5 s", clk.t < 5.0 and st["calls"] == 3)

    clk = _FakeClock()
    fn, st = _flaky(1)
    retry_call(fn, is_retryable=transient, sleep=clk.sleep, clock=clk, rng=lambda: 0.0,
               retry_after_of=lambda e: 7.0)
    check("Retry-After honored (7 s)", clk.sleeps == [7.0])

    clk = _FakeClock()
    fn, st = _flaky(1)
    try:
        retry_call(fn, is_retryable=transient, sleep=clk.sleep, clock=clk, deadline=5.0,
                   retry_after_of=lambda e: 30.0)
        check("Retry-After beyond deadline gives up", False)
    except _Transient:
        check("Retry-After beyond deadline gives up", st["calls"] == 1)

    check("parse delta-seconds", parse_retry_after("120") == 120.0)
    now = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    check("parse HTTP-date", parse_retry_after("Thu, 01 Jan 2026 12:00:30 GMT", now=now) == 30.0)
    check("parse garbage -> None", parse_retry_after("soon") is None)

    clk = _FakeClock()
    changes = []
    cb = CircuitBreaker(failure_threshold=3, reset_timeout=10.0, clock=clk,
                        counts_as_failure=transient, on_state_change=lambda a, b: changes.append(b))
    bad, bad_state = _flaky(100)
    for _ in range(3):
        try:
            cb.call(bad)
        except _Transient:
            pass
    check("opens after 3 counted failures", cb.state == CircuitBreaker.OPEN)
    try:
        cb.call(bad)
        check("open breaker fails fast", False)
    except CircuitOpenError:
        check("open breaker fails fast without calling", bad_state["calls"] == 3)

    clientish, _ = _flaky(100, _Permanent)
    cb2 = CircuitBreaker(failure_threshold=2, clock=clk, counts_as_failure=transient)
    for _ in range(5):
        try:
            cb2.call(clientish)
        except _Permanent:
            pass
    check("client errors do not trip the breaker", cb2.state == CircuitBreaker.CLOSED)

    clk.t += 10.0
    check("half-open after reset timeout", cb.state == CircuitBreaker.HALF_OPEN)
    try:
        cb.call(bad)
    except _Transient:
        pass
    check("failed probe reopens", cb.state == CircuitBreaker.OPEN)
    clk.t += 10.0
    good, _ = _flaky(0)
    check("successful probe closes", cb.call(good) == "ok" and cb.state == CircuitBreaker.CLOSED)
    check("state changes reported", changes == ["open", "half_open", "open", "half_open", "closed"])

    clk = _FakeClock()
    cb3 = CircuitBreaker(failure_threshold=1, reset_timeout=1.0, clock=clk, counts_as_failure=transient)
    try:
        cb3.call(bad)
    except _Transient:
        pass
    calls_before = bad_state["calls"]
    try:
        retry_call(lambda: cb3.call(bad), is_retryable=lambda e: True, max_attempts=5, sleep=clk.sleep, clock=clk)
    except CircuitOpenError:
        check("open breaker stops the retry loop", bad_state["calls"] == calls_before and clk.sleeps == [])

    for label, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {label}")
    failed = [label for label, ok in results if not ok]
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        sys.exit(self_test())
    print(__doc__)
    sys.exit(0)
