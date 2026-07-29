"""
Halal-Kosher Compliance Monitor — Production-Grade Hooks System

This module provides a comprehensive hooks system with lifecycle management,
event emission, and state synchronization. Hooks enable clean separation of
concerns and allow for extensible agent behavior.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

from typing import Any, Callable, Dict, List, Optional, TypeVar, Union, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import logging
import asyncio
from functools import wraps
from contextlib import asynccontextmanager
import json

logger = logging.getLogger(__name__)

T = TypeVar('T')


class HookEvent(str, Enum):
    """Standard hook events in the agent lifecycle."""
    # Lifecycle hooks
    ON_INIT = "on_init"
    ON_EXECUTE = "on_execute"
    ON_COMPLETE = "on_complete"
    ON_ERROR = "on_error"
    ON_CLEANUP = "on_cleanup"

    # State hooks
    ON_STATE_CHANGE = "on_state_change"
    ON_CACHE_HIT = "on_cache_hit"
    ON_CACHE_MISS = "on_cache_miss"

    # Data hooks
    ON_DATA_FETCH = "on_data_fetch"
    ON_DATA_TRANSFORM = "on_data_transform"
    ON_DATA_VALIDATE = "on_data_validate"

    # Agent hooks
    ON_AGENT_START = "on_agent_start"
    ON_AGENT_COMPLETE = "on_agent_complete"
    ON_AGENT_RETRY = "on_agent_retry"

    # Quality gate hooks
    ON_GATE_CHECK = "on_gate_check"
    ON_GATE_FAIL = "on_gate_fail"
    ON_GATE_PASS = "on_gate_pass"

    # Metrics hooks
    ON_METRIC_EMIT = "on_metric_emit"


@dataclass
class HookContext:
    """Context object passed to all hook handlers."""
    event: HookEvent
    timestamp: datetime = field(default_factory=datetime.utcnow)
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    agent_id: Optional[str] = None
    correlation_id: Optional[str] = None
    error: Optional[Exception] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize context to dictionary."""
        return {
            "event": self.event.value,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
            "metadata": self.metadata,
            "agent_id": self.agent_id,
            "correlation_id": self.correlation_id,
            "error": str(self.error) if self.error else None
        }


@dataclass
class HookHandler:
    """Registered hook handler with metadata."""
    func: Union[Callable, Awaitable]
    priority: int = 100
    once: bool = False
    enabled: bool = True
    name: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    async def __call__(self, context: HookContext) -> Any:
        """Execute the hook handler."""
        if asyncio.iscoroutinefunction(self.func):
            return await self.func(context)
        else:
            return self.func(context)


class HookRegistry:
    """
    Central registry for all system hooks with priority-based execution.

    Hooks are executed in order of priority (lower number = higher priority).
    Handlers marked with `once=True` are automatically removed after execution.
    """

    def __init__(self):
        self._hooks: Dict[HookEvent, List[HookHandler]] = {}
        self._middleware: List[Callable] = []
        self._interceptors: Dict[str, List[Callable]] = {}

    def register(
        self,
        event: Union[HookEvent, str],
        handler: Union[Callable, Awaitable],
        priority: int = 100,
        once: bool = False,
        name: Optional[str] = None,
        **metadata
    ) -> Callable:
        """
        Register a hook handler for a specific event.

        Can be used as a decorator or directly.

        Args:
            event: The hook event to listen for
            handler: The function to execute when the event fires
            priority: Execution order (lower = earlier)
            once: If True, handler is removed after first execution
            name: Optional name for the handler
            **metadata: Additional metadata to attach to the handler

        Returns:
            The original handler (for decorator usage)
        """
        if isinstance(event, str):
            event = HookEvent(event)

        hook_handler = HookHandler(
            func=handler,
            priority=priority,
            once=once,
            name=name or handler.__name__,
            metadata=metadata
        )

        if event not in self._hooks:
            self._hooks[event] = []

        self._hooks[event].append(hook_handler)
        self._hooks[event].sort(key=lambda h: h.priority)

        logger.debug(f"Registered hook '{hook_handler.name}' for event '{event.value}' with priority {priority}")

        return handler

    def unregister(self, event: Union[HookEvent, str], handler_name: str) -> bool:
        """
        Unregister a hook handler by name.

        Args:
            event: The hook event
            handler_name: The name of the handler to remove

        Returns:
            True if handler was found and removed, False otherwise
        """
        if isinstance(event, str):
            event = HookEvent(event)

        if event not in self._hooks:
            return False

        initial_count = len(self._hooks[event])
        self._hooks[event] = [h for h in self._hooks[event] if h.name != handler_name]

        removed = initial_count - len(self._hooks[event]) > 0
        if removed:
            logger.debug(f"Unregistered hook '{handler_name}' from event '{event.value}'")

        return removed

    def clear(self, event: Optional[Union[HookEvent, str]] = None):
        """
        Clear all handlers for an event, or all events if none specified.

        Args:
            event: The event to clear, or None to clear all
        """
        if event is None:
            self._hooks.clear()
            logger.debug("Cleared all hook handlers")
        else:
            if isinstance(event, str):
                event = HookEvent(event)
            if event in self._hooks:
                del self._hooks[event]
                logger.debug(f"Cleared all handlers for event '{event.value}'")

    async def emit(self, event: Union[HookEvent, str], context: HookContext) -> List[Any]:
        """
        Emit a hook event with context, executing all registered handlers.

        Handlers are executed in priority order. If a handler raises an exception,
        it's logged but doesn't prevent other handlers from running.

        Args:
            event: The hook event to emit
            context: The context object to pass to handlers

        Returns:
            List of results from all handlers
        """
        if isinstance(event, str):
            event = HookEvent(event)

        context.event = event
        handlers = self._hooks.get(event, [])

        if not handlers:
            logger.debug(f"No handlers registered for event '{event.value}'")
            return []

        logger.debug(f"Emitting event '{event.value}' to {len(handlers)} handlers")

        results = []
        handlers_to_remove = []

        for handler in handlers:
            if not handler.enabled:
                continue

            try:
                result = await handler(context)
                results.append(result)

                if handler.once:
                    handlers_to_remove.append(handler)

            except Exception as e:
                logger.error(f"Hook handler '{handler.name}' failed: {e}", exc_info=True)
                results.append(None)

        # Remove one-time handlers
        for handler in handlers_to_remove:
            self.unregister(event, handler.name)

        return results

    def add_middleware(self, middleware: Callable[[HookContext], HookContext]) -> None:
        """
        Add middleware that processes all hook contexts before handlers execute.

        Middleware runs in the order added, and each middleware can modify
        the context before it reaches the handlers.

        Args:
            middleware: Function that takes and returns a HookContext
        """
        self._middleware.append(middleware)
        logger.debug(f"Added middleware function: {middleware.__name__}")

    def add_interceptor(self, event: Union[HookEvent, str], interceptor: Callable) -> None:
        """
        Add an interceptor that can prevent handler execution for an event.

        Interceptors run before handlers and can return False to prevent
        the event from being processed.

        Args:
            event: The event to intercept
            interceptor: Function that returns False to prevent execution
        """
        if isinstance(event, str):
            event = HookEvent(event)

        if event.value not in self._interceptors:
            self._interceptors[event.value] = []

        self._interceptors[event.value].append(interceptor)
        logger.debug(f"Added interceptor for event '{event.value}': {interceptor.__name__}")

    async def _apply_middleware(self, context: HookContext) -> HookContext:
        """Apply all middleware to the context."""
        for middleware in self._middleware:
            try:
                if asyncio.iscoroutinefunction(middleware):
                    context = await middleware(context)
                else:
                    context = middleware(context)
            except Exception as e:
                logger.error(f"Middleware failed: {e}", exc_info=True)
        return context

    async def _check_interceptors(self, event: HookEvent, context: HookContext) -> bool:
        """Check if any interceptor blocks this event."""
        interceptors = self._interceptors.get(event.value, [])

        for interceptor in interceptors:
            try:
                if asyncio.iscoroutinefunction(interceptor):
                    result = await interceptor(context)
                else:
                    result = interceptor(context)

                if result is False:
                    logger.debug(f"Event '{event.value}' blocked by interceptor")
                    return False
            except Exception as e:
                logger.error(f"Interceptor failed: {e}", exc_info=True)

        return True

    async def emit_with_interceptors(self, event: Union[HookEvent, str], context: HookContext) -> List[Any]:
        """
        Emit an event with middleware and interceptor support.

        This is the preferred way to emit events as it applies the full
        hooks pipeline: middleware → interceptors → handlers.

        Args:
            event: The hook event to emit
            context: The context object

        Returns:
            List of results from all handlers (or empty if intercepted)
        """
        if isinstance(event, str):
            event = HookEvent(event)

        # Apply middleware
        context = await self._apply_middleware(context)

        # Check interceptors
        if not await self._check_interceptors(event, context):
            return []

        # Emit to handlers
        return await self.emit(event, context)

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about registered hooks."""
        stats = {
            "total_events": len(self._hooks),
            "total_handlers": sum(len(handlers) for handlers in self._hooks.values()),
            "events": {}
        }

        for event, handlers in self._hooks.items():
            stats["events"][event.value] = {
                "handler_count": len(handlers),
                "enabled_count": sum(1 for h in handlers if h.enabled),
                "priorities": [h.priority for h in handlers]
            }

        stats["middleware_count"] = len(self._middleware)
        stats["interceptor_count"] = sum(len(interceptors) for interceptors in self._interceptors.values())

        return stats


class HookEmitter:
    """
    Convenience class for emitting hooks with automatic context management.

    This class provides a fluent interface for emitting hooks and managing
    hook context throughout the agent lifecycle.
    """

    def __init__(self, registry: HookRegistry, correlation_id: Optional[str] = None):
        self._registry = registry
        self._correlation_id = correlation_id
        self._agent_id: Optional[str] = None

    def with_agent(self, agent_id: str) -> "HookEmitter":
        """Set the agent ID for subsequent hook emissions."""
        self._agent_id = agent_id
        return self

    def with_correlation(self, correlation_id: str) -> "HookEmitter":
        """Set the correlation ID for subsequent hook emissions."""
        self._correlation_id = correlation_id
        return self

    async def init(self, **data) -> List[Any]:
        """Emit ON_INIT hook."""
        context = HookContext(
            event=HookEvent.ON_INIT,
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(HookEvent.ON_INIT, context)

    async def execute(self, **data) -> List[Any]:
        """Emit ON_EXECUTE hook."""
        context = HookContext(
            event=HookEvent.ON_EXECUTE,
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(HookEvent.ON_EXECUTE, context)

    async def complete(self, **data) -> List[Any]:
        """Emit ON_COMPLETE hook."""
        context = HookContext(
            event=HookEvent.ON_COMPLETE,
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(HookEvent.ON_COMPLETE, context)

    async def error(self, error: Exception, **data) -> List[Any]:
        """Emit ON_ERROR hook."""
        context = HookContext(
            event=HookEvent.ON_ERROR,
            error=error,
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(HookEvent.ON_ERROR, context)

    async def cleanup(self, **data) -> List[Any]:
        """Emit ON_CLEANUP hook."""
        context = HookContext(
            event=HookEvent.ON_CLEANUP,
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(HookEvent.ON_CLEANUP, context)

    async def custom(self, event: Union[HookEvent, str], **data) -> List[Any]:
        """Emit a custom hook event."""
        context = HookContext(
            event=event if isinstance(event, HookEvent) else HookEvent(event),
            data=data,
            agent_id=self._agent_id,
            correlation_id=self._correlation_id
        )
        return await self._registry.emit_with_interceptors(event, context)


# Global hook registry instance
_global_registry: Optional[HookRegistry] = None


def get_hook_registry() -> HookRegistry:
    """Get the global hook registry (singleton pattern)."""
    global _global_registry
    if _global_registry is None:
        _global_registry = HookRegistry()
    return _global_registry


def create_emitter(correlation_id: Optional[str] = None) -> HookEmitter:
    """Create a new HookEmitter with the global registry."""
    return HookEmitter(get_hook_registry(), correlation_id)


# Decorator for easy hook registration
def hook(event: Union[HookEvent, str], priority: int = 100, once: bool = False, name: Optional[str] = None):
    """
    Decorator for registering hook handlers.

    Usage:
        @hook(HookEvent.ON_INIT, priority=50)
        async def my_init_handler(context: HookContext):
            print(f"Init with data: {context.data}")
    """
    def decorator(func: Callable) -> Callable:
        registry = get_hook_registry()
        registry.register(event, func, priority=priority, once=once, name=name)
        return func
    return decorator


# Context manager for automatic hook lifecycle management
@asynccontextmanager
async def hook_lifecycle(agent_id: str, correlation_id: Optional[str] = None):
    """
    Context manager that automatically emits lifecycle hooks.

    Usage:
        async with hook_lifecycle("my-agent", "correlation-123") as emitter:
            await emitter.execute(step="analyze")
            # Do work here
            await emitter.complete(result="success")
    """
    emitter = create_emitter(correlation_id).with_agent(agent_id)

    await emitter.init()
    try:
        yield emitter
    except Exception as e:
        await emitter.error(e)
        raise
    finally:
        await emitter.cleanup()


# Built-in hooks for common functionality
def register_builtin_hooks(registry: HookRegistry):
    """Register built-in hook handlers for common functionality."""

    @registry.register(HookEvent.ON_ERROR, priority=10)
    async def log_error(context: HookContext):
        """Log all errors with full context."""
        logger.error(
            f"Error in agent {context.agent_id}: {context.error}",
            extra={
                "agent_id": context.agent_id,
                "correlation_id": context.correlation_id,
                "event": context.event.value,
                "data": context.data
            }
        )

    @registry.register(HookEvent.ON_STATE_CHANGE, priority=50)
    async def track_state_changes(context: HookContext):
        """Track state changes for metrics and debugging."""
        logger.info(
            f"State change in {context.agent_id}: {context.data.get('old_state')} → {context.data.get('new_state')}",
            extra={
                "agent_id": context.agent_id,
                "old_state": context.data.get("old_state"),
                "new_state": context.data.get("new_state")
            }
        )

    @registry.register(HookEvent.ON_CACHE_HIT, priority=50)
    async def log_cache_hit(context: HookContext):
        """Log cache hits for monitoring cache effectiveness."""
        logger.debug(f"Cache hit for key: {context.data.get('cache_key')}")

    @registry.register(HookEvent.ON_CACHE_MISS, priority=50)
    async def log_cache_miss(context: HookContext):
        """Log cache misses for monitoring cache effectiveness."""
        logger.debug(f"Cache miss for key: {context.data.get('cache_key')}")

    @registry.register(HookEvent.ON_GATE_FAIL, priority=10)
    async def handle_gate_failure(context: HookContext):
        """Handle quality gate failures with auto-fix attempts."""
        gate_name = context.data.get("gate_name", "unknown")
        error_message = context.data.get("error", "No error message")

        logger.warning(
            f"Quality gate '{gate_name}' failed: {error_message}",
            extra={
                "agent_id": context.agent_id,
                "gate_name": gate_name,
                "attempt": context.data.get("attempt", 1)
            }
        )

        # Auto-fix logic would be triggered here
        if context.data.get("attempt", 1) < 2:
            context.data["should_retry"] = True
        else:
            context.data["should_retry"] = False
            context.data["limitation_flag"] = True


# Initialize global registry with built-in hooks
register_builtin_hooks(get_hook_registry())
