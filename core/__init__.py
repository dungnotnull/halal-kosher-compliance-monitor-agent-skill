"""Core systems: registry, router, tools, and error handling."""

from core.registry import (
    get_skill_registry,
    SkillRegistry,
    SkillType,
    SkillStatus,
    SkillDefinition,
    SkillMetadata,
    SkillInputSchema,
    SkillOutputSchema,
    SkillValidationError,
    SkillResolutionError
)

from core.router import (
    get_agent_router,
    execute_task,
    AgentRouter,
    BaseAgent,
    GatherRequirementsAgent,
    EvidenceCollectorAgent,
    CoreAnalyzerAgent,
    KnowledgeUpdaterAgent,
    AdvisorAgent,
    AgentContext,
    AgentCapability,
    RouteDecision,
    AgentType,
    TaskComplexity,
    ExecutionMode
)

from core.tools import (
    get_tool_registry,
    ToolRegistry,
    BaseTool,
    WebSearchTool,
    WebFetchTool,
    KnowledgeQueryTool,
    ComplianceAnalysisTool,
    ValidationTool,
    ToolResult,
    ToolConfiguration,
    ToolSchema,
    ToolCategory,
    ToolStatus,
    ToolExecutionError,
    ToolTimeoutError,
    ToolValidationError
)

from core.errors import (
    get_error_handler,
    ErrorHandler,
    ErrorCategory,
    ErrorSeverity,
    ErrorContext,
    RecoveryStrategy,
    RecoveryAction,
    CircuitBreaker,
    with_retry,
    with_circuit_breaker,
    with_fallback,
    with_error_handling
)

__all__ = [
    # Registry
    "get_skill_registry",
    "SkillRegistry",
    "SkillType",
    "SkillStatus",
    "SkillDefinition",
    "SkillMetadata",
    "SkillInputSchema",
    "SkillOutputSchema",
    "SkillValidationError",
    "SkillResolutionError",

    # Router
    "get_agent_router",
    "execute_task",
    "AgentRouter",
    "BaseAgent",
    "GatherRequirementsAgent",
    "EvidenceCollectorAgent",
    "CoreAnalyzerAgent",
    "KnowledgeUpdaterAgent",
    "AdvisorAgent",
    "AgentContext",
    "AgentCapability",
    "RouteDecision",
    "AgentType",
    "TaskComplexity",
    "ExecutionMode",

    # Tools
    "get_tool_registry",
    "ToolRegistry",
    "BaseTool",
    "WebSearchTool",
    "WebFetchTool",
    "KnowledgeQueryTool",
    "ComplianceAnalysisTool",
    "ValidationTool",
    "ToolResult",
    "ToolConfiguration",
    "ToolSchema",
    "ToolCategory",
    "ToolStatus",
    "ToolExecutionError",
    "ToolTimeoutError",
    "ToolValidationError",

    # Errors
    "get_error_handler",
    "ErrorHandler",
    "ErrorCategory",
    "ErrorSeverity",
    "ErrorContext",
    "RecoveryStrategy",
    "RecoveryAction",
    "CircuitBreaker",
    "with_retry",
    "with_circuit_breaker",
    "with_fallback",
    "with_error_handling"
]
