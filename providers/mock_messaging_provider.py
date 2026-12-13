"""Records a proposed message locally. Nothing is ever sent."""

import json
from pathlib import Path


class MessagingError(Exception):
    pass


class MockMessagingProvider:
    def __init__(self, outbox: Path, fail: bool = False):
        self.outbox = Path(outbox)
        self.fail = fail

    def send(self, contact: str, message: str) -> dict:
        if self.fail:
            raise MessagingError("simulated messaging failure")
        self.outbox.parent.mkdir(parents=True, exist_ok=True)
        with self.outbox.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"to": contact, "message": message}) + "\n")
        return {"status": "recorded_by_mock", "delivered": False, "response_received": False}
