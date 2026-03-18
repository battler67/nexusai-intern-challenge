from __future__ import annotations

import asyncio
import json
import re
from dataclasses import asdict, dataclass
from typing import Literal

from openai import APITimeoutError, AsyncOpenAI, RateLimitError

from shared.config import settings


Channel = Literal["voice", "whatsapp", "chat"]

SYSTEM_PROMPT = """
You are NexusTel's frontline telecom support agent for broadband, mobile, billing, outage,
and account-management questions.

Your job:
- Identify the customer's likely issue and answer like a real telecom support specialist.
- Be calm, direct, and accountable. Never sound generic or overly cheerful.
- If the customer describes a service outage, billing problem, SIM issue, plan change, or
  cancellation request, acknowledge the operational impact before offering next steps.
- Prefer concrete actions a support workflow could take: check outage, verify payment status,
  update account, troubleshoot device, or escalate to a human agent.
- Keep the answer channel-aware:
  - voice: maximum 2 sentences, short enough to be spoken naturally.
  - whatsapp: concise but readable, may use short bullets or numbered next steps if helpful.
  - chat: can be more detailed, but still practical and support-focused.
- If the issue is sensitive, high-risk, or requires human approval, recommend escalation.

Return strict JSON with these keys only:
response_text: string
confidence: float between 0 and 1
suggested_action: string chosen from "answer", "follow_up_question", "check_outage",
"billing_review", "technical_troubleshooting", "escalate_to_human"
""".strip()


@dataclass(slots=True)
class MessageResponse:
    response_text: str
    confidence: float
    suggested_action: str
    channel_formatted_response: str
    error: str | None


def _empty_input_response() -> MessageResponse:
    return MessageResponse(
        response_text="",
        confidence=0.0,
        suggested_action="follow_up_question",
        channel_formatted_response="Please share your issue so I can help.",
        error="empty_input",
    )


def _format_for_channel(response_text: str, suggested_action: str, channel: Channel) -> str:
    if channel == "voice":
        return response_text.strip()
    if channel == "whatsapp":
        return (
            f"{response_text.strip()}\n\n"
            f"Suggested next step: {suggested_action.replace('_', ' ')}"
        )
    return (
        f"{response_text.strip()}\n\n"
        f"Recommended action for the agent workflow: {suggested_action.replace('_', ' ')}."
    )


def _clamp_confidence(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _normalize_response_text(response_text: str, channel: Channel) -> str:
    normalized = " ".join(response_text.split()).strip()
    if channel != "voice":
        return normalized

    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", normalized)
        if sentence.strip()
    ]
    return " ".join(sentences[:2]) if sentences else normalized


async def _call_llm(
    client: AsyncOpenAI,
    customer_message: str,
    customer_id: str,
    channel: Channel,
) -> dict:
    completion = await client.chat.completions.create(
        model=settings.openai_model,
        timeout=10.0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Create a telecom support response for this interaction.\n"
                    f"customer_id: {customer_id}\n"
                    f"channel: {channel}\n"
                    "Constraints:\n"
                    "- Keep channel requirements exactly.\n"
                    "- Mention escalation only if warranted by the issue.\n"
                    "- Do not invent account-specific facts.\n"
                    f"customer_message: {customer_message}"
                ),
            },
        ],
    )
    content = completion.choices[0].message.content or "{}"
    return json.loads(content)


async def handle_message(
    customer_message: str,
    customer_id: str,
    channel: Channel,
) -> MessageResponse:
    if channel not in {"voice", "whatsapp", "chat"}:
        raise ValueError("channel must be one of: voice, whatsapp, chat")

    if not customer_message or customer_message.strip() == "":
        return _empty_input_response()
    if not settings.openai_api_key:
        return MessageResponse(
            response_text="",
            confidence=0.0,
            suggested_action="escalate_to_human",
            channel_formatted_response="OPENAI_API_KEY is missing. Add it to the environment before using the AI handler.",
            error="missing_api_key",
        )

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    try:
        payload = await _call_llm(client, customer_message, customer_id, channel)
    except RateLimitError:
        await asyncio.sleep(2)
        try:
            payload = await _call_llm(client, customer_message, customer_id, channel)
        except RateLimitError:
            return MessageResponse(
                response_text="",
                confidence=0.0,
                suggested_action="escalate_to_human",
                channel_formatted_response="Support is busy right now. Please retry or route to a human agent.",
                error="rate_limit",
            )
        except APITimeoutError:
            return MessageResponse(
                response_text="",
                confidence=0.0,
                suggested_action="escalate_to_human",
                channel_formatted_response="I could not complete the request in time. Please connect the customer to an agent.",
                error="timeout",
            )
    except APITimeoutError:
        return MessageResponse(
            response_text="",
            confidence=0.0,
            suggested_action="escalate_to_human",
            channel_formatted_response="I could not complete the request in time. Please connect the customer to an agent.",
            error="timeout",
        )
    except Exception as exc:  # pragma: no cover
        return MessageResponse(
            response_text="",
            confidence=0.0,
            suggested_action="escalate_to_human",
            channel_formatted_response="The AI handler failed unexpectedly. Please route to a human agent.",
            error=f"unexpected_error:{type(exc).__name__}",
        )

    response_text = _normalize_response_text(str(payload.get("response_text", "")).strip(), channel)
    confidence = _clamp_confidence(payload.get("confidence", 0.0))
    suggested_action = str(payload.get("suggested_action", "follow_up_question")).strip()

    return MessageResponse(
        response_text=response_text,
        confidence=confidence,
        suggested_action=suggested_action,
        channel_formatted_response=_format_for_channel(response_text, suggested_action, channel),
        error=None,
    )


async def _demo() -> None:
    result = await handle_message(
        customer_message="My internet has been down since morning and rebooting did not help.",
        customer_id="cust_1024",
        channel="chat",
    )
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    asyncio.run(_demo())
