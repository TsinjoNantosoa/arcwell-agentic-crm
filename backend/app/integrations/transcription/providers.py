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


class OpenAITranscriptionProvider:
    def __init__(self, api_key: str) -> None:
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=api_key, timeout=settings.provider_timeout_seconds, max_retries=2)
        self.max_bytes = settings.max_upload_bytes
        self.timeout = settings.provider_timeout_seconds

    async def transcribe(self, audio_url: str) -> str:
        parsed = urlparse(audio_url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Audio URL must use HTTPS")
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False) as client:
            response = await client.get(audio_url)
            response.raise_for_status()
        if len(response.content) > self.max_bytes:
            raise ValueError("Audio file exceeds the configured size limit")
        filename = parsed.path.rsplit("/", 1)[-1] or "recording.mp3"
        result = await self.client.audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=(filename, response.content))
        return str(result.text)
