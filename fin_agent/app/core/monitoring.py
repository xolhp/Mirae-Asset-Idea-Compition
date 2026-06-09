"""
Monitoring and Performance Tracking System
"""
import time
from typing import Dict, Any, Optional
from collections import defaultdict, deque
import asyncio
from datetime import datetime

import structlog

logger = structlog.get_logger()

class PerformanceMonitor:
    """
    Real-time performance monitoring for the FinAgent system
    """
    
    def __init__(self, max_records: int = 1000):
        self.max_records = max_records
        
        # Performance metrics
        self.response_times = deque(maxlen=max_records)
        self.endpoint_stats = defaultdict(lambda: {
            "count": 0,
            "total_time": 0.0,
            "avg_time": 0.0,
            "min_time": float('inf'),
            "max_time": 0.0,
            "errors": 0
        })
        
        # System health metrics
        self.health_metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "avg_response_time": 0.0,
            "uptime_start": time.time(),
            "last_health_check": time.time()
        }
        
        # Cache performance
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "hit_rate": 0.0
        }
        
        # Alert thresholds
        self.thresholds = {
            "response_time_warning": 3.0,  # 3 seconds
            "response_time_critical": 5.0,  # 5 seconds
            "error_rate_warning": 0.05,    # 5%
            "error_rate_critical": 0.10    # 10%
        }
    
    def record_request(self, endpoint: str, response_time: float, status_code: int, error: Optional[str] = None):
        """Record request performance metrics"""
        self.health_metrics["total_requests"] += 1
        self.response_times.append(response_time)
        
        # Update endpoint stats
        stats = self.endpoint_stats[endpoint]
        stats["count"] += 1
        stats["total_time"] += response_time
        stats["avg_time"] = stats["total_time"] / stats["count"]
        stats["min_time"] = min(stats["min_time"], response_time)
        stats["max_time"] = max(stats["max_time"], response_time)
        
        # Track success/failure
        if status_code >= 400 or error:
            self.health_metrics["failed_requests"] += 1
            stats["errors"] += 1
        else:
            self.health_metrics["successful_requests"] += 1
        
        # Update overall average response time
        if self.response_times:
            self.health_metrics["avg_response_time"] = sum(self.response_times) / len(self.response_times)
        
        # Check for alerts
        self._check_alerts(endpoint, response_time, status_code)
    
    def record_cache_hit(self, hit: bool):
        """Record cache performance"""
        if hit:
            self.cache_stats["hits"] += 1
        else:
            self.cache_stats["misses"] += 1
        
        total = self.cache_stats["hits"] + self.cache_stats["misses"]
        if total > 0:
            self.cache_stats["hit_rate"] = self.cache_stats["hits"] / total
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive health status"""
        current_time = time.time()
        uptime_seconds = current_time - self.health_metrics["uptime_start"]
        
        # Calculate error rate
        total_requests = self.health_metrics["total_requests"]
        error_rate = 0.0
        if total_requests > 0:
            error_rate = self.health_metrics["failed_requests"] / total_requests
        
        # Determine overall health
        health_status = "healthy"
        if error_rate >= self.thresholds["error_rate_critical"]:
            health_status = "critical"
        elif error_rate >= self.thresholds["error_rate_warning"]:
            health_status = "warning"
        elif self.health_metrics["avg_response_time"] >= self.thresholds["response_time_critical"]:
            health_status = "critical" 
        elif self.health_metrics["avg_response_time"] >= self.thresholds["response_time_warning"]:
            health_status = "warning"
        
        return {
            "status": health_status,
            "timestamp": current_time,
            "uptime_seconds": uptime_seconds,
            "uptime_human": self._format_uptime(uptime_seconds),
            "performance": {
                "total_requests": total_requests,
                "successful_requests": self.health_metrics["successful_requests"],
                "failed_requests": self.health_metrics["failed_requests"],
                "error_rate": round(error_rate * 100, 2),
                "avg_response_time": round(self.health_metrics["avg_response_time"], 3),
                "recent_response_times": list(self.response_times)[-10:] if self.response_times else []
            },
            "cache": self.cache_stats.copy(),
            "endpoints": dict(self.endpoint_stats),
            "thresholds": self.thresholds
        }
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get concise metrics summary"""
        total_requests = self.health_metrics["total_requests"]
        error_rate = 0.0
        if total_requests > 0:
            error_rate = self.health_metrics["failed_requests"] / total_requests
        
        return {
            "requests_total": total_requests,
            "avg_response_time_ms": round(self.health_metrics["avg_response_time"] * 1000, 1),
            "error_rate_percent": round(error_rate * 100, 2),
            "cache_hit_rate_percent": round(self.cache_stats["hit_rate"] * 100, 1),
            "uptime_seconds": time.time() - self.health_metrics["uptime_start"]
        }
    
    def _check_alerts(self, endpoint: str, response_time: float, status_code: int):
        """Check if any alerts should be triggered"""
        # Response time alerts
        if response_time >= self.thresholds["response_time_critical"]:
            logger.warning(
                "CRITICAL: Slow response time",
                endpoint=endpoint,
                response_time=response_time,
                threshold=self.thresholds["response_time_critical"]
            )
        elif response_time >= self.thresholds["response_time_warning"]:
            logger.warning(
                "WARNING: Slow response time",
                endpoint=endpoint,
                response_time=response_time,
                threshold=self.thresholds["response_time_warning"]
            )
        
        # Error alerts
        if status_code >= 500:
            logger.error(
                "Server error occurred",
                endpoint=endpoint,
                status_code=status_code,
                response_time=response_time
            )
        elif status_code >= 400:
            logger.warning(
                "Client error occurred",
                endpoint=endpoint,
                status_code=status_code,
                response_time=response_time
            )
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable format"""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"

# Global performance monitor instance
performance_monitor = PerformanceMonitor()

def setup_monitoring():
    """Setup monitoring system"""
    logger.info("📊 Performance monitoring system initialized")

def log_performance(endpoint: str, method: str, response_time: float, status_code: int, error: Optional[str] = None):
    """Log performance metrics"""
    endpoint_key = f"{method} {endpoint}"
    performance_monitor.record_request(endpoint_key, response_time, status_code, error)
    
    # Log structured performance data
    logger.info(
        "Request completed",
        endpoint=endpoint,
        method=method,
        response_time=response_time,
        status_code=status_code,
        error=error
    )

def get_health_status() -> Dict[str, Any]:
    """Get current health status"""
    return performance_monitor.get_health_status()

def get_metrics_summary() -> Dict[str, Any]:
    """Get metrics summary"""
    return performance_monitor.get_metrics_summary()

async def health_check_loop():
    """Background health check loop"""
    while True:
        try:
            await asyncio.sleep(60)  # Check every minute
            
            health = get_health_status()
            
            if health["status"] != "healthy":
                logger.warning(
                    "System health degraded",
                    status=health["status"],
                    error_rate=health["performance"]["error_rate"],
                    avg_response_time=health["performance"]["avg_response_time"]
                )
            
            # Log periodic health summary
            logger.info(
                "Health check summary",
                status=health["status"],
                total_requests=health["performance"]["total_requests"],
                avg_response_time=health["performance"]["avg_response_time"],
                error_rate=health["performance"]["error_rate"],
                cache_hit_rate=health["cache"]["hit_rate"]
            )
            
        except Exception as e:
            logger.error("Error in health check loop", error=str(e))

class RequestTracker:
    """Context manager for tracking individual requests"""
    
    def __init__(self, endpoint: str, method: str = "GET"):
        self.endpoint = endpoint
        self.method = method
        self.start_time = None
        self.error = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            response_time = time.time() - self.start_time
            status_code = 500 if exc_type else 200
            error = str(exc_val) if exc_val else None
            
            log_performance(
                self.endpoint,
                self.method,
                response_time,
                status_code,
                error
            )

def track_request(endpoint: str, method: str = "GET"):
    """Decorator for tracking request performance"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            with RequestTracker(endpoint, method):
                return await func(*args, **kwargs)
        return wrapper
    return decorator