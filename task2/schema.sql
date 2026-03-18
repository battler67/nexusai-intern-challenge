CREATE TABLE IF NOT EXISTS call_records (
    id BIGSERIAL PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('voice', 'whatsapp', 'chat')),
    intent_type TEXT NOT NULL,
    transcript TEXT NOT NULL,
    ai_response TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('resolved', 'escalated', 'failed')),
    confidence_score DOUBLE PRECISION NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    csat_score SMALLINT NULL CHECK (csat_score BETWEEN 1 AND 5),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0)
);

CREATE INDEX IF NOT EXISTS idx_call_records_phone_created_at
ON call_records (customer_phone, created_at DESC); -- Supports get_recent(phone) by narrowing on a single customer and returning newest calls quickly.

CREATE INDEX IF NOT EXISTS idx_call_records_created_at
ON call_records (created_at DESC); -- Supports rolling-window analytics such as the last 7 days query without scanning the full table.

CREATE INDEX IF NOT EXISTS idx_call_records_intent_outcome_created_at
ON call_records (intent_type, outcome, created_at DESC); -- Supports intent-level resolution analytics where we filter recent rows and group by intent/outcome.
