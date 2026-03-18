from __future__ import annotations

from task3.fetcher import CustomerContext
from task4.escalation import should_escalate


def make_context(
    *,
    vip: bool = False,
    billing_status: str = "paid",
    data_complete: bool = True,
    repeated_intent: str | None = None,
    repeated_count: int = 0,
) -> CustomerContext:
    complaints = []
    if repeated_intent:
        complaints.extend(
            {"intent": repeated_intent, "status": "resolved", "days_ago": index + 1}
            for index in range(repeated_count)
        )

    return CustomerContext(
        phone="+919999999999",
        crm_data={"is_vip": vip},
        billing_data={"status": billing_status} if billing_status else None,
        ticket_history={"complaints": complaints} if data_complete or complaints else None,
        data_complete=data_complete,
        fetch_time_ms=250.0,
    )


def test_rule_1_low_confidence() -> None:
    """Escalates when model confidence drops below the minimum safe automation threshold."""
    escalate, reason = should_escalate(make_context(), 0.64, 0.1, "billing_dispute")
    assert escalate is True
    assert reason == "low_confidence"


def test_rule_2_angry_customer() -> None:
    """Escalates highly negative sentiment because emotionally charged customers need human handling."""
    escalate, reason = should_escalate(make_context(), 0.90, -0.61, "internet_outage")
    assert escalate is True
    assert reason == "angry_customer"


def test_rule_3_repeat_complaint() -> None:
    """Escalates when the same issue recurs at least three times, signaling failed prior resolution."""
    context = make_context(repeated_intent="internet_outage", repeated_count=3)
    escalate, reason = should_escalate(context, 0.91, 0.0, "internet_outage")
    assert escalate is True
    assert reason == "repeat_complaint"


def test_rule_4_service_cancellation_always_wins() -> None:
    """Escalates cancellation intents regardless of strong confidence because retention actions need humans."""
    escalate, reason = should_escalate(make_context(), 0.99, 0.8, "service_cancellation")
    assert escalate is True
    assert reason == "service_cancellation"


def test_rule_5_vip_with_overdue_billing() -> None:
    """Escalates VIP customers with overdue billing to protect account value and reduce churn risk."""
    context = make_context(vip=True, billing_status="overdue")
    escalate, reason = should_escalate(context, 0.92, 0.0, "billing_dispute")
    assert escalate is True
    assert reason == "vip_overdue"


def test_rule_6_incomplete_data_with_sub_080_confidence() -> None:
    """Escalates when data is missing and confidence is not strong enough to trust automation."""
    context = make_context(data_complete=False, billing_status="")
    escalate, reason = should_escalate(context, 0.79, 0.2, "router_issue")
    assert escalate is True
    assert reason == "incomplete_data_low_confidence"


def test_no_escalation_when_all_signals_are_safe() -> None:
    """Keeps the case with AI when no risk rule fires, preventing unnecessary human handoffs."""
    context = make_context(vip=False, billing_status="paid", data_complete=True)
    escalate, reason = should_escalate(context, 0.88, 0.1, "router_issue")
    assert escalate is False
    assert reason == "auto_handle"


def test_rule_priority_prefers_cancellation_over_other_safe_signals() -> None:
    """Gives the hard-stop cancellation rule precedence even when confidence and sentiment look safe."""
    context = make_context(vip=True, billing_status="paid", data_complete=True)
    escalate, reason = should_escalate(context, 0.95, 0.4, "service_cancellation")
    assert escalate is True
    assert reason == "service_cancellation"
