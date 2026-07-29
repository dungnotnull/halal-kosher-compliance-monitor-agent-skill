"""
Runtime Integration Tests for halal-kosher-compliance-monitor v2.0.0

These tests verify that all v2.0.0 systems work together correctly.
Run with: python tests/test_runtime_integration.py
"""

import asyncio
import sys
import traceback
from pathlib import Path
from typing import Dict, Any, List

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


class TestResult:
    """Simple test result tracker."""
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.errors: List[str] = []

    def record_pass(self, test_name: str):
        self.total += 1
        self.passed += 1
        print(f"✓ {test_name}")

    def record_fail(self, test_name: str, error: str):
        self.total += 1
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"✗ {test_name}")
        print(f"  Error: {error}")

    def summary(self) -> bool:
        print(f"\n{'='*60}")
        print(f"Test Results: {self.passed}/{self.total} passed")
        if self.failed > 0:
            print(f"Failed Tests:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*60}")
        return self.failed == 0


def test_imports() -> TestResult:
    """Test that all v2.0.0 modules can be imported."""
    results = TestResult()

    tests = [
        ("Config import", lambda: __import__('config.settings', fromlist=['get_config'])),
        ("Hooks import", lambda: __import__('hooks.system', fromlist=['get_hook_registry'])),
        ("Core registry import", lambda: __import__('core.registry', fromlist=['get_skill_registry'])),
        ("Core router import", lambda: __import__('core.router', fromlist=['get_agent_router'])),
        ("Core tools import", lambda: __import__('core.tools', fromlist=['get_tool_registry'])),
        ("Core errors import", lambda: __import__('core.errors', fromlist=['get_error_handler'])),
        ("Utils import", lambda: __import__('utils.helpers', fromlist=['generate_hash'])),
        ("Package import", lambda: __import__('halal_kosher_compliance_monitor')),
    ]

    for test_name, test_func in tests:
        try:
            test_func()
            results.record_pass(test_name)
        except Exception as e:
            results.record_fail(test_name, str(e))

    return results


def test_config_system() -> TestResult:
    """Test configuration management system."""
    results = TestResult()

    try:
        from config.settings import get_config, SystemConfig

        # Test config loading
        config = get_config()
        results.record_pass("Config system loads")

        # Test config structure
        assert hasattr(config, 'llm'), "Config has llm section"
        assert hasattr(config, 'knowledge'), "Config has knowledge section"
        assert hasattr(config, 'compliance'), "Config has compliance section"
        assert hasattr(config, 'features'), "Config has features section"
        assert hasattr(config, 'logging'), "Config has logging section"
        results.record_pass("Config has all required sections")

        # Test config values
        assert config.llm.provider in ["anthropic", "openai", "cohere", "huggingface"]
        assert 0 <= config.llm.temperature <= 2
        assert config.knowledge.update_interval_hours >= 1
        results.record_pass("Config values are valid")

    except Exception as e:
        results.record_fail("Config system test", str(e))

    return results


def test_hooks_system() -> TestResult:
    """Test hooks system."""
    results = TestResult()

    try:
        from hooks.system import get_hook_registry, HookEvent, HookContext

        # Test registry creation
        registry = get_hook_registry()
        results.record_pass("Hook registry created")

        # Test hook context creation
        context = HookContext(
            event=HookEvent.ON_INIT,
            data={"test": "data"}
        )
        results.record_pass("Hook context created")

        # Test hook stats
        stats = registry.get_stats()
        assert 'total_events' in stats
        assert 'total_handlers' in stats
        results.record_pass("Hook registry stats available")

    except Exception as e:
        results.record_fail("Hooks system test", str(e))

    return results


def test_skill_registry() -> TestResult:
    """Test skill registry system."""
    results = TestResult()

    try:
        from core.registry import get_skill_registry, SkillType

        # Test registry creation
        registry = get_skill_registry()
        results.record_pass("Skill registry created")

        # Test registry stats
        stats = registry.get_stats()
        assert 'total_skills' in stats
        results.record_pass("Skill registry stats available")

    except Exception as e:
        results.record_fail("Skill registry test", str(e))

    return results


def test_agent_router() -> TestResult:
    """Test agent router system."""
    results = TestResult()

    try:
        from core.router import get_agent_router, AgentContext, TaskComplexity

        # Test router creation
        router = get_agent_router()
        results.record_pass("Agent router created")

        # Test agent context creation
        context = AgentContext(
            task_id="test-001",
            input_data={"test": "data"},
            requirements={},
            constraints={}
        )
        results.record_pass("Agent context created")

        # Test routing decision
        decision = router.route(context)
        assert decision.selected_agents is not None
        assert decision.execution_mode is not None
        results.record_pass("Router produces routing decision")

        # Test routing stats
        stats = router.get_routing_stats()
        assert 'total_routes' in stats
        results.record_pass("Router stats available")

    except Exception as e:
        results.record_fail("Agent router test", str(e))

    return results


def test_tool_registry() -> TestResult:
    """Test tool registry system."""
    results = TestResult()

    try:
        from core.tools import get_tool_registry, ToolCategory

        # Test registry creation
        registry = get_tool_registry()
        results.record_pass("Tool registry created")

        # Test tool listing
        tools = registry.list_tools()
        assert isinstance(tools, list)
        results.record_pass("Tool listing works")

        # Test registry stats
        stats = registry.get_stats()
        assert 'total_tools' in stats
        results.record_pass("Tool registry stats available")

    except Exception as e:
        results.record_fail("Tool registry test", str(e))

    return results


def test_error_handler() -> TestResult:
    """Test error handling system."""
    results = TestResult()

    try:
        from core.errors import get_error_handler, ErrorCategory, ErrorSeverity

        # Test handler creation
        handler = get_error_handler()
        results.record_pass("Error handler created")

        # Test error classification
        test_error = ValueError("Test error")
        context = handler.classify_error(test_error, {"test": "context"})
        assert context.category in ErrorCategory
        assert context.severity in ErrorSeverity
        results.record_pass("Error classification works")

        # Test error stats
        stats = handler.get_error_stats()
        assert 'total_errors' in stats
        results.record_pass("Error handler stats available")

    except Exception as e:
        results.record_fail("Error handler test", str(e))

    return results


def test_package_integration() -> TestResult:
    """Test package-level integration."""
    results = TestResult()

    try:
        import halal_kosher_compliance_monitor as hkcm

        # Test package version
        assert hasattr(hkcm, '__version__')
        assert hkcm.__version__ == "2.0.0"
        results.record_pass("Package version correct")

        # Test package info
        info = hkcm.get_system_info()
        assert 'package' in info
        results.record_pass("Package info available")

        # Test config access
        config = hkcm.config()
        assert config is not None
        results.record_pass("Config accessible from package")

    except Exception as e:
        results.record_fail("Package integration test", str(e))

    return results


async def test_async_execution() -> TestResult:
    """Test async execution capabilities."""
    results = TestResult()

    try:
        from core.router import execute_task

        # Test basic task execution
        result = await execute_task(
            input_data={"test": "data"},
            requirements={"need_analysis": False}
        )

        assert result is not None
        assert 'results' in result or 'error' in result
        results.record_pass("Async task execution works")

    except Exception as e:
        results.record_fail("Async execution test", str(e))

    return results


def test_file_structure() -> TestResult:
    """Test that all required files exist."""
    results = TestResult()

    required_files = [
        "config/settings.py",
        "config/default.json",
        "hooks/system.py",
        "core/registry.py",
        "core/router.py",
        "core/tools.py",
        "core/errors.py",
        "utils/helpers.py",
        "__init__.py",
        "SKILL.md",
        "README.md",
        "LICENSE",
        "setup.py",
        "pyproject.toml",
        "requirements.txt"
    ]

    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            results.record_pass(f"File exists: {file_path}")
        else:
            results.record_fail(f"File missing: {file_path}", "File not found")

    return results


def test_configuration_file() -> TestResult:
    """Test configuration file validity."""
    results = TestResult()

    try:
        import json
        config_file = project_root / "config" / "default.json"

        with open(config_file, 'r') as f:
            config = json.load(f)

        # Test config structure
        required_sections = ['llm', 'knowledge', 'compliance', 'features', 'logging']
        for section in required_sections:
            if section in config:
                results.record_pass(f"Config has {section} section")
            else:
                results.record_fail(f"Config missing {section} section", "Section not found")

    except Exception as e:
        results.record_fail("Configuration file test", str(e))

    return results


def run_all_tests() -> bool:
    """Run all integration tests."""
    print("="*60)
    print("Halal-Kosher Compliance Monitor v2.0.0 - Runtime Integration Tests")
    print("="*60)
    print()

    all_passed = True

    # Run sync tests
    test_functions = [
        ("File Structure", test_file_structure),
        ("Configuration File", test_configuration_file),
        ("Import Tests", test_imports),
        ("Config System", test_config_system),
        ("Hooks System", test_hooks_system),
        ("Skill Registry", test_skill_registry),
        ("Agent Router", test_agent_router),
        ("Tool Registry", test_tool_registry),
        ("Error Handler", test_error_handler),
        ("Package Integration", test_package_integration),
    ]

    for test_name, test_func in test_functions:
        print(f"\n{test_name}:")
        print("-" * 40)
        results = test_func()
        if not results.summary():
            all_passed = False

    # Run async tests
    print(f"\nAsync Execution:")
    print("-" * 40)
    try:
        results = asyncio.run(test_async_execution())
        if not results.summary():
            all_passed = False
    except Exception as e:
        print(f"✗ Async tests failed with exception: {e}")
        traceback.print_exc()
        all_passed = False

    # Final result
    print("\n" + "="*60)
    if all_passed:
        print("✓ ALL TESTS PASSED - System is ready for go-live!")
    else:
        print("✗ SOME TESTS FAILED - Review failures above")
    print("="*60)

    return all_passed


if __name__ == "__main__":
    import sys
    success = run_all_tests()
    sys.exit(0 if success else 1)
