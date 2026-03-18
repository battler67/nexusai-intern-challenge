from __future__ import annotations

from typing import Any

import asyncpg

from shared.config import settings


LOW_RESOLUTION_INTENTS_SQL = """
SELECT
    intent_type,
    AVG(CASE WHEN outcome = 'resolved' THEN 1.0 ELSE 0.0 END) AS resolution_rate,
    AVG(csat_score) FILTER (WHERE csat_score IS NOT NULL) AS average_csat
FROM call_records
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY intent_type
ORDER BY resolution_rate ASC, COUNT(*) DESC
LIMIT 5;
""".strip()


class CallRecordRepository:
    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or settings.database_url

    def _require_database_url(self) -> str:
        if not self._database_url:
            raise RuntimeError(
                "DATABASE_URL is missing. Add it to the environment before using the repository."
            )
        return self._database_url

    async def save(self, call_data: dict[str, Any]) -> dict[str, Any]:
        query = """
        INSERT INTO call_records (
            customer_phone,
            channel,
            intent_type,
            transcript,
            ai_response,
            outcome,
            confidence_score,
            csat_score,
            created_at,
            duration_seconds
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, COALESCE($9, NOW()), $10)
        RETURNING
            id,
            customer_phone,
            channel,
            intent_type,
            transcript,
            ai_response,
            outcome,
            confidence_score,
            csat_score,
            created_at,
            duration_seconds;
        """
        conn = await asyncpg.connect(self._require_database_url())
        try:
            row = await conn.fetchrow(
                query,
                call_data["customer_phone"],
                call_data["channel"],
                call_data["intent_type"],
                call_data["transcript"],
                call_data["ai_response"],
                call_data["outcome"],
                call_data["confidence_score"],
                call_data.get("csat_score"),
                call_data.get("created_at"),
                call_data["duration_seconds"],
            )
            return dict(row)
        finally:
            await conn.close()

    async def get_recent(self, phone: str, limit: int = 5) -> list[dict[str, Any]]:
        query = """
        SELECT
            id,
            customer_phone,
            channel,
            intent_type,
            transcript,
            ai_response,
            outcome,
            confidence_score,
            csat_score,
            created_at,
            duration_seconds
        FROM call_records
        WHERE customer_phone = $1
        ORDER BY created_at DESC
        LIMIT $2;
        """
        conn = await asyncpg.connect(self._require_database_url())
        try:
            rows = await conn.fetch(query, phone, limit)
            return [dict(row) for row in rows]
        finally:
            await conn.close()


async def get_lowest_resolution_intents(
    database_url: str | None = None,
) -> list[dict[str, Any]]:
    resolved_database_url = database_url or settings.database_url
    if not resolved_database_url:
        raise RuntimeError(
            "DATABASE_URL is missing. Add it to the environment before running analytics queries."
        )
    conn = await asyncpg.connect(resolved_database_url)
    try:
        rows = await conn.fetch(LOW_RESOLUTION_INTENTS_SQL)
        return [dict(row) for row in rows]
    finally:
        await conn.close()
