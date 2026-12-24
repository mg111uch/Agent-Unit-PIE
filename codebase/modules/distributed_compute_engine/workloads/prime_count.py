"""prime_count workload: count primes in [2, limit] deterministically."""

from __future__ import annotations

import time

MIN_LIMIT = 2
MAX_LIMIT = 1_000_000


def validate_limit(limit) -> int:
    """Return a valid limit or raise ValueError with a clear message."""
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError(
            f"limit must be an integer in [{MIN_LIMIT}, {MAX_LIMIT}], got {type(limit).__name__}"
        )
    if limit < MIN_LIMIT or limit > MAX_LIMIT:
        raise ValueError(f"limit {limit} out of range [{MIN_LIMIT}, {MAX_LIMIT}]")
    return limit


def count_primes(limit: int) -> int:
    """Count primes from 2 through ``limit`` inclusive (sieve of Eratosthenes)."""
    limit = validate_limit(limit)
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for candidate in range(2, int(limit**0.5) + 1):
        if sieve[candidate]:
            start = candidate * candidate
            sieve[start : limit + 1 : candidate] = b"\x00" * (((limit - start) // candidate) + 1)
    return sum(sieve)


def run(params: dict) -> dict:
    """Execute prime_count for batch-style ``params`` and return the §12 shape."""
    if not isinstance(params, dict):
        raise ValueError("params must be a JSON object")
    limit = validate_limit(params.get("limit"))
    started = time.perf_counter()
    prime_count = count_primes(limit)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
    return {"limit": limit, "prime_count": prime_count, "elapsed_ms": elapsed_ms}
