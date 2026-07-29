"""Lifecycle hooks and event emission module."""

from hooks.system import (
    get_hook_registry,
    HookRegistry,
    HookEvent,
    HookContext,
    HookHandler,
    HookEmitter,
    hook,
    hook_lifecycle,
    create_emitter,
    register_builtin_hooks
)

__all__ = [
    "get_hook_registry",
    "HookRegistry",
    "HookEvent",
    "HookContext",
    "HookHandler",
    "HookEmitter",
    "hook",
    "hook_lifecycle",
    "create_emitter",
    "register_builtin_hooks"
]
