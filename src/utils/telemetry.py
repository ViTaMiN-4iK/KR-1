"""Utilities for telemetry and monitoring."""
import time
from functools import wraps
from typing import Callable, Any
import logging

logger = logging.getLogger(__name__)


def timed(metric_name: str = None):
    """Decorator to measure execution time of a function.

    Args:
        metric_name: Name of the metric (defaults to function name)

    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            name = metric_name or func.__name__
            start = time.time()
            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start
                logger.info(f"{name} completed in {elapsed:.3f}s")
                return result
            except Exception as e:
                elapsed = time.time() - start
                logger.error(f"{name} failed after {elapsed:.3f}s: {e}")
                raise
        return wrapper
    return decorator


async def timed_async(metric_name: str = None):
    """Async decorator to measure execution time of a function.

    Args:
        metric_name: Name of the metric (defaults to function name)

    Returns:
        Decorated async function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            name = metric_name or func.__name__
            start = time.time()
            try:
                result = await func(*args, **kwargs)
                elapsed = time.time() - start
                logger.info(f"{name} completed in {elapsed:.3f}s")
                return result
            except Exception as e:
                elapsed = time.time() - start
                logger.error(f"{name} failed after {elapsed:.3f}s: {e}")
                raise
        return wrapper
    return decorator
