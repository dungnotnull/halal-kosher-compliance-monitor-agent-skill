# halal-kosher-compliance-monitor

**Halal/Kosher Food Standard Compliance Monitor — v2.0.0**

[![Claude Skill](https://img.shields.io/badge/Claude-Skill-blue)](https://claude.ai/claude-code)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.com/downloads/)
[![Status: Production Ready](https://img.shields.io/badge/Status-Production%20Ready-brightgreen.svg)](PRODUCTION-READY.md)
[![CI/CD Pipeline](https://github.com/your-org/halal-kosher-compliance-monitor/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/your-org/halal-kosher-compliance-monitor/actions/workflows/ci-cd.yml)
[![Code Coverage](https://codecov.io/gh/your-org/halal-kosher-compliance-monitor/branch/main/graph/badge.svg)](https://codecov.io/gh/your-org/halal-kosher-compliance-monitor)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Type Checked: mypy](https://img.shields.io/badge/type%20checked-mypy-167116.svg)](https://github.com/python/mypy)

A production-grade flexible agent system for **Halal & Kosher Food Certification Compliance** — intelligent routing,
comprehensive error handling, graceful degradation, and continuous self-improvement.

## Architecture v2.0

**Flexible Agent System with Chain-of-Thought Routing**

```
User Input → Agent Router → Agent Chain → Hooks → Tools → Quality Gates → Output
                ↓
        Dynamic Agent Selection
        - GatherRequirementsAgent
        - EvidenceCollectorAgent
        - CoreAnalyzerAgent
        - KnowledgeUpdaterAgent
        - AdvisorAgent
```

## Features

### Core Capabilities
- **Intelligent Agent Routing**: Automatic selection based on task complexity and requirements
- **Parallel Execution**: Multiple agents run concurrently when dependencies allow
- **Circuit Breakers**: Prevent cascading failures with automatic recovery
- **Graceful Degradation**: 4-level degradation with explicit limitation flags
- **Comprehensive Error Handling**: Automatic classification, recovery strategies, structured logging
- **Multi-level Caching**: Tool results, knowledge queries, skill resolution, routing decisions
- **Event-driven Architecture**: Hooks for all lifecycle events with context propagation
- **Type-safe Configuration**: Dataclass-based config with validation and hot-reload

### Domain Features
- Real-time data aggregation from authoritative Halal & Kosher Food Certification Compliance sources
- Systematic domain analysis methods with ingredient scanning
- Academic research integration with auto-updating knowledge base
- Risk/limitation-disclosed outputs with scenario coverage
- Self-improving knowledge pipeline (weekly crawl)
- Cross-contamination and traceability assessment
- Certification audit process mapping

## Installation

```bash
# Clone the repository
git clone https://github.com/your-org/halal-kosher-compliance-monitor.git
cd halal-kosher-compliance-monitor

# Install dependencies
pip install -r requirements.txt

# Install skill files to Claude Code
cp -r skills/* ~/.claude/skills/
```

## Usage

### Basic Command Line

```bash
/halal-kosher-compliance-monitor "Analyze ingredients E120, gelatin, enzymes for Halal and Kosher compliance"
```

### Python API

```python
from halal_kosher_compliance_monitor import execute_task

result = await execute_task(
    input_data={
        "ingredients": ["E120", "gelatin", "enzymes"],
        "standard": "both"
    },
    requirements={
        "need_evidence": True,
        "need_analysis": True,
        "depth": "standard",
        "cross_reference": True,
        "risk_assessment": True
    },
    constraints={
        "max_parallel_agents": 3,
        "allow_parallel": True,
        "strict_mode": False
    }
)
```

### Advanced Usage with Agent Router

```python
from halal_kosher_compliance_monitor import (
    get_agent_router, AgentContext, AgentType
)

router = get_agent_router()

context = AgentContext(
    task_id="compliance-analysis-001",
    input_data={"ingredients": ["E120"], "standard": "halal"},
    requirements={
        "need_evidence": True,
        "need_analysis": True,
        "need_knowledge": True,
        "need_advisory": True
    },
    constraints={"allow_parallel": True}
)

# Get routing decision
decision = router.route(context)

# Execute the route
results = await router.execute_route(decision, context)
```

## Architecture

### Component Hierarchy

```
halal-kosher-compliance-monitor (Main Skill)
├── Core Systems
│   ├── config/settings.py — Configuration management
│   ├── hooks/system.py — Lifecycle hooks and event emission
│   ├── core/registry.py — Skill registration and resolution
│   ├── core/router.py — Agent chain-of-thought router
│   ├── core/tools.py — Tool definitions and execution
│   └── core/errors.py — Error handling and recovery
│
├── Agents (Specialized)
│   ├── GatherRequirementsAgent — Intake and requirements clarification
│   ├── EvidenceCollectorAgent — Multi-source data aggregation
│   ├── CoreAnalyzerAgent — Compliance analysis engine
│   ├── KnowledgeUpdaterAgent — Academic evidence integration
│   └── AdvisorAgent — Synthesis and recommendation
│
└── Supporting Systems
    ├── tools/knowledge_updater.py — Knowledge crawl pipeline
    ├── SECOND-KNOWLEDGE-BRAIN.md — Living knowledge base
    └── tests/ — Comprehensive test scenarios
```

### Execution Flow

```
1. User Input → Language Detection
2. Router Analysis → Task Complexity Assessment
3. Agent Selection → Capability Matching
4. Execution Mode Decision → Sequential/Parallel/Hybrid/Adaptive
5. Agent Chain Execution → With Hooks and Context Propagation
6. Quality Gate Validation → U1-U6 + G1-G4
7. Result Synthesis → Evidence-backed, Risk-disclosed Output
```

See `PROJECT-detail.md` for the full architecture diagram and `SKILL.md` for the complete registry documentation.

## Quality Gates
Universal gates U1–U6 plus domain gates defined in `skills/main.md`.

## Quality Gates

### Universal Gates (U1-U6)
- **U1**: ≥3 sources cited, ≥1 academic/authoritative
- **U2**: Disclosure/limitations before recommendation
- **U3**: Evidence hierarchy stated per source (Tier 1–4)
- **U4**: Language matches user preference
- **U5**: Output uses declared template (all sections)
- **U6**: Every claim traceable to ≥1 source or flagged

### Domain Gates (G1-G4)
- **G1**: Ingredient scan complete (E-numbers/enzymes/gelatin)
- **G2**: Halal & Kosher criteria both checked
- **G3**: Cross-contamination & traceability assessed
- **G4**: Certification/audit process mapped

## Data Sources
- JAKIM/ESMA Halal standards
- OU Kosher / CRC certification references
- Codex Alimentarius (HALAL/CXG, Kosher)
- Islamic/Jewish dietary-law references
- Ingredient/additive databases (E-numbers)
- ISO 22000/HACCP food safety
- Academic journals (Food Control, Journal of Ethnic Foods)

## Testing

```bash
# Run all test scenarios
python tools/run_test_scenarios.py --all

# Run specific scenario
python tools/run_test_scenarios.py --scenario standard-analysis

# Run knowledge updater tests
python tools/test_knowledge_updater.py
```

Test scenarios are defined in `tests/test-scenarios.md` with 5 comprehensive scenarios covering standard analysis, minimal input, comparison, risk/conflict, and degraded mode.

## Knowledge Base
`SECOND-KNOWLEDGE-BRAIN.md` is auto-updated weekly via `tools/knowledge_updater.py` with:
- Academic paper crawling from ArXiv and Semantic Scholar
- RSS feed aggregation from domain sources
- SHA256 deduplication
- Composite scoring (recency + relevance + citation count)

## Configuration

### Environment Variables

```bash
# System Configuration
export HKCM_ENV=production
export HKCM_CONFIG_PATH=config/default.json

# LLM Configuration
export HKCM_LLM_PROVIDER=anthropic
export HKCM_LLM_MODEL=claude-3-5-sonnet-20241022
export HKCM_LLM_TEMPERATURE=0.3

# Feature Flags
export HKCM_ENABLE_ROUTER=true
export HKCM_ENABLE_HOOKS=true
export HKCM_MAX_PARALLEL_AGENTS=5

# Logging
export HKCM_LOG_LEVEL=INFO
export HKCM_LOG_STRUCTURED=true
```

### Configuration File

See `config/default.json` for complete configuration options. All settings support hot-reload.

## Documentation

- **SKILL.md**: Complete registry and architecture documentation
- **PROJECT-detail.md**: Full technical specification
- **PROJECT-DEVELOPMENT-PHASE-TRACKING.md**: Development roadmap and progress
- **DEVELOPMENT-TRACKING.md**: Detailed development log with decisions
- **PRODUCTION-READY.md**: Production readiness checklist

## Roadmap

### v2.0.0 (Current) — Production Release
- [x] Flexible agent architecture with dynamic routing
- [x] Comprehensive error handling and circuit breakers
- [x] Event-driven hooks system
- [x] Multi-level caching and parallel execution
- [x] Type-safe configuration management
- [x] Complete documentation and testing

### v2.1.0 (Planned)
- [ ] Distributed agent execution across processes
- [ ] Persistent caching with Redis
- [ ] Advanced analytics dashboard
- [ ] Custom agent builder UI

### v2.2.0 (Considered)
- [ ] Multi-language support beyond EN/VI
- [ ] Plugin system for external tools
- [ ] GraphQL API for queries
- [ ] Real-time collaboration features

## License
MIT — see LICENSE.

## Citation
```bibtex
@software{halal-kosher-compliance-monitor,
  title = {halal-kosher-compliance-monitor: Halal/Kosher Food Standard Compliance Monitor},
  year = {2026},
  version = {1.0.0}
}
```


## Why This Skill

Halal & Kosher Food Certification Compliance practitioners face fragmented data, inconsistent methodology, and tools
that do not self-improve. This skill unifies authoritative real-time data, recognized
domain methods, and a continuously-updated academic knowledge base into one
evidence-backed, risk-disclosed workflow.

## Roadmap

- [x] Phase 0: Architecture
- [x] Phase 1: Core sub-skills (5)
- [x] Phase 2: Main harness + gates
- [x] Phase 3: Knowledge pipeline
- [x] Phase 4: Testing
- [x] Phase 5: Integration & polish â€” PRODUCTION READY v1.0.0
