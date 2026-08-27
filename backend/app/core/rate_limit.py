from fastapi import Request
from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.exceptions import AppError


async def enforce_rate_limit(request: Request, *, bucket: str, limit: int, window_seconds: int) -> None:
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    identity = request.client.host if request.client else "unknown"
    key = f"rate:{bucket}:{identity}"
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window_seconds)
        if count > limit:
            raise AppError("RATE_LIMITED", "Too many requests", 429)
    except OSError:
        if settings.app_env == "production":
            raise AppError("RATE_LIMIT_UNAVAILABLE", "Rate limiting service unavailable", 503) from None
    finally:
        await redis.aclose()
