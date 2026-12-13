"""Consent-gated, mock-only help with contacting someone the person chose."""

from providers.mock_messaging_provider import MessagingError

DEFAULT_MESSAGE = "I could use some support. Can you get in touch with me when you can?"


def handle(request: dict | None, messenger, adult: bool = False) -> dict | None:
    if not request or not request.get("requested"):
        return None
    contact = str(request.get("name") or "").strip()
    message = str(request.get("message") or DEFAULT_MESSAGE)
    result = {"contact": contact, "message": message, "delivered": False,
              "safety_check_completed": False}
    if not adult:  # a child's own consent is not enough; unknown age is treated the same
        return result | {"status": "not_sent_age_not_confirmed_adult"}
    # Both must be explicit: consent to share, and confirmation of this exact message.
    if request.get("consent") is not True or request.get("confirmed_message") is not True:
        return result | {"status": "not_sent_no_consent"}
    if not contact:
        return result | {"status": "not_sent_no_contact"}
    try:
        messenger.send(contact, message)
    except MessagingError as exc:
        return result | {"status": "failed", "error": str(exc)}
    return result | {"status": "recorded_by_mock_not_delivered"}
