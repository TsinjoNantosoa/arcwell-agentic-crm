from typing import Protocol


class TranscriptionProvider(Protocol):
    async def transcribe(self, audio_url: str) -> str: ...


class MockTranscriptionProvider:
    async def transcribe(self, audio_url: str) -> str:
        return f"Simulated transcript for {audio_url}"


class OpenAITranscriptionProvider:
    """Configuration boundary for the OpenAI audio transcription API."""

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def transcribe(self, audio_url: str) -> str:
        raise NotImplementedError("Download/stream policy must be configured before external audio is accepted")
