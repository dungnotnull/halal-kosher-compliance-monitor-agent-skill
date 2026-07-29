"""
Halal-Kosher Compliance Monitor — Configuration Management System

This module provides type-safe configuration management with environment variables,
LLM parameters, and system-wide feature flags. All configuration values are validated
on initialization and cached for performance.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Literal
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class LogLevel(str, Enum):
    """Log level enumeration with validation."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    COHERE = "cohere"
    HUGGINGFACE = "huggingface"


class ComplianceStandard(str, Enum):
    """Supported compliance standards."""
    HALAL = "halal"
    KOSHER = "kosher"
    BOTH = "both"


@dataclass(frozen=True)
class LLMConfig:
    """LLM configuration parameters."""
    provider: LLMProvider = LLMProvider.ANTHROPIC
    model: str = "claude-3-5-sonnet-20241022"
    temperature: float = 0.3
    max_tokens: int = 8192
    timeout_ms: int = 120000
    max_retries: int = 3
    retry_delay_ms: int = 1000
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600


@dataclass(frozen=True)
class KnowledgeConfig:
    """Knowledge base configuration."""
    update_interval_hours: int = 168
    max_entries: int = 10000
    dedup_enabled: bool = True
    scoring_weights: Dict[str, float] = field(default_factory=lambda: {
        "recency": 0.4,
        "relevance": 0.4,
        "citation_count": 0.2
    })
    sources: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ComplianceConfig:
    """Compliance analysis configuration."""
    default_standard: ComplianceStandard = ComplianceStandard.BOTH
    strict_mode: bool = False
    enable_cross_contamination_check: bool = True
    enable_traceability_check: bool = True
    certification_authorities: Dict[str, List[str]] = field(default_factory=lambda: {
        "halal": ["JAKIM", "ESMA", "MUI", "HFA"],
        "kosher": ["OU", "CRC", "OK", "KOF-K"]
    })


@dataclass(frozen=True)
class FeatureFlags:
    """System-wide feature flags."""
    enable_agent_router: bool = True
    enable_hooks: bool = True
    enable_caching: bool = True
    enable_metrics: bool = True
    enable_trace: bool = False
    enable_auto_fix: bool = True
    max_parallel_agents: int = 5
    graceful_degradation: bool = True


@dataclass(frozen=True)
class LoggingConfig:
    """Logging configuration."""
    level: LogLevel = LogLevel.INFO
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file: Optional[Path] = None
    max_size_mb: int = 100
    backup_count: int = 5
    enable_console: bool = True
    enable_structured: bool = True


@dataclass(frozen=True)
class SystemConfig:
    """Main system configuration container."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    knowledge: KnowledgeConfig = field(default_factory=KnowledgeConfig)
    compliance: ComplianceConfig = field(default_factory=ComplianceConfig)
    features: FeatureFlags = field(default_factory=FeatureFlags)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    environment: Literal["development", "staging", "production"] = "production"
    version: str = "2.0.0"

    @classmethod
    def from_env(cls) -> "SystemConfig":
        """Load configuration from environment variables with fallback to defaults."""
        env = os.environ.get("HKCM_ENV", "production")

        llm_config = LLMConfig(
            provider=LLMProvider(os.environ.get("HKCM_LLM_PROVIDER", "anthropic")),
            model=os.environ.get("HKCM_LLM_MODEL", "claude-3-5-sonnet-20241022"),
            temperature=float(os.environ.get("HKCM_LLM_TEMPERATURE", "0.3")),
            max_tokens=int(os.environ.get("HKCM_LLM_MAX_TOKENS", "8192")),
            timeout_ms=int(os.environ.get("HKCM_LLM_TIMEOUT_MS", "120000")),
            max_retries=int(os.environ.get("HKCM_LLM_MAX_RETRIES", "3")),
            retry_delay_ms=int(os.environ.get("HKCM_LLM_RETRY_DELAY_MS", "1000")),
            enable_caching=os.environ.get("HKCM_LLM_ENABLE_CACHING", "true").lower() == "true",
            cache_ttl_seconds=int(os.environ.get("HKCM_LLM_CACHE_TTL", "3600"))
        )

        knowledge_config = KnowledgeConfig(
            update_interval_hours=int(os.environ.get("HKCM_KNOWLEDGE_UPDATE_INTERVAL", "168")),
            max_entries=int(os.environ.get("HKCM_KNOWLEDGE_MAX_ENTRIES", "10000")),
            dedup_enabled=os.environ.get("HKCM_KNOWLEDGE_DEDUP", "true").lower() == "true"
        )

        compliance_config = ComplianceConfig(
            default_standard=ComplianceStandard(os.environ.get("HKCM_COMPLIANCE_STANDARD", "both")),
            strict_mode=os.environ.get("HKCM_STRICT_MODE", "false").lower() == "true",
            enable_cross_contamination_check=os.environ.get("HKCM_ENABLE_CONTAM_CHECK", "true").lower() == "true",
            enable_traceability_check=os.environ.get("HKCM_ENABLE_TRACE_CHECK", "true").lower() == "true"
        )

        features = FeatureFlags(
            enable_agent_router=os.environ.get("HKCM_ENABLE_ROUTER", "true").lower() == "true",
            enable_hooks=os.environ.get("HKCM_ENABLE_HOOKS", "true").lower() == "true",
            enable_caching=os.environ.get("HKCM_ENABLE_CACHING", "true").lower() == "true",
            enable_metrics=os.environ.get("HKCM_ENABLE_METRICS", "true").lower() == "true",
            enable_trace=os.environ.get("HKCM_ENABLE_TRACE", "false").lower() == "true",
            enable_auto_fix=os.environ.get("HKCM_ENABLE_AUTO_FIX", "true").lower() == "true",
            max_parallel_agents=int(os.environ.get("HKCM_MAX_PARALLEL_AGENTS", "5")),
            graceful_degradation=os.environ.get("HKCM_GRACEFUL_DEGRADATION", "true").lower() == "true"
        )

        logging_config = LoggingConfig(
            level=LogLevel(os.environ.get("HKCM_LOG_LEVEL", "INFO")),
            enable_console=os.environ.get("HKCM_LOG_CONSOLE", "true").lower() == "true",
            enable_structured=os.environ.get("HKCM_LOG_STRUCTURED", "true").lower() == "true"
        )

        return cls(
            llm=llm_config,
            knowledge=knowledge_config,
            compliance=compliance_config,
            features=features,
            logging=logging_config,
            environment=env
        )

    @classmethod
    def from_file(cls, path: Union[str, Path]) -> "SystemConfig":
        """Load configuration from JSON file."""
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return cls._from_dict(data)

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> "SystemConfig":
        """Create configuration from dictionary."""
        llm_data = data.get("llm", {})
        llm_config = LLMConfig(
            provider=LLMProvider(llm_data.get("provider", "anthropic")),
            model=llm_data.get("model", "claude-3-5-sonnet-20241022"),
            temperature=llm_data.get("temperature", 0.3),
            max_tokens=llm_data.get("max_tokens", 8192),
            timeout_ms=llm_data.get("timeout_ms", 120000),
            max_retries=llm_data.get("max_retries", 3),
            retry_delay_ms=llm_data.get("retry_delay_ms", 1000),
            enable_caching=llm_data.get("enable_caching", True),
            cache_ttl_seconds=llm_data.get("cache_ttl_seconds", 3600)
        )

        knowledge_data = data.get("knowledge", {})
        knowledge_config = KnowledgeConfig(
            update_interval_hours=knowledge_data.get("update_interval_hours", 168),
            max_entries=knowledge_data.get("max_entries", 10000),
            dedup_enabled=knowledge_data.get("dedup_enabled", True),
            scoring_weights=knowledge_data.get("scoring_weights", {
                "recency": 0.4,
                "relevance": 0.4,
                "citation_count": 0.2
            }),
            sources=knowledge_data.get("sources", [])
        )

        compliance_data = data.get("compliance", {})
        compliance_config = ComplianceConfig(
            default_standard=ComplianceStandard(compliance_data.get("default_standard", "both")),
            strict_mode=compliance_data.get("strict_mode", False),
            enable_cross_contamination_check=compliance_data.get("enable_cross_contamination_check", True),
            enable_traceability_check=compliance_data.get("enable_traceability_check", True),
            certification_authorities=compliance_data.get("certification_authorities", {
                "halal": ["JAKIM", "ESMA", "MUI", "HFA"],
                "kosher": ["OU", "CRC", "OK", "KOF-K"]
            })
        )

        features_data = data.get("features", {})
        features = FeatureFlags(
            enable_agent_router=features_data.get("enable_agent_router", True),
            enable_hooks=features_data.get("enable_hooks", True),
            enable_caching=features_data.get("enable_caching", True),
            enable_metrics=features_data.get("enable_metrics", True),
            enable_trace=features_data.get("enable_trace", False),
            enable_auto_fix=features_data.get("enable_auto_fix", True),
            max_parallel_agents=features_data.get("max_parallel_agents", 5),
            graceful_degradation=features_data.get("graceful_degradation", True)
        )

        logging_data = data.get("logging", {})
        logging_config = LoggingConfig(
            level=LogLevel(logging_data.get("level", "INFO")),
            format=logging_data.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            file=Path(logging_data["file"]) if logging_data.get("file") else None,
            max_size_mb=logging_data.get("max_size_mb", 100),
            backup_count=logging_data.get("backup_count", 5),
            enable_console=logging_data.get("enable_console", True),
            enable_structured=logging_data.get("enable_structured", True)
        )

        return cls(
            llm=llm_config,
            knowledge=knowledge_config,
            compliance=compliance_config,
            features=features,
            logging=logging_config,
            environment=data.get("environment", "production"),
            version=data.get("version", "2.0.0")
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize configuration to dictionary."""
        return {
            "llm": {
                "provider": self.llm.provider.value,
                "model": self.llm.model,
                "temperature": self.llm.temperature,
                "max_tokens": self.llm.max_tokens,
                "timeout_ms": self.llm.timeout_ms,
                "max_retries": self.llm.max_retries,
                "retry_delay_ms": self.llm.retry_delay_ms,
                "enable_caching": self.llm.enable_caching,
                "cache_ttl_seconds": self.llm.cache_ttl_seconds
            },
            "knowledge": {
                "update_interval_hours": self.knowledge.update_interval_hours,
                "max_entries": self.knowledge.max_entries,
                "dedup_enabled": self.knowledge.dedup_enabled,
                "scoring_weights": self.knowledge.scoring_weights,
                "sources": self.knowledge.sources
            },
            "compliance": {
                "default_standard": self.compliance.default_standard.value,
                "strict_mode": self.compliance.strict_mode,
                "enable_cross_contamination_check": self.compliance.enable_cross_contamination_check,
                "enable_traceability_check": self.compliance.enable_traceability_check,
                "certification_authorities": self.compliance.certification_authorities
            },
            "features": {
                "enable_agent_router": self.features.enable_agent_router,
                "enable_hooks": self.features.enable_hooks,
                "enable_caching": self.features.enable_caching,
                "enable_metrics": self.features.enable_metrics,
                "enable_trace": self.features.enable_trace,
                "enable_auto_fix": self.features.enable_auto_fix,
                "max_parallel_agents": self.features.max_parallel_agents,
                "graceful_degradation": self.features.graceful_degradation
            },
            "logging": {
                "level": self.logging.level.value,
                "format": self.logging.format,
                "file": str(self.logging.file) if self.logging.file else None,
                "max_size_mb": self.logging.max_size_mb,
                "backup_count": self.logging.backup_count,
                "enable_console": self.logging.enable_console,
                "enable_structured": self.logging.enable_structured
            },
            "environment": self.environment,
            "version": self.version
        }


class ConfigManager:
    """
    Configuration manager with validation, caching, and hot-reload support.

    This class provides singleton access to system configuration with automatic
    validation from environment variables or config files. It supports hot-reload
    for configuration changes during runtime.
    """

    _instance: Optional["ConfigManager"] = None
    _config: Optional[SystemConfig] = None

    def __new__(cls) -> "ConfigManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            self._load_config()

    def _load_config(self):
        """Load configuration from available sources with precedence."""
        config_path = os.environ.get("HKCM_CONFIG_PATH")

        if config_path and Path(config_path).exists():
            logger.info(f"Loading configuration from file: {config_path}")
            self._config = SystemConfig.from_file(config_path)
        else:
            logger.info("Loading configuration from environment variables")
            self._config = SystemConfig.from_env()

        self._validate_config()
        self._setup_logging()

    def _validate_config(self):
        """Validate configuration values."""
        if not self._config:
            raise RuntimeError("Configuration not loaded")

        # Validate LLM temperature range
        if not 0 <= self._config.llm.temperature <= 2:
            raise ValueError(f"LLM temperature must be between 0 and 2, got {self._config.llm.temperature}")

        # Validate max tokens
        if not 1 <= self._config.llm.max_tokens <= 200000:
            raise ValueError(f"LLM max_tokens must be between 1 and 200000, got {self._config.llm.max_tokens}")

        # Validate knowledge update interval
        if not 1 <= self._config.knowledge.update_interval_hours <= 720:
            raise ValueError(f"Knowledge update interval must be between 1 and 720 hours, got {self._config.knowledge.update_interval_hours}")

        # Validate parallel agents
        if not 1 <= self._config.features.max_parallel_agents <= 20:
            raise ValueError(f"Max parallel agents must be between 1 and 20, got {self._config.features.max_parallel_agents}")

        logger.info("Configuration validation passed")

    def _setup_logging(self):
        """Configure logging based on settings."""
        import logging.config

        log_config = self._config.logging

        handlers = {}

        if log_config.enable_console:
            handlers["console"] = {
                "class": "logging.StreamHandler",
                "level": log_config.level.value,
                "formatter": "default" if not log_config.enable_structured else "structured"
            }

        if log_config.file:
            handlers["file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "level": log_config.level.value,
                "formatter": "default" if not log_config.enable_structured else "structured",
                "filename": str(log_config.file),
                "maxBytes": log_config.max_size_mb * 1024 * 1024,
                "backupCount": log_config.backup_count
            }

        logging.config.dictConfig({
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": log_config.format
                },
                "structured": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s - %(extra)s"
                }
            },
            "handlers": handlers,
            "root": {
                "level": log_config.level.value,
                "handlers": list(handlers.keys())
            }
        })

    @property
    def config(self) -> SystemConfig:
        """Get current configuration."""
        if self._config is None:
            self._load_config()
        return self._config

    def reload(self):
        """Hot-reload configuration from source."""
        logger.info("Reloading configuration...")
        self._load_config()
        logger.info("Configuration reloaded successfully")

    def update(self, **kwargs):
        """Update configuration values dynamically."""
        current_dict = self.config.to_dict()

        for key, value in kwargs.items():
            if "." in key:
                parts = key.split(".")
                target = current_dict
                for part in parts[:-1]:
                    target = target.setdefault(part, {})
                target[parts[-1]] = value
            else:
                current_dict[key] = value

        self._config = SystemConfig._from_dict(current_dict)
        logger.info(f"Configuration updated: {list(kwargs.keys())}")


def get_config() -> SystemConfig:
    """Get current system configuration (convenience function)."""
    return ConfigManager().config


def reload_config():
    """Reload system configuration (convenience function)."""
    ConfigManager().reload()


# Default configuration file for production use
DEFAULT_CONFIG = {
    "llm": {
        "provider": "anthropic",
        "model": "claude-3-5-sonnet-20241022",
        "temperature": 0.3,
        "max_tokens": 8192,
        "timeout_ms": 120000,
        "max_retries": 3,
        "retry_delay_ms": 1000,
        "enable_caching": True,
        "cache_ttl_seconds": 3600
    },
    "knowledge": {
        "update_interval_hours": 168,
        "max_entries": 10000,
        "dedup_enabled": True,
        "scoring_weights": {
            "recency": 0.4,
            "relevance": 0.4,
            "citation_count": 0.2
        },
        "sources": [
            "https://arxiv.org/list/q-bio/recent",
            "https://www.sciencedirect.com/journal/food-control",
            "https://www.sciencedirect.com/journal/journal-of-ethnic-foods",
            "https://www.sciencedirect.com/journal/trends-in-food-science-and-technology",
            "https://www.sciencedirect.com/journal/meat-science"
        ]
    },
    "compliance": {
        "default_standard": "both",
        "strict_mode": False,
        "enable_cross_contamination_check": True,
        "enable_traceability_check": True,
        "certification_authorities": {
            "halal": ["JAKIM", "ESMA", "MUI", "HFA"],
            "kosher": ["OU", "CRC", "OK", "KOF-K"]
        }
    },
    "features": {
        "enable_agent_router": True,
        "enable_hooks": True,
        "enable_caching": True,
        "enable_metrics": True,
        "enable_trace": False,
        "enable_auto_fix": True,
        "max_parallel_agents": 5,
        "graceful_degradation": True
    },
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "file": null,
        "max_size_mb": 100,
        "backup_count": 5,
        "enable_console": True,
        "enable_structured": True
    },
    "environment": "production",
    "version": "2.0.0"
}
