import redis
import fakeredis
from app.core.config import settings

_redis_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        if settings.redis_url.startswith("fake://") or settings.use_fake_redis:
            _redis_client = fakeredis.FakeRedis(decode_responses=True)
        else:
            _redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def check_redis() -> bool:
    try:
        client = get_redis()
        return client.ping()
    except Exception:
        return False
