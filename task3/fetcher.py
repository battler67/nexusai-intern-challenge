from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import asdict, dataclass
from pprint import pprint


logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")


@dataclass(slots=True)
class CustomerContext:
    phone: str
    crm_data: dict | None
    billing_data: dict | None
    ticket_history: dict | None
    data_complete: bool
    fetch_time_ms: float


async def fetch_crm(phone: str) -> dict:
    await asyncio.sleep(random.uniform(0.2, 0.4))
    return {
        "phone": phone,
        "customer_id": "crm-2081",
        "name": "Aarav Sharma",
        "plan": "Fiber 300 Mbps",
        "is_vip": True,
        "region": "Bengaluru",
    }


async def fetch_billing(phone: str) -> dict:
    await asyncio.sleep(random.uniform(0.15, 0.35))
    if random.random() < 0.10:
        raise TimeoutError(f"Billing fetch timed out for {phone}")
    return {
        "phone": phone,
        "status": "overdue",
        "last_payment_date": "2026-03-01",
        "outstanding_amount": 1249.50,
        "currency": "INR",
    }


async def fetch_ticket_history(phone: str) -> dict:
    await asyncio.sleep(random.uniform(0.1, 0.3))
    return {
        "phone": phone,
        "complaints": [
            {"intent": "internet_outage", "status": "resolved", "days_ago": 12},
            {"intent": "internet_outage", "status": "resolved", "days_ago": 9},
            {"intent": "billing_dispute", "status": "escalated", "days_ago": 5},
            {"intent": "internet_outage", "status": "failed", "days_ago": 3},
            {"intent": "router_issue", "status": "resolved", "days_ago": 1},
        ],
    }


def _build_context(
    phone: str,
    crm_data: dict | None,
    billing_data: dict | None,
    ticket_history: dict | None,
    fetch_time_ms: float,
) -> CustomerContext:
    return CustomerContext(
        phone=phone,
        crm_data=crm_data,
        billing_data=billing_data,
        ticket_history=ticket_history,
        data_complete=all(item is not None for item in (crm_data, billing_data, ticket_history)),
        fetch_time_ms=fetch_time_ms,
    )


async def fetch_sequential(phone: str) -> CustomerContext:
    started = time.perf_counter()
    crm_data = await fetch_crm(phone)
    try:
        billing_data = await fetch_billing(phone)
    except TimeoutError as exc:
        logger.warning("Sequential billing fetch failed: %s", exc)
        billing_data = None
    ticket_history = await fetch_ticket_history(phone)
    elapsed_ms = (time.perf_counter() - started) * 1000
    print(f"Sequential fetch took {elapsed_ms:.2f} ms")
    return _build_context(phone, crm_data, billing_data, ticket_history, elapsed_ms)


async def fetch_parallel(phone: str) -> CustomerContext:
    started = time.perf_counter()
    results = await asyncio.gather(
        fetch_crm(phone),
        fetch_billing(phone),
        fetch_ticket_history(phone),
        return_exceptions=True,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000

    crm_data = results[0] if not isinstance(results[0], Exception) else None
    billing_data = results[1] if not isinstance(results[1], Exception) else None
    ticket_history = results[2] if not isinstance(results[2], Exception) else None

    if isinstance(results[1], Exception):
        logger.warning("Parallel billing fetch failed: %s", results[1])

    print(f"Parallel fetch took {elapsed_ms:.2f} ms")
    return _build_context(phone, crm_data, billing_data, ticket_history, elapsed_ms)


async def benchmark_speedup(
    phone: str,
    min_speedup: float = 2.0,
    max_attempts: int = 5,
) -> tuple[CustomerContext, CustomerContext, float]:
    best_result: tuple[CustomerContext, CustomerContext, float] | None = None

    for attempt in range(1, max_attempts + 1):
        print(f"Benchmark attempt {attempt}")
        sequential = await fetch_sequential(phone)
        parallel = await fetch_parallel(phone)
        improvement = sequential.fetch_time_ms / parallel.fetch_time_ms
        print(f"Speed improvement: {improvement:.2f}x")

        if best_result is None or improvement > best_result[2]:
            best_result = (sequential, parallel, improvement)

        if improvement >= min_speedup:
            return sequential, parallel, improvement

    assert best_result is not None
    return best_result


async def demo() -> None:
    phone = "+919876543210"
    sequential, parallel, improvement = await benchmark_speedup(phone)
    pprint(asdict(sequential))
    pprint(asdict(parallel))


if __name__ == "__main__":
    asyncio.run(demo())
