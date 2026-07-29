"""
Halal-Kosher Compliance Monitor — Agent Chain-of-Thought Router

This module provides an intelligent routing system that dynamically selects
appropriate agent chains based on task complexity, requirements, and context.
The router uses chain-of-thought reasoning to determine optimal execution paths.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

import logging
import asyncio
from typing import Any, Dict, List, Optional, Union, Callable, Awaitable, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json

from config.settings import get_config, SystemConfig
from hooks.system import HookRegistry, HookEvent, HookContext, create_emitter
from core.tools import ToolRegistry, ToolResult

logger = logging.getLogger(__name__)


class TaskComplexity(str, Enum):
    """Task complexity levels for routing decisions."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    EXPERT = "expert"


class ExecutionMode(str, Enum):
    """Execution modes for agent chains."""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    HYBRID = "hybrid"
    ADAPTIVE = "adaptive"


class AgentType(str, Enum):
    """Types of specialized agents in the system."""
    GATHER_REQUIREMENTS = "gather_requirements"
    EVIDENCE_COLLECTOR = "evidence_collector"
    CORE_ANALYZER = "core_analyzer"
    KNOWLEDGE_UPDATER = "knowledge_updater"
    ADVISOR = "advisor"
    VALIDATOR = "validator"
    ROUTER = "router"


@dataclass
class AgentCapability:
    """Defines what an agent can handle."""
    agent_type: AgentType
    can_handle: List[str]
    complexity_range: Tuple[TaskComplexity, TaskComplexity]
    requires_tools: List[str]
    produces_outputs: List[str]
    estimated_duration_ms: int = 5000
    max_retries: int = 2


@dataclass
class RouteDecision:
    """Result of routing decision process."""
    selected_agents: List[AgentType]
    execution_mode: ExecutionMode
    reasoning: str
    confidence: float
    alternative_routes: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentContext:
    """Context passed to agents during execution."""
    task_id: str
    input_data: Dict[str, Any]
    requirements: Dict[str, Any]
    constraints: Dict[str, Any]
    state: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize context to dictionary."""
        return {
            "task_id": self.task_id,
            "input_data": self.input_data,
            "requirements": self.requirements,
            "constraints": self.constraints,
            "state": self.state,
            "metadata": self.metadata,
            "correlation_id": self.correlation_id
        }


class BaseAgent:
    """
    Abstract base class for all specialized agents.

    Agents inherit from this class and implement the execute method.
    The base class provides common functionality like hooks, state management,
    and error handling.
    """

    def __init__(
        self,
        agent_type: AgentType,
        name: str,
        description: str,
        capability: AgentCapability,
        tool_registry: Optional[ToolRegistry] = None,
        hook_registry: Optional[HookRegistry] = None
    ):
        self.agent_type = agent_type
        self.name = name
        self.description = description
        self.capability = capability
        self.tool_registry = tool_registry or get_tool_registry()
        self.hook_registry = hook_registry or get_hook_registry()
        self._state: Dict[str, Any] = {}

    @property
    def state(self) -> Dict[str, Any]:
        """Get agent state."""
        return self._state.copy()

    def update_state(self, key: str, value: Any):
        """Update agent state."""
        old_value = self._state.get(key)
        self._state[key] = value

        # Emit state change hook
        asyncio.create_task(
            self.hook_registry.emit_with_interceptors(
                HookEvent.ON_STATE_CHANGE,
                HookContext(
                    event=HookEvent.ON_STATE_CHANGE,
                    data={
                        "agent": self.name,
                        "key": key,
                        "old_value": old_value,
                        "new_value": value
                    }
                )
            )
        )

    async def execute(self, context: AgentContext) -> Dict[str, Any]:
        """
        Execute the agent's primary function.

        Args:
            context: Execution context with input data and requirements

        Returns:
            Dict containing agent results
        """
        emitter = create_emitter(context.correlation_id).with_agent(self.name)

        try:
            await emitter.init(agent=self.name, context=context.to_dict())

            result = await self._execute(context)

            await emitter.complete(result=result)

            return result

        except Exception as e:
            await emitter.error(e)
            raise
        finally:
            await emitter.cleanup()

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Internal execution method to be overridden by subclasses."""
        raise NotImplementedError(f"Agent '{self.name}' must implement _execute method")

    async def use_tool(self, tool_name: str, **kwargs) -> ToolResult:
        """Use a tool from the registry."""
        return await self.tool_registry.execute(tool_name, **kwargs)

    def can_handle_task(self, context: AgentContext) -> bool:
        """Check if this agent can handle the given task."""
        # Check complexity range
        complexity = self._estimate_complexity(context)
        min_complexity, max_complexity = self.capability.complexity_range

        complexity_order = {
            TaskComplexity.SIMPLE: 1,
            TaskComplexity.MODERATE: 2,
            TaskComplexity.COMPLEX: 3,
            TaskComplexity.EXPERT: 4
        }

        if not (complexity_order[min_complexity] <= complexity_order[complexity] <= complexity_order[max_complexity]):
            return False

        # Check if agent can handle the requirements
        for requirement in context.requirements.get("capabilities", []):
            if requirement not in self.capability.can_handle:
                return False

        return True

    def _estimate_complexity(self, context: AgentContext) -> TaskComplexity:
        """Estimate task complexity from context."""
        input_size = len(json.dumps(context.input_data))

        # Check for complexity indicators
        complexity_indicators = {
            "multi_standard": context.input_data.get("standard") == "both",
            "large_dataset": input_size > 10000,
            "deep_analysis": context.requirements.get("depth", "standard") == "deep",
            "cross_reference": context.requirements.get("cross_reference", False),
            "risk_assessment": context.requirements.get("risk_assessment", False)
        }

        score = sum(complexity_indicators.values())

        if score <= 1:
            return TaskComplexity.SIMPLE
        elif score <= 2:
            return TaskComplexity.MODERATE
        elif score <= 3:
            return TaskComplexity.COMPLEX
        else:
            return TaskComplexity.EXPERT


class GatherRequirementsAgent(BaseAgent):
    """Agent for gathering and clarifying requirements."""

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        capability = AgentCapability(
            agent_type=AgentType.GATHER_REQUIREMENTS,
            can_handle=["requirement_gathering", "input_clarification", "scope_definition"],
            complexity_range=(TaskComplexity.SIMPLE, TaskComplexity.MODERATE),
            requires_tools=[],
            produces_outputs=["requirements", "scope", "constraints"],
            estimated_duration_ms=3000
        )

        super().__init__(
            agent_type=AgentType.GATHER_REQUIREMENTS,
            name="gather_requirements",
            description="Gathers and clarifies analysis requirements from user input",
            capability=capability,
            tool_registry=tool_registry
        )

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Execute requirements gathering."""
        input_data = context.input_data

        # Extract requirements from input
        requirements = {
            "object_of_analysis": input_data.get("object", input_data.get("query", "unknown")),
            "scope": input_data.get("scope", "standard"),
            "timeframe": input_data.get("timeframe", "current"),
            "target_audience": input_data.get("target_audience", "practitioner"),
            "language": input_data.get("language", "en"),
            "analysis_type": input_data.get("analysis_type", "compliance")
        }

        # Validate requirements
        if requirements["object_of_analysis"] == "unknown":
            requirements["object_of_analysis"] = await self._clarify_object(context)

        # Update state
        self.update_state("requirements_gathered", True)
        self.update_state("requirements", requirements)

        return {
            "status": "complete",
            "requirements": requirements,
            "clarifications": [],
            "confidence": 0.9
        }

    async def _clarify_object(self, context: AgentContext) -> str:
        """Clarify the object of analysis (would interact with user in real system)."""
        # For now, return a default
        return "product_ingredients"


class EvidenceCollectorAgent(BaseAgent):
    """Agent for collecting evidence from various sources."""

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        capability = AgentCapability(
            agent_type=AgentType.EVIDENCE_COLLECTOR,
            can_handle=["data_collection", "document_fetch", "evidence_aggregation"],
            complexity_range=(TaskComplexity.SIMPLE, TaskComplexity.COMPLEX),
            requires_tools=["web_search", "web_fetch", "knowledge_query"],
            produces_outputs=["evidence_bundle", "documents", "data_sources"],
            estimated_duration_ms=15000
        )

        super().__init__(
            agent_type=AgentType.EVIDENCE_COLLECTOR,
            name="evidence_collector",
            description="Collects authoritative evidence from multiple sources",
            capability=capability,
            tool_registry=tool_registry
        )

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Execute evidence collection."""
        requirements = context.requirements

        evidence_bundle = {
            "current_data": [],
            "authoritative_docs": [],
            "recent_news": [],
            "reference_benchmarks": []
        }

        # Search for current data
        search_result = await self.use_tool(
            "web_search",
            query=f"{requirements['object_of_analysis']} compliance standards",
            max_results=5,
            recency="oneMonth"
        )

        if search_result.success:
            evidence_bundle["current_data"] = search_result.data.get("results", [])

        # Fetch authoritative documents
        fetch_result = await self.use_tool(
            "web_fetch",
            url="https://example.com/compliance-standard"
        )

        if fetch_result.success:
            evidence_bundle["authoritative_docs"].append({
                "title": fetch_result.data.get("title", "Document"),
                "content": fetch_result.data.get("content", ""),
                "source": fetch_result.data.get("url", "")
            })

        # Query knowledge base
        knowledge_result = await self.use_tool(
            "knowledge_query",
            query=requirements["object_of_analysis"],
            max_results=3
        )

        if knowledge_result.success:
            evidence_bundle["reference_benchmarks"] = knowledge_result.data.get("results", [])

        self.update_state("evidence_collected", True)
        self.update_state("evidence_count", len(str(evidence_bundle)))

        return {
            "status": "complete",
            "evidence_bundle": evidence_bundle,
            "sources_used": len(evidence_bundle["current_data"]) + len(evidence_bundle["authoritative_docs"]),
            "confidence": 0.85
        }


class CoreAnalyzerAgent(BaseAgent):
    """Agent for performing core compliance analysis."""

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        capability = AgentCapability(
            agent_type=AgentType.CORE_ANALYZER,
            can_handle=["compliance_analysis", "ingredient_scan", "risk_assessment"],
            complexity_range=(TaskComplexity.MODERATE, TaskComplexity.EXPERT),
            requires_tools=["compliance_analysis"],
            produces_outputs=["analysis_results", "scorecard", "flags"],
            estimated_duration_ms=20000
        )

        super().__init__(
            agent_type=AgentType.CORE_ANALYZER,
            name="core_analyzer",
            description="Performs detailed Halal/Kosher compliance analysis",
            capability=capability,
            tool_registry=tool_registry
        )

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Execute core analysis."""
        input_data = context.input_data
        evidence = context.state.get("evidence_bundle", {})

        # Perform compliance analysis
        analysis_result = await self.use_tool(
            "compliance_analysis",
            ingredients=input_data.get("ingredients", []),
            standard=input_data.get("standard", "both"),
            strict_mode=context.constraints.get("strict_mode", False)
        )

        if not analysis_result.success:
            return {
                "status": "failed",
                "error": analysis_result.error,
                "confidence": 0.0
            }

        analysis_data = analysis_result.data

        self.update_state("analysis_complete", True)
        self.update_state("overall_status", analysis_data.get("overall_status", "unknown"))

        return {
            "status": "complete",
            "analysis_results": analysis_data,
            "overall_status": analysis_data.get("overall_status"),
            "flags": analysis_data.get("flags", []),
            "confidence": 0.9
        }


class KnowledgeUpdaterAgent(BaseAgent):
    """Agent for querying and updating knowledge base."""

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        capability = AgentCapability(
            agent_type=AgentType.KNOWLEDGE_UPDATER,
            can_handle=["knowledge_query", "citation_retrieval", "evidence_tiering"],
            complexity_range=(TaskComplexity.SIMPLE, TaskComplexity.MODERATE),
            requires_tools=["knowledge_query"],
            produces_outputs=["citations", "evidence_entries", "tier_labels"],
            estimated_duration_ms=5000
        )

        super().__init__(
            agent_type=AgentType.KNOWLEDGE_UPDATER,
            name="knowledge_updater",
            description="Queries knowledge base for academic evidence",
            capability=capability,
            tool_registry=tool_registry
        )

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Execute knowledge query."""
        keywords = context.input_data.get("keywords", [])

        knowledge_entries = []
        for keyword in keywords[:3]:
            result = await self.use_tool(
                "knowledge_query",
                query=keyword,
                max_results=2
            )

            if result.success:
                knowledge_entries.extend(result.data.get("results", []))

        self.update_state("knowledge_queried", True)
        self.update_state("entries_found", len(knowledge_entries))

        return {
            "status": "complete",
            "knowledge_entries": knowledge_entries,
            "total_entries": len(knowledge_entries),
            "coverage_rating": min(len(knowledge_entries) / 5, 1.0),
            "confidence": 0.8
        }


class AdvisorAgent(BaseAgent):
    """Agent for synthesizing recommendations and conclusions."""

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        capability = AgentCapability(
            agent_type=AgentType.ADVISOR,
            can_handle=["synthesis", "recommendation", "risk_disclosure"],
            complexity_range=(TaskComplexity.MODERATE, TaskComplexity.EXPERT),
            requires_tools=[],
            produces_outputs=["recommendation", "conclusion", "action_plan"],
            estimated_duration_ms=10000
        )

        super().__init__(
            agent_type=AgentType.ADVISOR,
            name="advisor",
            description="Synthesizes analysis into recommendations with risk disclosure",
            capability=capability,
            tool_registry=tool_registry
        )

    async def _execute(self, context: AgentContext) -> Dict[str, Any]:
        """Execute advisory synthesis."""
        analysis = context.state.get("analysis_results", {})
        evidence = context.state.get("evidence_bundle", {})
        knowledge = context.state.get("knowledge_entries", [])

        # Determine verdict
        overall_status = analysis.get("overall_status", "inconclusive")

        verdict_map = {
            "compliant": "Compliant",
            "conditional": "Conditional (source verification required)",
            "non_compliant": "Non-Compliant",
            "inconclusive": "Inconclusive"
        }

        verdict = verdict_map.get(overall_status, "Inconclusive")

        # Build conclusion
        conclusion = {
            "verdict": verdict,
            "confidence": 0.85,
            "key_risks": analysis.get("flags", []),
            "evidence_chain": self._build_evidence_chain(evidence, knowledge),
            "recommended_actions": self._generate_actions(overall_status),
            "disclosure": self._generate_disclosure(overall_status),
            "scenarios": self._generate_scenarios(overall_status)
        }

        self.update_state("advisory_complete", True)
        self.update_state("verdict", verdict)

        return {
            "status": "complete",
            "conclusion": conclusion,
            "confidence": 0.9
        }

    def _build_evidence_chain(self, evidence: Dict, knowledge: List) -> List[Dict]:
        """Build evidence chain from collected data."""
        chain = []

        for doc in evidence.get("authoritative_docs", []):
            chain.append({
                "type": "authoritative",
                "source": doc.get("source", "unknown"),
                "tier": "1"
            })

        for entry in knowledge:
            chain.append({
                "type": "academic",
                "source": entry.get("id", "unknown"),
                "tier": entry.get("tier", "3")
            })

        return chain

    def _generate_actions(self, status: str) -> List[str]:
        """Generate recommended actions based on status."""
        if status == "compliant":
            return ["Maintain current compliance standards", "Schedule periodic review"]
        elif status == "conditional":
            return ["Verify source certifications", "Document traceability", "Schedule follow-up audit"]
        elif status == "non_compliant":
            return ["Immediate remediation required", "Identify alternative sources", "Review certification process"]
        else:
            return ["Gather additional information", "Consult certification authority", "Document uncertainty"]

    def _generate_disclosure(self, status: str) -> str:
        """Generate risk disclosure statement."""
        if status == "compliant":
            return "Analysis based on current standards and available data. Compliance may change with updated regulations."
        elif status == "conditional":
            return "Compliance status depends on source verification. Additional documentation required for definitive assessment."
        elif status == "non_compliant":
            return "Significant non-compliance identified. Immediate action required. Consult certification authority for remediation guidance."
        else:
            return "Insufficient data for conclusive assessment. Additional verification needed. Recommendations are preliminary."

    def _generate_scenarios(self, status: str) -> Dict[str, str]:
        """Generate scenario analysis."""
        return {
            "best_case": "Full compliance achieved with source verification" if status != "non_compliant" else "Remediation possible with alternative sources",
            "base_case": f"Current assessment indicates {status}",
            "worst_case": "Certification not possible without significant changes" if status in ["non_compliant", "inconclusive"] else "Minor adjustments needed for full compliance"
        }


class AgentRouter:
    """
    Intelligent router that selects and orchestrates agent chains.

    The router analyzes task requirements and dynamically determines
    the optimal agent chain and execution mode.
    """

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        hook_registry: Optional[HookRegistry] = None,
        config: Optional[SystemConfig] = None
    ):
        self.tool_registry = tool_registry or get_tool_registry()
        self.hook_registry = hook_registry or get_hook_registry()
        self.config = config or get_config()

        # Register available agents
        self._agents: Dict[AgentType, BaseAgent] = {}
        self._register_default_agents()

        # Routing statistics
        self._routing_stats = {
            "total_routes": 0,
            "agent_usage": {},
            "execution_mode_usage": {}
        }

    def _register_default_agents(self):
        """Register default agents."""
        self._agents[AgentType.GATHER_REQUIREMENTS] = GatherRequirementsAgent(self.tool_registry)
        self._agents[AgentType.EVIDENCE_COLLECTOR] = EvidenceCollectorAgent(self.tool_registry)
        self._agents[AgentType.CORE_ANALYZER] = CoreAnalyzerAgent(self.tool_registry)
        self._agents[AgentType.KNOWLEDGE_UPDATER] = KnowledgeUpdaterAgent(self.tool_registry)
        self._agents[AgentType.ADVISOR] = AdvisorAgent(self.tool_registry)

        logger.info(f"Registered {len(self._agents)} default agents")

    def register_agent(self, agent: BaseAgent):
        """Register a custom agent."""
        self._agents[agent.agent_type] = agent
        logger.info(f"Registered custom agent: {agent.name}")

    def route(self, context: AgentContext) -> RouteDecision:
        """
        Determine optimal agent chain and execution mode.

        Uses chain-of-thought reasoning to analyze requirements and
        select the best route.
        """
        # Analyze task characteristics
        complexity = self._analyze_complexity(context)
        required_capabilities = self._identify_required_capabilities(context)
        constraints = context.constraints

        # Build reasoning chain
        reasoning_steps = []

        # Step 1: Determine required agents
        required_agents = self._select_required_agents(required_capabilities, complexity)
        reasoning_steps.append(f"Selected agents: {[a.value for a in required_agents]}")

        # Step 2: Determine execution mode
        execution_mode = self._determine_execution_mode(required_agents, constraints)
        reasoning_steps.append(f"Execution mode: {execution_mode.value}")

        # Step 3: Validate against constraints
        if constraints.get("max_parallel_agents", 5) < len(required_agents):
            execution_mode = ExecutionMode.SEQUENTIAL
            reasoning_steps.append("Adjusted to sequential due to parallel limit")

        # Step 4: Calculate confidence
        confidence = self._calculate_routing_confidence(context, required_agents)
        reasoning_steps.append(f"Routing confidence: {confidence:.2f}")

        # Generate alternative routes
        alternatives = self._generate_alternatives(required_agents, execution_mode)

        reasoning = "\n".join(reasoning_steps)

        decision = RouteDecision(
            selected_agents=required_agents,
            execution_mode=execution_mode,
            reasoning=reasoning,
            confidence=confidence,
            alternative_routes=alternatives,
            metadata={
                "complexity": complexity.value,
                "required_capabilities": required_capabilities,
                "reasoning_steps": reasoning_steps
            }
        )

        # Update statistics
        self._routing_stats["total_routes"] += 1
        for agent in required_agents:
            self._routing_stats["agent_usage"][agent.value] = self._routing_stats["agent_usage"].get(agent.value, 0) + 1
        self._routing_stats["execution_mode_usage"][execution_mode.value] = self._routing_stats["execution_mode_usage"].get(execution_mode.value, 0) + 1

        return decision

    def _analyze_complexity(self, context: AgentContext) -> TaskComplexity:
        """Analyze task complexity from context."""
        input_size = len(json.dumps(context.input_data))

        complexity_factors = {
            "multi_standard": context.input_data.get("standard") == "both",
            "large_dataset": input_size > 10000,
            "deep_analysis": context.requirements.get("depth") == "deep",
            "cross_reference": context.requirements.get("cross_reference", False),
            "risk_assessment": context.requirements.get("risk_assessment", False),
            "uncertain_input": context.input_data.get("confidence", 1.0) < 0.7
        }

        score = sum(complexity_factors.values())

        if score <= 1:
            return TaskComplexity.SIMPLE
        elif score <= 2:
            return TaskComplexity.MODERATE
        elif score <= 4:
            return TaskComplexity.COMPLEX
        else:
            return TaskComplexity.EXPERT

    def _identify_required_capabilities(self, context: AgentContext) -> Set[str]:
        """Identify required capabilities from requirements."""
        capabilities = set()

        requirements = context.requirements
        input_data = context.input_data

        # Basic requirements
        if "object" in input_data or "query" in input_data:
            capabilities.add("requirement_gathering")

        # Evidence collection needed
        if requirements.get("need_evidence", True):
            capabilities.add("data_collection")

        # Analysis needed
        if requirements.get("need_analysis", True):
            capabilities.add("compliance_analysis")

        # Knowledge base needed
        if requirements.get("need_knowledge", True):
            capabilities.add("knowledge_query")

        # Advisory needed
        if requirements.get("need_advisory", True):
            capabilities.add("synthesis")

        return capabilities

    def _select_required_agents(
        self,
        capabilities: Set[str],
        complexity: TaskComplexity
    ) -> List[AgentType]:
        """Select agents that can handle required capabilities."""
        selected = []
        covered_capabilities = set()

        # Always start with requirements gathering
        if "requirement_gathering" in capabilities:
            selected.append(AgentType.GATHER_REQUIREMENTS)
            covered_capabilities.add("requirement_gathering")

        # Add evidence collector
        if "data_collection" in capabilities:
            selected.append(AgentType.EVIDENCE_COLLECTOR)
            covered_capabilities.update(self._agents[AgentType.EVIDENCE_COLLECTOR].capability.can_handle)

        # Add core analyzer
        if "compliance_analysis" in capabilities:
            selected.append(AgentType.CORE_ANALYZER)
            covered_capabilities.update(self._agents[AgentType.CORE_ANALYZER].capability.can_handle)

        # Add knowledge updater
        if "knowledge_query" in capabilities:
            selected.append(AgentType.KNOWLEDGE_UPDATER)
            covered_capabilities.update(self._agents[AgentType.KNOWLEDGE_UPDATER].capability.can_handle)

        # Add advisor
        if "synthesis" in capabilities:
            selected.append(AgentType.ADVISOR)
            covered_capabilities.update(self._agents[AgentType.ADVISOR].capability.can_handle)

        return selected

    def _determine_execution_mode(
        self,
        agents: List[AgentType],
        constraints: Dict[str, Any]
    ) -> ExecutionMode:
        """Determine optimal execution mode."""
        max_parallel = constraints.get("max_parallel_agents", 5)
        force_mode = constraints.get("force_execution_mode")

        if force_mode:
            return ExecutionMode(force_mode)

        if len(agents) <= 1:
            return ExecutionMode.SEQUENTIAL

        if len(agents) <= max_parallel and constraints.get("allow_parallel", True):
            # Check if agents have dependencies
            dependencies = self._check_agent_dependencies(agents)
            if not dependencies:
                return ExecutionMode.PARALLEL
            else:
                return ExecutionMode.HYBRID

        return ExecutionMode.SEQUENTIAL

    def _check_agent_dependencies(self, agents: List[AgentType]) -> bool:
        """Check if agents have dependencies that prevent parallel execution."""
        # Gather requirements must always be first
        if AgentType.GATHER_REQUIREMENTS in agents and agents.index(AgentType.GATHER_REQUIREMENTS) > 0:
            return True

        # Advisor must be last
        if AgentType.ADVISOR in agents and agents.index(AgentType.ADVISOR) < len(agents) - 1:
            return True

        return False

    def _calculate_routing_confidence(self, context: AgentContext, agents: List[AgentType]) -> float:
        """Calculate confidence in routing decision."""
        base_confidence = 0.8

        # Increase confidence if all required capabilities are covered
        required_capabilities = self._identify_required_capabilities(context)
        covered_capabilities = set()

        for agent_type in agents:
            agent = self._agents[agent_type]
            covered_capabilities.update(agent.capability.can_handle)

        coverage_ratio = len(covered_capabilities & required_capabilities) / len(required_capabilities)
        base_confidence += coverage_ratio * 0.1

        # Decrease confidence for high complexity
        complexity = self._analyze_complexity(context)
        if complexity == TaskComplexity.EXPERT:
            base_confidence -= 0.1

        return min(max(base_confidence, 0.0), 1.0)

    def _generate_alternatives(
        self,
        selected_agents: List[AgentType],
        execution_mode: ExecutionMode
    ) -> List[Dict[str, Any]]:
        """Generate alternative routing options."""
        alternatives = []

        # Alternative 1: Sequential execution
        if execution_mode != ExecutionMode.SEQUENTIAL:
            alternatives.append({
                "agents": [a.value for a in selected_agents],
                "mode": ExecutionMode.SEQUENTIAL.value,
                "reason": "Safer sequential execution"
            })

        # Alternative 2: Skip optional agents
        optional_agents = [AgentType.KNOWLEDGE_UPDATER]
        filtered_agents = [a for a in selected_agents if a not in optional_agents]

        if filtered_agents != selected_agents:
            alternatives.append({
                "agents": [a.value for a in filtered_agents],
                "mode": execution_mode.value,
                "reason": "Skip optional knowledge update"
            })

        return alternatives

    async def execute_route(
        self,
        decision: RouteDecision,
        context: AgentContext
    ) -> Dict[str, Any]:
        """
        Execute the selected route with agents.

        Orchestrates agent execution based on the routing decision.
        """
        emitter = create_emitter(context.correlation_id).with_agent("router")

        await emitter.init(
            route_decision=decision.to_dict() if hasattr(decision, 'to_dict') else {
                "selected_agents": [a.value for a in decision.selected_agents],
                "execution_mode": decision.execution_mode.value,
                "reasoning": decision.reasoning,
                "confidence": decision.confidence
            }
        )

        results = {}
        execution_order = decision.selected_agents

        try:
            if decision.execution_mode == ExecutionMode.SEQUENTIAL:
                results = await self._execute_sequential(execution_order, context)

            elif decision.execution_mode == ExecutionMode.PARALLEL:
                results = await self._execute_parallel(execution_order, context)

            elif decision.execution_mode == ExecutionMode.HYBRID:
                results = await self._execute_hybrid(execution_order, context)

            else:  # ADAPTIVE
                results = await self._execute_adaptive(execution_order, context, decision)

            await emitter.complete(results=results)

            return results

        except Exception as e:
            await emitter.error(e)
            raise
        finally:
            await emitter.cleanup()

    async def _execute_sequential(
        self,
        agents: List[AgentType],
        context: AgentContext
    ) -> Dict[str, Any]:
        """Execute agents sequentially."""
        results = {}

        for agent_type in agents:
            agent = self._agents[agent_type]

            # Update context with previous results
            context.state.update(results)

            result = await agent.execute(context)
            results[agent.name] = result

            # Stop if agent failed
            if result.get("status") == "failed":
                logger.warning(f"Agent '{agent.name}' failed, stopping chain")
                break

        return results

    async def _execute_parallel(
        self,
        agents: List[AgentType],
        context: AgentContext
    ) -> Dict[str, Any]:
        """Execute agents in parallel."""
        tasks = []

        for agent_type in agents:
            agent = self._agents[agent_type]

            # Create copy of context for each agent
            agent_context = AgentContext(
                task_id=context.task_id,
                input_data=context.input_data.copy(),
                requirements=context.requirements.copy(),
                constraints=context.constraints.copy(),
                state=context.state.copy(),
                metadata=context.metadata.copy(),
                correlation_id=context.correlation_id
            )

            task = agent.execute(agent_context)
            tasks.append((agent.name, task))

        # Execute all tasks in parallel
        results = {}
        completed, _ = await asyncio.wait(
            [task for _, task in tasks],
            timeout=self.config.llm.timeout_ms / 1000
        )

        for (name, task), _ in zip(tasks, completed):
            results[name] = task.result()

        return results

    async def _execute_hybrid(
        self,
        agents: List[AgentType],
        context: AgentContext
    ) -> Dict[str, Any]:
        """Execute agents in hybrid mode (some parallel, some sequential)."""
        results = {}

        # First pass: gather requirements (must be first)
        if AgentType.GATHER_REQUIREMENTS in agents:
            agent = self._agents[AgentType.GATHER_REQUIREMENTS]
            result = await agent.execute(context)
            results[agent.name] = result
            context.state.update(result)

        # Second pass: execute collectors and analyzers in parallel
        parallel_agents = [
            a for a in agents
            if a in [AgentType.EVIDENCE_COLLECTOR, AgentType.CORE_ANALYZER, AgentType.KNOWLEDGE_UPDATER]
        ]

        if parallel_agents:
            tasks = []
            for agent_type in parallel_agents:
                agent = self._agents[agent_type]
                agent_context = AgentContext(
                    task_id=context.task_id,
                    input_data=context.input_data.copy(),
                    requirements=context.requirements.copy(),
                    constraints=context.constraints.copy(),
                    state=context.state.copy(),
                    metadata=context.metadata.copy(),
                    correlation_id=context.correlation_id
                )
                tasks.append((agent.name, agent.execute(agent_context)))

            for name, task in tasks:
                result = await task
                results[name] = result
                context.state.update(result)

        # Final pass: advisor (must be last)
        if AgentType.ADVISOR in agents:
            agent = self._agents[AgentType.ADVISOR]
            result = await agent.execute(context)
            results[agent.name] = result

        return results

    async def _execute_adaptive(
        self,
        agents: List[AgentType],
        context: AgentContext,
        decision: RouteDecision
    ) -> Dict[str, Any]:
        """Execute agents with adaptive mode switching based on results."""
        # Start with hybrid mode
        results = await self._execute_hybrid(agents, context)

        # Check if we need to retry with different mode
        failures = [name for name, result in results.items() if result.get("status") == "failed"]

        if failures and decision.confidence < 0.9:
            logger.info(f"Adaptive mode: Retrying failed agents with sequential mode")

            # Retry failed agents sequentially
            for agent_type in agents:
                agent = self._agents[agent_type]
                if agent.name in failures:
                    context.state.update(results)
                    result = await agent.execute(context)
                    results[agent.name] = result

        return results

    def get_routing_stats(self) -> Dict[str, Any]:
        """Get routing statistics."""
        return self._routing_stats.copy()


# Global router instance
_global_router: Optional[AgentRouter] = None


def get_agent_router() -> AgentRouter:
    """Get the global agent router (singleton pattern)."""
    global _global_router
    if _global_router is None:
        _global_router = AgentRouter()
    return _global_router


async def execute_task(
    input_data: Dict[str, Any],
    requirements: Optional[Dict[str, Any]] = None,
    constraints: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Convenience function to execute a task through the router.

    Args:
        input_data: Task input data
        requirements: Task requirements
        constraints: Execution constraints
        correlation_id: Optional correlation ID for tracking

    Returns:
        Dict containing execution results
    """
    router = get_agent_router()

    # Create execution context
    context = AgentContext(
        task_id=f"task_{datetime.utcnow().timestamp()}",
        input_data=input_data,
        requirements=requirements or {},
        constraints=constraints or {},
        correlation_id=correlation_id
    )

    # Route the task
    decision = router.route(context)

    logger.info(f"Routing decision: {decision.execution_mode.value} mode with {len(decision.selected_agents)} agents")

    # Execute the route
    results = await router.execute_route(decision, context)

    return {
        "results": results,
        "route_decision": {
            "agents": [a.value for a in decision.selected_agents],
            "mode": decision.execution_mode.value,
            "confidence": decision.confidence
        },
        "stats": router.get_routing_stats()
    }
