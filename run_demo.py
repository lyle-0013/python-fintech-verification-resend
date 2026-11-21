import os

from src.infrai_client import InfraiClient
from src.verification_service import DeliveryState, PaymentEvent, VerificationRequest, VerificationService


def main() -> None:
    message_id = os.environ["VERIFICATION_MESSAGE_ID"]
    request = VerificationRequest(
        verification_id=message_id,
        phone=os.environ["VERIFICATION_PHONE"],
        payment_event=PaymentEvent(os.environ["PAYMENT_ID"], "payment_authorized", int(os.environ["PAYMENT_AMOUNT_MINOR"])),
        delivery=DeliveryState(message_id, os.environ.get("DELIVERY_STATUS", "stuck")),
        risk_action=os.environ.get("RISK_ACTION", "allow"),
    )
    client = InfraiClient()
    delivery_events = client.sms_events(message_id)
    request = VerificationRequest(request.verification_id, request.phone, request.payment_event, DeliveryState(message_id, request.delivery.status, tuple(delivery_events or [])), request.risk_action)
    result = VerificationService(client).inspect_and_resend(request)
    print({"decision": result.decision, "reason": result.reason, "audit_notification": result.audit_notification, "message_id": result.message_id})


if __name__ == "__main__":
    main()
