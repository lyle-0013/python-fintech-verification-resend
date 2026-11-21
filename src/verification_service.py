"""Fintech verification-code workflow with an audit-friendly decision record."""

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class PaymentEvent:
    payment_id: str
    event_type: str
    amount_minor: int


@dataclass(frozen=True)
class DeliveryState:
    message_id: str
    status: str
    events: tuple[Mapping[str, Any], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class VerificationRequest:
    verification_id: str
    phone: str
    payment_event: PaymentEvent
    delivery: DeliveryState
    risk_action: str


@dataclass(frozen=True)
class ResendResult:
    decision: str
    reason: str
    audit_notification: str
    message_id: str


def decide_resend(request: VerificationRequest) -> ResendResult:
    """Make the resend decision before any external write."""
    if request.payment_event.event_type != "payment_authorized":
        return ResendResult("hold", "payment event is not authorized", "verification held", request.delivery.message_id)
    if request.risk_action != "allow":
        return ResendResult("hold", "risk action requires review", "verification held for review", request.delivery.message_id)
    if request.delivery.status not in {"stuck", "undelivered"}:
        return ResendResult("hold", "delivery is already progressing", "no resend issued", request.delivery.message_id)
    return ResendResult("resend", "delivery is stuck and risk allows a retry", "verification code resend requested", request.delivery.message_id)


class VerificationService:
    def __init__(self, client: Any):
        self.client = client

    def inspect_and_resend(self, request: VerificationRequest) -> ResendResult:
        decision = decide_resend(request)
        if decision.decision == "resend":
            self.client.resend_sms(request.verification_id)
        return decision
