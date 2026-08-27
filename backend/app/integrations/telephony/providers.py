import base64
import hashlib
import hmac
from typing import Protocol

from app.core.config import get_settings


class TelephonyProvider(Protocol):
    name: str
    async def health(self) -> str: ...
    def verify_signature(self, url: str, payload: dict[str, object], signature: str, nonce: str | None = None) -> bool: ...
    def normalize_event(self, payload: dict[str, object]) -> dict[str, object]: ...


class MockTelephonyProvider:
    name = "mock"
    async def health(self) -> str:
        return "SIMULATED"

    def verify_signature(self, url: str, payload: dict[str, object], signature: str, nonce: str | None = None) -> bool:
        del url, payload, signature, nonce
        return get_settings().app_env == "test"

    def normalize_event(self, payload: dict[str, object]) -> dict[str, object]:
        return payload


class PlivoProvider(MockTelephonyProvider):
    name = "plivo"

    def verify_signature(self, url: str, payload: dict[str, object], signature: str, nonce: str | None = None) -> bool:
        del payload
        token = get_settings().plivo_auth_token
        if not token or not nonce:
            return False
        digest = hmac.new(token.encode(), f"{url}{nonce}".encode(), hashlib.sha256).digest()
        return hmac.compare_digest(base64.b64encode(digest).decode(), signature)

    def normalize_event(self, payload: dict[str, object]) -> dict[str, object]:
        return {"id": str(payload.get("CallUUID", payload.get("RequestUUID", ""))), "event": str(payload.get("Event", "call.updated")).lower(), "from": payload.get("From"), "to": payload.get("To"), "recording_url": payload.get("RecordUrl"), "duration": payload.get("Duration"), "raw": payload}


class TwilioProvider(MockTelephonyProvider):
    name = "twilio"

    def verify_signature(self, url: str, payload: dict[str, object], signature: str, nonce: str | None = None) -> bool:
        del nonce
        token = get_settings().twilio_auth_token
        if not token:
            return False
        canonical = url + "".join(f"{key}{payload[key]}" for key in sorted(payload))
        digest = hmac.new(token.encode(), canonical.encode(), hashlib.sha1).digest()
        return hmac.compare_digest(base64.b64encode(digest).decode(), signature)

    def normalize_event(self, payload: dict[str, object]) -> dict[str, object]:
        return {"id": str(payload.get("CallSid", payload.get("RecordingSid", ""))), "event": f"call.{str(payload.get('CallStatus', 'updated')).lower()}", "from": payload.get("From"), "to": payload.get("To"), "recording_url": payload.get("RecordingUrl"), "duration": payload.get("CallDuration"), "raw": payload}


def get_telephony_provider(name: str) -> TelephonyProvider:
    if name == "plivo":
        return PlivoProvider()
    if name == "twilio":
        return TwilioProvider()
    return MockTelephonyProvider()
