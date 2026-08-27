from typing import Protocol


class TelephonyProvider(Protocol):
    async def health(self) -> str: ...


class MockTelephonyProvider:
    async def health(self) -> str:
        return "SIMULATED"


class PlivoProvider(MockTelephonyProvider):
    pass


class TwilioProvider(MockTelephonyProvider):
    pass
