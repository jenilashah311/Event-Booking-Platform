import redis
from app.config import settings

# Create a connection pool
pool = redis.ConnectionPool(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    decode_responses=True  # Automatically decode bytes to unicode strings
)

redis_client = redis.Redis(connection_pool=pool)

def get_redis():
    """Dependency provider for Redis client"""
    return redis_client
