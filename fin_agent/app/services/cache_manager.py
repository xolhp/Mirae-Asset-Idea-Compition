"""
3-Layer Smart Cache Manager for performance optimization
"""
import asyncio
import time
import json
from typing import Any, Optional, Dict
from dataclasses import dataclass, asdict

import structlog

logger = structlog.get_logger()

@dataclass
class CacheItem:
    """Cache item with metadata"""
    value: Any
    timestamp: float
    ttl: int
    hit_count: int = 0
    
    def is_expired(self) -> bool:
        return time.time() - self.timestamp > self.ttl
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class CacheManager:
    """
    3-Layer caching system for optimal performance:
    - L1: Ultra-fast cache (10 seconds TTL)
    - L2: Fast cache (60 seconds TTL) 
    - L3: Standard cache (300 seconds TTL)
    """
    
    def __init__(self):
        self.l1_cache: Dict[str, CacheItem] = {}  # 10s TTL
        self.l2_cache: Dict[str, CacheItem] = {}  # 1min TTL
        self.l3_cache: Dict[str, CacheItem] = {}  # 5min TTL
        
        self.stats = {
            "l1_hits": 0,
            "l2_hits": 0,
            "l3_hits": 0,
            "misses": 0,
            "total_requests": 0
        }
        
        self.cleanup_task: Optional[asyncio.Task] = None
    
    async def initialize(self):
        """Initialize cache manager"""
        # Start background cleanup task
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("✅ Cache Manager initialized with 3-layer architecture")
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for cache manager"""
        l1_size = len(self.l1_cache)
        l2_size = len(self.l2_cache) 
        l3_size = len(self.l3_cache)
        
        total_requests = self.stats["total_requests"]
        hit_rate = 0.0
        if total_requests > 0:
            total_hits = sum([
                self.stats["l1_hits"],
                self.stats["l2_hits"], 
                self.stats["l3_hits"]
            ])
            hit_rate = (total_hits / total_requests) * 100
        
        return {
            "healthy": True,
            "status": "operational",
            "cache_sizes": {
                "l1": l1_size,
                "l2": l2_size,
                "l3": l3_size,
                "total": l1_size + l2_size + l3_size
            },
            "hit_rate_percent": round(hit_rate, 2),
            "stats": self.stats.copy()
        }
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache with 3-layer lookup
        Returns None if not found or expired
        """
        self.stats["total_requests"] += 1
        
        # L1 Cache check (fastest)
        if key in self.l1_cache:
            item = self.l1_cache[key]
            if not item.is_expired():
                item.hit_count += 1
                self.stats["l1_hits"] += 1
                logger.debug("Cache L1 hit", key=key)
                return item.value
            else:
                del self.l1_cache[key]
        
        # L2 Cache check
        if key in self.l2_cache:
            item = self.l2_cache[key]
            if not item.is_expired():
                item.hit_count += 1
                self.stats["l2_hits"] += 1
                
                # Promote to L1 for frequently accessed items
                if item.hit_count >= 3:
                    await self.set_l1(key, item.value)
                
                logger.debug("Cache L2 hit", key=key)
                return item.value
            else:
                del self.l2_cache[key]
        
        # L3 Cache check
        if key in self.l3_cache:
            item = self.l3_cache[key]
            if not item.is_expired():
                item.hit_count += 1
                self.stats["l3_hits"] += 1
                
                # Promote to L2 for accessed items
                await self.set_l2(key, item.value)
                
                logger.debug("Cache L3 hit", key=key)
                return item.value
            else:
                del self.l3_cache[key]
        
        # Cache miss
        self.stats["misses"] += 1
        logger.debug("Cache miss", key=key)
        return None
    
    async def set_l1(self, key: str, value: Any) -> None:
        """Set value in L1 cache (10 seconds TTL)"""
        self.l1_cache[key] = CacheItem(
            value=value,
            timestamp=time.time(),
            ttl=10
        )
        logger.debug("Set L1 cache", key=key)
    
    async def set_l2(self, key: str, value: Any) -> None:
        """Set value in L2 cache (60 seconds TTL)"""
        self.l2_cache[key] = CacheItem(
            value=value,
            timestamp=time.time(),
            ttl=60
        )
        logger.debug("Set L2 cache", key=key)
    
    async def set_l3(self, key: str, value: Any) -> None:
        """Set value in L3 cache (300 seconds TTL)"""
        self.l3_cache[key] = CacheItem(
            value=value,
            timestamp=time.time(),
            ttl=300
        )
        logger.debug("Set L3 cache", key=key)
    
    async def set(self, key: str, value: Any, tier: str = "l2") -> None:
        """Set value in specified cache tier"""
        if tier == "l1":
            await self.set_l1(key, value)
        elif tier == "l2":
            await self.set_l2(key, value)
        elif tier == "l3":
            await self.set_l3(key, value)
        else:
            raise ValueError(f"Invalid cache tier: {tier}")
    
    async def delete(self, key: str) -> None:
        """Delete key from all cache layers"""
        if key in self.l1_cache:
            del self.l1_cache[key]
        if key in self.l2_cache:
            del self.l2_cache[key]
        if key in self.l3_cache:
            del self.l3_cache[key]
        
        logger.debug("Cache key deleted", key=key)
    
    async def clear(self, tier: Optional[str] = None) -> None:
        """Clear cache(s)"""
        if tier == "l1" or tier is None:
            self.l1_cache.clear()
        if tier == "l2" or tier is None:
            self.l2_cache.clear()
        if tier == "l3" or tier is None:
            self.l3_cache.clear()
        
        if tier is None:
            self.stats = {
                "l1_hits": 0,
                "l2_hits": 0,
                "l3_hits": 0,
                "misses": 0,
                "total_requests": 0
            }
        
        logger.info("Cache cleared", tier=tier or "all")
    
    def get_cache_key(self, prefix: str, **kwargs) -> str:
        """Generate cache key from parameters"""
        # Sort kwargs for consistent key generation
        sorted_params = sorted(kwargs.items())
        param_str = json.dumps(sorted_params, sort_keys=True)
        return f"{prefix}:{hash(param_str)}"
    
    async def get_or_set(self, key: str, fetch_func, tier: str = "l2", *args, **kwargs) -> Any:
        """
        Get from cache or fetch and set if not found
        
        Args:
            key: Cache key
            fetch_func: Async function to fetch data if cache miss
            tier: Cache tier to store in
            *args, **kwargs: Arguments for fetch_func
        """
        # Try to get from cache first
        cached_value = await self.get(key)
        if cached_value is not None:
            return cached_value
        
        # Cache miss - fetch new data
        try:
            if asyncio.iscoroutinefunction(fetch_func):
                fresh_value = await fetch_func(*args, **kwargs)
            else:
                fresh_value = fetch_func(*args, **kwargs)
            
            # Store in cache
            await self.set(key, fresh_value, tier)
            
            return fresh_value
            
        except Exception as e:
            logger.error("Error in cache get_or_set", key=key, error=str(e))
            raise
    
    async def _cleanup_loop(self):
        """Background task to clean up expired cache items"""
        while True:
            try:
                await asyncio.sleep(30)  # Run every 30 seconds
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in cache cleanup", error=str(e))
    
    async def _cleanup_expired(self):
        """Remove expired items from all cache layers"""
        current_time = time.time()
        
        # Clean L1 cache
        expired_l1 = [
            key for key, item in self.l1_cache.items()
            if current_time - item.timestamp > item.ttl
        ]
        for key in expired_l1:
            del self.l1_cache[key]
        
        # Clean L2 cache
        expired_l2 = [
            key for key, item in self.l2_cache.items()
            if current_time - item.timestamp > item.ttl
        ]
        for key in expired_l2:
            del self.l2_cache[key]
        
        # Clean L3 cache
        expired_l3 = [
            key for key, item in self.l3_cache.items()
            if current_time - item.timestamp > item.ttl
        ]
        for key in expired_l3:
            del self.l3_cache[key]
        
        if expired_l1 or expired_l2 or expired_l3:
            logger.debug(
                "Cache cleanup completed",
                l1_expired=len(expired_l1),
                l2_expired=len(expired_l2),
                l3_expired=len(expired_l3)
            )
    
    async def cleanup(self):
        """Cleanup cache manager"""
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        await self.clear()
        logger.info("Cache Manager cleanup completed")