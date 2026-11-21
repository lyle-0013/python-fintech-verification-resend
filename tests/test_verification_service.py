from src.verification_service import DeliveryState, PaymentEvent, VerificationRequest, decide_resend


def test_stuck_code_is_resendable_only_after_payment_and_risk_checks():
    request = VerificationRequest(
        verification_id="msg-42",
        phone="+15550001111",
        payment_event=PaymentEvent("pay-7", "payment_authorized", 4200),
        delivery=DeliveryState("msg-42", "stuck"),
        risk_action="allow",
    )
    result = decide_resend(request)
    assert (result.decision, result.audit_notification) == ("resend", "verification code resend requested")


def test_review_risk_holds_even_when_delivery_is_stuck():
    request = VerificationRequest("msg-42", "+15550001111", PaymentEvent("pay-7", "payment_authorized", 4200), DeliveryState("msg-42", "stuck"), "review")
    assert decide_resend(request).decision == "hold"
