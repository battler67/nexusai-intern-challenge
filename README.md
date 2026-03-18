# nexusai-intern-challenge

Submission repo for the Nexus AI internship challenge. The project is structured exactly as requested with `task1/`, `task2/`, `task3/`, `task4/`, and `ANSWERS.md` at the root.

## Project structure

- `task1/`: async AI message handler using the OpenAI API
- `task2/`: PostgreSQL schema, async repository, and analytics query
- `task3/`: sequential vs parallel customer-context fetcher
- `task4/`: escalation decision engine and pytest suite
- `shared/`: env-backed configuration helper

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Update `.env` with your real credentials:

- `OPENAI_API_KEY`
- `OPENAI_MODEL` (optional, defaults to `gpt-4o-mini`)
- `DATABASE_URL`

## Task 1

File: `task1/message_handler.py`

Run the demo:

```bash
python -m task1.message_handler
```

What it does:

- exposes `handle_message(customer_message, customer_id, channel)`
- returns the `MessageResponse` dataclass
- uses a telecom-specific system prompt
- returns an `empty_input` error without calling the API
- treats provider timeout after 10 seconds as a handled error
- retries once after 2 seconds on rate limit
- formats output differently for `voice`, `whatsapp`, and `chat`

## Task 2

Files:

- `task2/schema.sql`
- `task2/repository.py`

Apply the schema with your PostgreSQL client, then use the repository from Python:

```python
import asyncio

from task2.repository import CallRecordRepository, get_lowest_resolution_intents


async def main() -> None:
    repo = CallRecordRepository()
    await repo.save(
        {
            "customer_phone": "+919876543210",
            "channel": "voice",
            "intent_type": "internet_outage",
            "transcript": "Internet is down again.",
            "ai_response": "I am checking the outage in your area.",
            "outcome": "escalated",
            "confidence_score": 0.72,
            "csat_score": None,
            "duration_seconds": 420,
        }
    )
    recent = await repo.get_recent("+919876543210")
    worst_intents = await get_lowest_resolution_intents()
    print(recent)
    print(worst_intents)


asyncio.run(main())
```

## Task 3

File: `task3/fetcher.py`

Run the demo:

```bash
python -m task3.fetcher
```

Expected behavior:

- `fetch_sequential(phone)` waits for each source one by one
- `fetch_parallel(phone)` uses `asyncio.gather(..., return_exceptions=True)`
- billing has a 10% timeout chance
- parallel mode keeps partial results and logs a warning if billing fails
- the merged result is returned as the `CustomerContext` dataclass

Sample timing output from a local run:

```text
Sequential fetch took 829.84 ms
Parallel fetch took 375.05 ms
Speed improvement: 2.21x
```

Why parallel wins: the sequential path pays nearly the sum of all three latencies, while the parallel path pays roughly the slowest single request plus orchestration overhead.

## Task 4

Files:

- `task4/escalation.py`
- `task4/test_escalation.py`

Run tests:

```bash
python -m pytest task4/ -v
```

Conflict handling:

The engine uses deterministic rule priority, not majority voting. Hard-stop business rules win first, so `service_cancellation` escalates even if confidence is `0.90` and sentiment is calm, because retention and account-closing decisions carry higher business risk than normal troubleshooting. After that, safety-oriented signals like low confidence and angry sentiment run before convenience rules such as repeat complaints or VIP billing checks. This keeps the system biased toward controlled escalation whenever automation risk and business risk disagree.

## Notes

- `task4/` tests are independent of the database and API.
- The repo assumes Python 3.11+ and uses async/await throughout.
- If `pytest` is not on your PATH, use `python -m pytest task4/ -v`.
