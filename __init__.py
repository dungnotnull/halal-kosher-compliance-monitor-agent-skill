"""
Halal-Kosher Compliance Monitor — Production-Grade Agent System v2.0

A comprehensive, flexible agent architecture for Halal and Kosher food
certification compliance analysis with intelligent routing, error handling,
and continuous self-improvement.

Main Components:
- Config: Type-safe configuration management
- Hooks: Lifecycle hooks and event emission
- Core: Registry, router, tools, and error handling
- Utils: Common helper functions

Author: halal-kosher-compliance-monitor
License: MIT
Version: 2.0.0
"""

__version__ = "2.0.0"
__author__ = "halal-kosher-compliance-monitor"
__license__ = "MIT"

# Main exports
from config.settings import (
    get_config,
    SystemConfig,
    ConfigManager,
    LLMConfig,
    KnowledgeConfig,
    ComplianceConfig,
    FeatureFlags,
    LoggingConfig
)

from hooks.system import (
    get_hook_registry,
    HookEvent,
    HookContext,
    HookEmitter,
    hook,
    hook_lifecycle,
    create_emitter
)

from core.registry import (
    get_skill_registry,
    SkillRegistry,
    SkillType,
    SkillStatus,
    SkillDefinition,
    SkillMetadata,
    SkillInputSchema,
    SkillOutputSchema
)

from core.router import (
    get_agent_router,
    execute_task,
    AgentRouter,
    AgentContext,
    RouteDecision,
    AgentType,
    TaskComplexity,
    ExecutionMode
)

from core.tools import (
    get_tool_registry,
    ToolRegistry,
    BaseTool,
    ToolResult,
    ToolConfiguration,
    ToolCategory,
    ToolStatus
)

from core.errors import (
    get_error_handler,
    ErrorHandler,
    ErrorCategory,
    ErrorSeverity,
    ErrorContext,
    RecoveryStrategy,
    RecoveryAction,
    with_retry,
    with_circuit_breaker,
    with_fallback,
    with_error_handling
)

# Utility exports
from utils.helpers import (
    generate_hash,
    sanitize_filename,
    ensure_directory,
    safe_json_loads,
    safe_json_dumps,
    format_timestamp,
    parse_timestamp,
    calculate_age,
    truncate_text,
    format_bytes,
    format_duration_ms,
    extract_urls,
    validate_url,
    merge_dicts,
    flatten_dict,
    chunk_list,
    deduplicate_list,
    clean_whitespace,
    detect_language,
    translate_label,
    create_correlation_id,
    mask_sensitive_data
)

__all__ = [
    # Version info
    "__version__",
    "__author__",
    "__license__",

    # Config
    "get_config",
    "SystemConfig",
    "ConfigManager",
    "LLMConfig",
    "KnowledgeConfig",
    "ComplianceConfig",
    "FeatureFlags",
    "LoggingConfig",

    # Hooks
    "get_hook_registry",
    "HookEvent",
    "HookContext",
    "HookEmitter",
    "hook",
    "hook_lifecycle",
    "create_emitter",

    # Registry
    "get_skill_registry",
    "SkillRegistry",
    "SkillType",
    "SkillStatus",
    "SkillDefinition",
    "SkillMetadata",
    "SkillInputSchema",
    "SkillOutputSchema",

    # Router
    "get_agent_router",
    "execute_task",
    "AgentRouter",
    "AgentContext",
    "RouteDecision",
    "AgentType",
    "TaskComplexity",
    "ExecutionMode",

    # Tools
    "get_tool_registry",
    "ToolRegistry",
    "BaseTool",
    "ToolResult",
    "ToolConfiguration",
    "ToolCategory",
    "ToolStatus",

    # Errors
    "get_error_handler",
    "ErrorHandler",
    "ErrorCategory",
    "ErrorSeverity",
    "ErrorContext",
    "RecoveryStrategy",
    "RecoveryAction",
    "with_retry",
    "with_circuit_breaker",
    "with_fallback",
    "with_error_handling",

    # Utils
    "generate_hash",
    "sanitize_filename",
    "ensure_directory",
    "safe_json_loads",
    "safe_json_dumps",
    "format_timestamp",
    "parse_timestamp",
    "calculate_age",
    "truncate_text",
    "format_bytes",
    "format_duration_ms",
    "extract_urls",
    "validate_url",
    "merge_dicts",
    "flatten_dict",
    "chunk_list",
    "deduplicate_list",
    "clean_whitespace",
    "detect_language",
    "translate_label",
    "create_correlation_id",
    "mask_sensitive_data"
]

# Package metadata
PACKAGE_INFO = {
    "name": "halal-kosher-compliance-monitor",
    "version": __version__,
    "description": "Production-grade Halal & Kosher compliance analysis agent system",
    "author": __author__,
    "license": __license__,
    "python_requires": ">=3.11",
    "install_requires": [
        "anthropic>=0.5.0",
        "aiohttp>=3.8.0",
        "pydantic>=2.0.0",
        "python-dateutil>=2.8.0"
    ]
}


def get_system_info() -> dict:
    """Get system information and version details."""
    import sys
    import platform

    return {
        "package": PACKAGE_INFO,
        "python": {
            "version": sys.version,
            "implementation": sys.implementation.name if hasattr(sys, 'implementation') else "CPython",
            "executable": sys.executable
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine()
        }
    }


def initialize_system(
    config_path: str = None,
    enable_hooks: bool = True,
    enable_metrics: bool = True
) -> dict:
    """
    Initialize the halal-kosher-compliance-monitor system.

    Args:
        config_path: Optional path to configuration file
        enable_hooks: Whether to enable hooks system
        enable_metrics: Whether to enable metrics collection

    Returns:
        Dict with initialization status and component info
    """
    import logging

    logger.info("Initializing halal-kosher-compliance-monitor v%s", __version__)

    # Load configuration
    if config_path:
        from config.settings import SystemConfig
        SystemConfig.from_file(config_path)
    else:
        get_config()

    result = {
        "status": "initialized",
        "version": __version__,
        "components": {}
    }

    # Initialize components
    try:
        # Skill Registry
        skill_registry = get_skill_registry()
        result["components"]["skill_registry"] = {
            "status": "active",
            "stats": skill_registry.get_stats()
        }

        # Agent Router
        agent_router = get_agent_router()
        result["components"]["agent_router"] = {
            "status": "active",
            "stats": agent_router.get_routing_stats()
        }

        # Tool Registry
        tool_registry = get_tool_registry()
        result["components"]["tool_registry"] = {
            "status": "active",
            "stats": tool_registry.get_stats()
        }

        # Error Handler
        error_handler = get_error_handler()
        result["components"]["error_handler"] = {
            "status": "active",
            "stats": error_handler.get_error_stats()
        }

        logger.info("System initialization complete")

    except Exception as e:
        logger.error(f"System initialization failed: {e}")
        result["status"] = "error"
        result["error"] = str(e)

    return result


def shutdown_system():
    """Shutdown the halal-kosher-compliance-monitor system gracefully."""
    logger.info("Shutting down halal-kosher-compliance-monitor")

    # Cleanup would go here
    # - Close connections
    # - Flush caches
    # - Save state

    logger.info("Shutdown complete")


# Create a convenient alias
HKCM = type("HKCM", (), {
    "__version__": __version__,
    "config": lambda: get_config(),
    "execute": execute_task,
    "info": get_system_info,
    "init": initialize_system,
    "shutdown": shutdown_system
})()
