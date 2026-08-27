import base64
import hashlib
import hmac
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

import app.integrations.telephony.providers as telephony_module
import app.integrations.transcription.providers as transcription_module
from app.integrations.telephony.providers import PlivoProvider, TwilioProvider
from app.integrations.transcription.providers import validate_public_audio_url


def test_twilio_and_plivo_signature_vectors(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(twilio_auth_token="twilio-secret", plivo_auth_token="plivo-secret", app_env="production")
    monkeypatch.setattr(telephony_module, "get_settings", lambda: settings)
    url = "https://arcwell.example/api/v1/webhooks/twilio"
    payload: dict[str, object] = {"CallSid": "CA123", "CallStatus": "completed", "From": "+15550001"}
    canonical = url + "".join(f"{key}{payload[key]}" for key in sorted(payload))
    twilio_signature = base64.b64encode(hmac.new(b"twilio-secret", canonical.encode(), hashlib.sha1).digest()).decode()
    assert TwilioProvider().verify_signature(url, payload, twilio_signature)
    assert not TwilioProvider().verify_signature(url, payload, "invalid")

    plivo_url = "https://arcwell.example/api/v1/webhooks/plivo"
    nonce = "1700000000"
    plivo_signature = base64.b64encode(hmac.new(b"plivo-secret", f"{plivo_url}{nonce}".encode(), hashlib.sha256).digest()).decode()
    assert PlivoProvider().verify_signature(plivo_url, payload, plivo_signature, nonce)
    assert not PlivoProvider().verify_signature(plivo_url, payload, "invalid", nonce)


async def test_twilio_webhook_signature_and_replay(client, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    settings = SimpleNamespace(twilio_auth_token="twilio-secret", plivo_auth_token="plivo-secret", app_env="production")
    monkeypatch.setattr(telephony_module, "get_settings", lambda: settings)
    url = "http://testserver/api/v1/webhooks/twilio"
    payload: dict[str, object] = {"CallSid": "CA-final-123", "CallStatus": "completed", "From": "+15550001", "To": "+15550002"}
    canonical = url + "".join(f"{key}{payload[key]}" for key in sorted(payload))
    signature = base64.b64encode(hmac.new(b"twilio-secret", canonical.encode(), hashlib.sha1).digest()).decode()
    headers = {"content-type": "application/x-www-form-urlencoded", "x-organization-id": "org-arcwell-demo", "x-twilio-signature": signature}
    first = await client.post("/api/v1/webhooks/twilio", content=urlencode(payload), headers=headers)
    second = await client.post("/api/v1/webhooks/twilio", content=urlencode(payload), headers=headers)
    invalid = await client.post("/api/v1/webhooks/twilio", content=urlencode({**payload, "CallSid": "CA-invalid"}), headers={**headers, "x-twilio-signature": "invalid"})
    assert first.status_code == 202 and first.json()["status"] == "ACCEPTED"
    assert second.status_code == 202 and second.json()["status"] == "DUPLICATE"
    assert invalid.status_code == 401


@pytest.mark.anyio
async def test_transcription_blocks_private_network(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(telephony_recording_host_list=["127.0.0.1"])
    monkeypatch.setattr(transcription_module, "get_settings", lambda: settings)
    with pytest.raises(ValueError, match="non-public"):
        await validate_public_audio_url("https://127.0.0.1/recording.mp3")
