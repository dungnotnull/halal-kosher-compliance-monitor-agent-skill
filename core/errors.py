"""
Halal-Kosher Compliance Monitor — Production-Grade Error Handling

This module provides comprehensive error handling with graceful fallbacks,
retry logic, circuit breakers, and structured logging throughout the system.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

import logging
import asyncio
import functools
import time
from typing import Any, Dict, List, Optional, Union, Callable, TypeVar, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import traceback
import json

logger = logging.getLogger(__name__)

T = TypeVar('T')
F = TypeVar('F', bound=Callable[..., Any])


class ErrorCategory(str, Enum):
    """Categories of errors for classification and routing."""
    NETWORK = "network"
    VALIDATION = "validation"
    EXECUTION = "execution"
    TIMEOUT = "timeout"
    RESOURCE = "resource"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    DEPENDENCY = "dependency"
    BUSINESS_LOGIC = "business_logic"
    UNKNOWN = "unknown"


class ErrorSeverity(str, Enum):
    """Severity levels for errors."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryAction(str, Enum):
    """Standard recovery actions for errors."""
    RETRY = "retry"
    FALLBACK = "fallback"
    SKIP = "skip"
    ABORT = "abort"
    DEGRADE = "degrade"
    MANUAL_INTERVENTION = "manual_intervention"


@dataclass
class ErrorContext:
    """Context information for an error."""
    error_type: str
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    traceback: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    component: Optional[str] = None
    correlation_id: Optional[str] = None
    additional_context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize error context to dictionary."""
        return {
            "error_type": self.error_type,
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "traceback": self.traceback,
            "timestamp": self.timestamp.isoformat(),
            "component": self.component,
            "correlation_id": self.correlation_id,
            "additional_context": self.additional_context
        }


@dataclass
class RecoveryStrategy:
    """Recovery strategy for handling errors."""
    action: RecoveryAction
    max_attempts: int = 3
    delay_ms: int = 1000
    exponential_backoff: bool = True
    fallback_handler: Optional[Callable] = None
    circuit_breaker_threshold: int = 5
    circuit_breaker_timeout_ms: int = 60000

    def to_dict(self) -> Dict[str, Any]:
        """Serialize recovery strategy to dictionary."""
        return {
            "action": self.action.value,
            "max_attempts": self.max_attempts,
            "delay_ms": self.delay_ms,
            "exponential_backoff": self.exponential_backoff,
            "has_fallback": self.fallback_handler is not None,
            "circuit_breaker_threshold": self.circuit_breaker_threshold,
            "circuit_breaker_timeout_ms": self.circuit_breaker_timeout_ms
        }


class CircuitBreaker:
    """
    Circuit breaker for preventing cascading failures.

    Tracks failure rates and stops executing operations when threshold
    is exceeded, allowing the system to recover.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout_ms: int = 60000,
        half_open_attempts: int = 1
    ):
        self.failure_threshold = failure_threshold
        self.timeout_ms = timeout_ms
        self.half_open_attempts = half_open_attempts

        self._failures = 0
        self._last_failure_time: Optional[datetime] = None
        self._state = "closed"  # closed, open, half_open
        self._half_open_success_count = 0

    def record_success(self):
        """Record a successful operation."""
        self._failures = max(0, self._failures - 1)
        self._half_open_success_count += 1

        if self._state == "half_open" and self._half_open_success_count >= self.half_open_attempts:
            self._state = "closed"
            self._half_open_success_count = 0
            logger.info("Circuit breaker recovered to CLOSED state")

    def record_failure(self):
        """Record a failed operation."""
        self._failures += 1
        self._last_failure_time = datetime.utcnow()
        self._half_open_success_count = 0

        if self._failures >= self.failure_threshold:
            self._state = "open"
            logger.warning(f"Circuit breaker opened after {self._failures} failures")

    def can_execute(self) -> bool:
        """Check if operation should be allowed."""
        if self._state == "closed":
            return True

        if self._state == "open":
            if self._last_failure_time and (datetime.utcnow() - self._last_failure_time).total_seconds() * 1000 >= self.timeout_ms:
                self._state = "half_open"
                logger.info("Circuit breaker moved to HALF_OPEN state")
                return True
            return False

        if self._state == "half_open":
            return True

        return False

    def reset(self):
        """Reset the circuit breaker to closed state."""
        self._failures = 0
        self._last_failure_time = None
        self._state = "closed"
        self._half_open_success_count = 0
        logger.info("Circuit breaker reset to CLOSED state")


class ErrorHandler:
    """
    Central error handler with classification, recovery, and logging.

    Provides automatic error classification, recovery strategy execution,
    and structured error logging.
    """

    def __init__(self):
        self._error_handlers: Dict[ErrorCategory, List[Callable]] = {
            category: [] for category in ErrorCategory
        }
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._error_history: List[ErrorContext] = []
        self._max_history = 1000

    def register_handler(self, category: ErrorCategory, handler: Callable):
        """Register an error handler for a specific category."""
        self._error_handlers[category].append(handler)
        logger.debug(f"Registered error handler for category '{category.value}'")

    def classify_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> ErrorContext:
        """Classify an error into category and severity."""
        error_type = type(error).__name__
        message = str(error)

        # Classify by error type
        category_map = {
            "TimeoutError": ErrorCategory.TIMEOUT,
            "ConnectionError": ErrorCategory.NETWORK,
            "ValidationError": ErrorCategory.VALIDATION,
            "ValueError": ErrorCategory.VALIDATION,
            "KeyError": ErrorCategory.VALIDATION,
            "PermissionError": ErrorCategory.AUTHORIZATION,
            "AuthenticationError": ErrorCategory.AUTHENTICATION,
            "ImportError": ErrorCategory.DEPENDENCY,
            "ResourceNotFoundError": ErrorCategory.RESOURCE
        }

        category = category_map.get(error_type, ErrorCategory.UNKNOWN)

        # Determine severity
        severity = ErrorSeverity.MEDIUM
        if category in [ErrorCategory.CRITICAL, ErrorCategory.TIMEOUT]:
            severity = ErrorSeverity.HIGH
        elif category == ErrorCategory.UNKNOWN:
            severity = ErrorSeverity.LOW

        return ErrorContext(
            error_type=error_type,
            category=category,
            severity=severity,
            message=message,
            traceback=traceback.format_exc(),
            additional_context=context or {}
        )

    async def handle_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
        strategy: Optional[RecoveryStrategy] = None
    ) -> Any:
        """
        Handle an error with classification and recovery.

        Args:
            error: The exception to handle
            context: Additional context about the error
            strategy: Optional recovery strategy

        Returns:
            Result from recovery handler or None
        """
        error_context = self.classify_error(error, context)

        # Log error
        self._log_error(error_context)

        # Add to history
        self._add_to_history(error_context)

        # Get recovery strategy
        if strategy is None:
            strategy = self._get_default_strategy(error_context)

        # Execute recovery
        result = await self._execute_recovery(error_context, strategy)

        return result

    def _log_error(self, error_context: ErrorContext):
        """Log error with appropriate level."""
        log_method = {
            ErrorSeverity.LOW: logger.debug,
            ErrorSeverity.MEDIUM: logger.info,
            ErrorSeverity.HIGH: logger.warning,
            ErrorSeverity.CRITICAL: logger.error
        }.get(error_context.severity, logger.info)

        log_method(
            f"Error: {error_context.error_type} - {error_context.message}",
            extra={
                "error_category": error_context.category.value,
                "error_severity": error_context.severity.value,
                "component": error_context.component,
                "correlation_id": error_context.correlation_id
            }
        )

    def _add_to_history(self, error_context: ErrorContext):
        """Add error to history (with size limit)."""
        self._error_history.append(error_context)
        if len(self._error_history) > self._max_history:
            self._error_history.pop(0)

    def _get_default_strategy(self, error_context: ErrorContext) -> RecoveryStrategy:
        """Get default recovery strategy for error type."""
        if error_context.category == ErrorCategory.TIMEOUT:
            return RecoveryStrategy(
                action=RecoveryAction.RETRY,
                max_attempts=3,
                delay_ms=2000,
                exponential_backoff=True
            )
        elif error_context.category == ErrorCategory.NETWORK:
            return RecoveryStrategy(
                action=RecoveryAction.RETRY,
                max_attempts=2,
                delay_ms=1000,
                exponential_backoff=True
            )
        elif error_context.category == ErrorCategory.VALIDATION:
            return RecoveryStrategy(
                action=RecoveryAction.ABORT,
                max_attempts=1
            )
        else:
            return RecoveryStrategy(
                action=RecoveryAction.FALLBACK,
                max_attempts=1
            )

    async def _execute_recovery(
        self,
        error_context: ErrorContext,
        strategy: RecoveryStrategy
    ) -> Any:
        """Execute recovery strategy."""
        if strategy.action == RecoveryAction.RETRY:
            return await self._retry_with_backoff(error_context, strategy)
        elif strategy.action == RecoveryAction.FALLBACK:
            if strategy.fallback_handler:
                return await strategy.fallback_handler(error_context)
        elif strategy.action == RecoveryAction.DEGRADE:
            return self._degraded_response(error_context)

        return None

    async def _retry_with_backoff(
        self,
        error_context: ErrorContext,
        strategy: RecoveryStrategy
    ) -> Any:
        """Retry operation with exponential backoff."""
        for attempt in range(strategy.max_attempts):
            if strategy.exponential_backoff:
                delay_ms = strategy.delay_ms * (2 ** attempt)
            else:
                delay_ms = strategy.delay_ms

            logger.debug(f"Retry attempt {attempt + 1}/{strategy.max_attempts} after {delay_ms}ms")

            await asyncio.sleep(delay_ms / 1000)

            # Return signal to retry (actual retry would be handled by caller)
            return {"retry": True, "attempt": attempt + 1}

        return None

    def _degraded_response(self, error_context: ErrorContext) -> Dict[str, Any]:
        """Return degraded response for error."""
        return {
            "status": "degraded",
            "error": error_context.message,
            "category": error_context.category.value,
            "severity": error_context.severity.value
        }

    def get_circuit_breaker(self, key: str) -> CircuitBreaker:
        """Get or create circuit breaker for a key."""
        if key not in self._circuit_breakers:
            self._circuit_breakers[key] = CircuitBreaker()
        return self._circuit_breakers[key]

    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics."""
        category_counts = {}
        severity_counts = {}

        for error in self._error_history:
            category_counts[error.category.value] = category_counts.get(error.category.value, 0) + 1
            severity_counts[error.severity.value] = severity_counts.get(error.severity.value, 0) + 1

        return {
            "total_errors": len(self._error_history),
            "by_category": category_counts,
            "by_severity": severity_counts,
            "active_circuit_breakers": sum(
                1 for cb in self._circuit_breakers.values() if cb._state != "closed"
            )
        }


def with_retry(
    max_attempts: int = 3,
    delay_ms: int = 1000,
    exponential_backoff: bool = True,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for automatic retry with exponential backoff.

    Usage:
        @with_retry(max_attempts=3, delay_ms=1000)
        async def my_function():
            # Do something that might fail
            pass
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts - 1:
                        raise

                    if exponential_backoff:
                        delay = delay_ms * (2 ** attempt)
                    else:
                        delay = delay_ms

                    logger.warning(
                        f"Function '{func.__name__}' failed (attempt {attempt + 1}/{max_attempts}), "
                        f"retrying in {delay}ms: {e}"
                    )

                    await asyncio.sleep(delay / 1000)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts - 1:
                        raise

                    if exponential_backoff:
                        delay = delay_ms * (2 ** attempt)
                    else:
                        delay = delay_ms

                    logger.warning(
                        f"Function '{func.__name__}' failed (attempt {attempt + 1}/{max_attempts}), "
                        f"retrying in {delay}ms: {e}"
                    )

                    time.sleep(delay / 1000)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def with_circuit_breaker(
    key: str,
    failure_threshold: int = 5,
    timeout_ms: int = 60000
):
    """
    Decorator for circuit breaker pattern.

    Usage:
        @with_circuit_breaker(key="external_api", failure_threshold=5, timeout_ms=60000)
        async def call_external_api():
            # Call external service
            pass
    """
    def decorator(func: F) -> F:
        circuit_breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            timeout_ms=timeout_ms
        )

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not circuit_breaker.can_execute():
                raise Exception(f"Circuit breaker is OPEN for key '{key}'")

            try:
                result = await func(*args, **kwargs)
                circuit_breaker.record_success()
                return result
            except Exception as e:
                circuit_breaker.record_failure()
                raise

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not circuit_breaker.can_execute():
                raise Exception(f"Circuit breaker is OPEN for key '{key}'")

            try:
                result = func(*args, **kwargs)
                circuit_breaker.record_success()
                return result
            except Exception as e:
                circuit_breaker.record_failure()
                raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def with_fallback(
    fallback_handler: Optional[Callable] = None,
    fallback_value: Any = None
):
    """
    Decorator for fallback pattern.

    Usage:
        @with_fallback(fallback_value={"status": "degraded"})
        async def my_function():
            # Do something
            pass
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Function '{func.__name__}' failed, using fallback: {e}")

                if fallback_handler:
                    if asyncio.iscoroutinefunction(fallback_handler):
                        return await fallback_handler(e)
                    else:
                        return fallback_handler(e)
                else:
                    return fallback_value

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Function '{func.__name__}' failed, using fallback: {e}")

                if fallback_handler:
                    if asyncio.iscoroutinefunction(fallback_handler):
                        return fallback_handler(e)
                    else:
                        return fallback_handler(e)
                else:
                    return fallback_value

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def with_error_handling(
    component: str,
    raise_on_error: bool = False
):
    """
    Comprehensive error handling decorator.

    Usage:
        @with_error_handling(component="my_service", raise_on_error=False)
        async def my_function():
            # Do something
            pass
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                context = {
                    "component": component,
                    "function": func.__name__,
                    "args": str(args)[:200],
                    "kwargs": json.dumps(kwargs, default=str)[:200]
                }

                result = await error_handler.handle_error(e, context)

                if raise_on_error:
                    raise

                return result

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                context = {
                    "component": component,
                    "function": func.__name__,
                    "args": str(args)[:200],
                    "kwargs": json.dumps(kwargs, default=str)[:200]
                }

                result = asyncio.run(error_handler.handle_error(e, context))

                if raise_on_error:
                    raise

                return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


# Global error handler instance
_global_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get the global error handler (singleton pattern)."""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
        _register_default_error_handlers(_global_error_handler)
    return _global_error_handler


def _register_default_error_handlers(handler: ErrorHandler):
    """Register default error handlers for common scenarios."""

    async def network_fallback(error_context: ErrorContext) -> Dict[str, Any]:
        """Fallback for network errors."""
        return {
            "status": "network_error",
            "message": "Network operation failed, using cached data if available",
            "original_error": error_context.message
        }

    async def timeout_fallback(error_context: ErrorContext) -> Dict[str, Any]:
        """Fallback for timeout errors."""
        return {
            "status": "timeout",
            "message": "Operation timed out, please try again",
            "original_error": error_context.message
        }

    handler.register_handler(ErrorCategory.NETWORK, network_fallback)
    handler.register_handler(ErrorCategory.TIMEOUT, timeout_fallback)
