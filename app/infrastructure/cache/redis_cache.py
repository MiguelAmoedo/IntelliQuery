import json
from typing import Optional, Any, List
from datetime import timedelta

import redis.asyncio as redis

from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class RedisCache:
    """Cliente Redis para caching e pub/sub."""

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or settings.REDIS_URL
        self._redis: Optional[redis.Redis] = None

    async def connect(self):
        """Estabelece conexão com Redis."""
        self._redis = await redis.from_url(
            self.redis_url, encoding="utf-8", decode_responses=True
        )
        logger.info("Redis connection established")

    async def disconnect(self):
        """Fecha conexão com Redis."""
        if self._redis:
            await self._redis.close()
            logger.info("Redis connection closed")

    async def get(self, key: str) -> Optional[Any]:
        """Obtém valor do cache."""
        if not self._redis:
            return None

        try:
            value = await self._redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("Redis get error", key=key, error=str(e))
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """Define valor no cache."""
        if not self._redis:
            return False

        try:
            serialized = json.dumps(value, default=str)
            ttl = ttl or settings.REDIS_CACHE_TTL
            await self._redis.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error("Redis set error", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        """Remove valor do cache."""
        if not self._redis:
            return False

        try:
            await self._redis.delete(key)
            return True
        except Exception as e:
            logger.error("Redis delete error", key=key, error=str(e))
            return False

    async def exists(self, key: str) -> bool:
        """Verifica se chave existe."""
        if not self._redis:
            return False

        try:
            return await self._redis.exists(key) > 0
        except Exception as e:
            logger.error("Redis exists error", key=key, error=str(e))
            return False

    async def publish(self, channel: str, message: Any) -> bool:
        """Publica mensagem em canal."""
        if not self._redis:
            return False

        try:
            serialized = json.dumps(message, default=str) if not isinstance(message, str) else message
            await self._redis.publish(channel, serialized)
            return True
        except Exception as e:
            logger.error("Redis publish error", channel=channel, error=str(e))
            return False

    async def subscribe(self, channel: str):
        """Retorna pubsub para assinatura."""
        if not self._redis:
            return None

        try:
            pubsub = self._redis.pubsub()
            await pubsub.subscribe(channel)
            return pubsub
        except Exception as e:
            logger.error("Redis subscribe error", channel=channel, error=str(e))
            return None

    async def clear_pattern(self, pattern: str) -> int:
        """Remove chaves que correspondem ao padrão."""
        if not self._redis:
            return 0

        try:
            keys = await self._redis.keys(pattern)
            if keys:
                await self._redis.delete(*keys)
            return len(keys)
        except Exception as e:
            logger.error("Redis clear pattern error", pattern=pattern, error=str(e))
            return 0


# Instância global
cache = RedisCache()
