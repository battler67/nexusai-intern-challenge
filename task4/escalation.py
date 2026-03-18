from __future__ import annotations

from collections import Counter

from task3.fetcher import CustomerContext


def should_escalate(
    customer_context: CustomerContext,
    confidence_score: float,
    sentiment_score: float,
    intent: str,
) -> tuple[bool, str]:
    complaints = (customer_context.ticket_history or {}).get("complaints", [])
    repeat_count = Counter(item.get("intent") for item in complaints)
    is_vip = bool((customer_context.crm_data or {}).get("is_vip"))
    billing_status = (customer_context.billing_data or {}).get("status")

    if intent == "service_cancellation":
        return True, "service_cancellation"
    if confidence_score < 0.65:
        return True, "low_confidence"
    if sentiment_score < -0.6:
        return True, "angry_customer"
    if repeat_count.get(intent, 0) >= 3:
        return True, "repeat_complaint"
    if is_vip and billing_status == "overdue":
        return True, "vip_overdue"
    if customer_context.data_complete is False and confidence_score < 0.80:
        return True, "incomplete_data_low_confidence"
    return False, "auto_handle"
