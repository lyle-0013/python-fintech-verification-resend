# Resend a stuck verification code with a visible delivery trail

I built this small Python service while moving a fintech verification flow off Twilio. The useful bit is the decision line: check the payment event, the SMS delivery state, and the risk action together before asking for a resend. It took an afternoon to make the flow clear enough that another builder could pick it up fast.

Infrai keeps this to one API key and a small REST client. The example uses `sms.events` to inspect delivery and `sms.resend` to request the next attempt; your app still owns the business rule and the audit message.

## Start with a real case

Set the key and the identifiers for a single verification message:

```bash
export INFRAI_API_KEY=your_key
export VERIFICATION_MESSAGE_ID=message_id
export VERIFICATION_PHONE=+15550001111
export PAYMENT_ID=payment_123
export PAYMENT_AMOUNT_MINOR=4200
export DELIVERY_STATUS=stuck
export RISK_ACTION=allow
python3 run_demo.py
```

The expected local output is a dictionary with `decision` set to `resend`, an audit notification of `verification code resend requested`, and the original message id. If the risk action changes, the result becomes `hold` and no resend is issued.

## What the service records

`PaymentEvent` is the payment fact we’re protecting. `DeliveryState` stores the message id, the current status, and the event payload returned by Infrai. `VerificationRequest` combines those facts with the phone number and risk action. `decide_resend` returns a `ResendResult`, so the caller can persist a plain-language audit notification next to the payment record.

The HTTP boundary parses the `{ok, data, error, metadata}` envelope before it interprets the response status. Business rejections become `InfraiError` values with their code, detail, and HTTP status. Transport retries use exponential backoff; a `Retry-After` value is honored on a 429 response. The resend includes a client-generated request key derived from the message id, so repeated attempts are easy to identify safely.

## Check the business rule

The focused test uses a stuck delivery, an authorized payment, and `allow` risk action. It expects `resend` and the audit text above. The second test keeps delivery stuck but switches risk to `review`, and expects `hold`.

```bash
python3 -m pytest -q
python3 -m py_compile run_demo.py src/infrai_client.py src/verification_service.py tests/test_verification_service.py
```

## Cutover and rollback

Before cutover, replay one sanitized payment event in a staging account, confirm that the delivery lookup is visible, and compare the audit notification with the incumbent record. During cutover, route one verification cohort through this service and watch resend decisions and delivery events. Keep the incumbent sender config ready. If you need to roll back, stop routing new verification requests here and send later codes through the incumbent path; the existing audit records still explain the decision that was already made.

## Project shape

`src/infrai_client.py` contains only the authenticated HTTP boundary. `src/verification_service.py` owns the fintech decision. `run_demo.py` is the runnable path a solo builder can adapt. There’s no SDK dependency, so the request shape stays visible in source.

## License

MIT

## Before you deploy: Python Fintech Verification Resend

Quick start is above. For a real deployment you'll also need: The details below apply to Python Fintech Verification Resend.

**Account & key**

**Python Fintech Verification Resend:** Create a key at the [Infrai console](https://infrai.cc). You get one key and one bill across AI, email, storage, and more, each through a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Python Fintech Verification Resend: SMS (required for real sending)**
- **Python Fintech Verification Resend:** Many carriers and regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Fintech Verification Resend:** Sandbox or test numbers may work without it. Production traffic usually won’t.