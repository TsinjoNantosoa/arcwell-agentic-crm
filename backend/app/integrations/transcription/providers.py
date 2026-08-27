import asyncio
import ipaddress
import socket
from typing import Protocol
from urllib.parse import urlparse

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


class TranscriptionProvider(Protocol):
    async def transcribe(self, audio_url: str) -> str: ...


class MockTranscriptionProvider:
    async def transcribe(self, audio_url: str) -> str:
        return f"Simulated transcript for {audio_url}"


async def validate_public_audio_url(audio_url: str) -> str:
    settings = get_settings()
    parsed = urlparse(audio_url)
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not hostname or parsed.username or parsed.password:
        raise ValueError("Audio URL must be an authenticated-free HTTPS URL")
    allowed = settings.telephony_recording_host_list
    if allowed and not any(hostname == domain or hostname.endswith(f".{domain}") for domain in allowed):
        raise ValueError("Audio hostname is not in the telephony recording allowlist")
    addresses = await asyncio.get_running_loop().getaddrinfo(hostname, parsed.port or 443, type=socket.SOCK_STREAM)
    if not addresses:
        raise ValueError("Audio hostname did not resolve")
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("Audio hostname resolves to a non-public address")
    return hostname


class OpenAITranscriptionProvider:
    def __init__(self, api_key: str) -> None:
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=api_key, timeout=settings.provider_timeout_seconds, max_retries=2)
        self.max_bytes = settings.max_upload_bytes
        self.timeout = settings.provider_timeout_seconds

    async def transcribe(self, audio_url: str) -> str:
        await validate_public_audio_url(audio_url)
        parsed = urlparse(audio_url)
        chunks: list[bytes] = []
        total = 0
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False) as client:
            async with client.stream("GET", audio_url, headers={"Accept": "audio/*"}) as response:
                response.raise_for_status()
                if 300 <= response.status_code < 400:
                    raise ValueError("Audio redirects are not accepted")
                content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
                if not (content_type.startswith("audio/") or content_type == "application/octet-stream"):
                    raise ValueError("Recording response has an unsupported content type")
                declared = int(response.headers.get("content-length", "0") or 0)
                if declared > self.max_bytes:
                    raise ValueError("Audio file exceeds the configured size limit")
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > self.max_bytes:
                        raise ValueError("Audio file exceeds the configured size limit")
                    chunks.append(chunk)
        filename = parsed.path.rsplit("/", 1)[-1] or "recording.mp3"
        result = await self.client.audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=(filename, b"".join(chunks)))
        return str(result.text)
