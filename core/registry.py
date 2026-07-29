"""
Halal-Kosher Compliance Monitor — SKILL.md Registry System

This module provides a comprehensive registry system for managing skills,
including registration, resolution, execution, validation, and lifecycle management.
All skills are defined with JSON schemas for type safety and automatic validation.

Author: halal-kosher-compliance-monitor v2.0
License: MIT
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Union, Callable, TypeVar, Awaitable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from datetime import datetime
import hashlib

from hooks.system import HookRegistry, HookEvent, create_emitter
from config.settings import get_config

logger = logging.getLogger(__name__)

T = TypeVar('T')


class SkillType(str, Enum):
    """Types of skills in the registry."""
    MAIN = "main"
    SUB_SKILL = "sub_skill"
    AGENT = "agent"
    TOOL = "tool"
    VALIDATOR = "validator"
    MIDDLEWARE = "middleware"


class SkillStatus(str, Enum):
    """Lifecycle status of skills."""
    REGISTERED = "registered"
    LOADED = "loaded"
    ACTIVE = "active"
    DISABLED = "disabled"
    ERROR = "error"
    UNLOADED = "unloaded"


@dataclass
class SkillInputSchema:
    """JSON schema for skill input validation."""
    type: str = "object"
    properties: Dict[str, Any] = field(default_factory=dict)
    required: List[str] = field(default_factory=list)
    additional_properties: bool = False
    definitions: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize schema to dictionary."""
        return {
            "type": self.type,
            "properties": self.properties,
            "required": self.required,
            "additionalProperties": self.additional_properties,
            "definitions": self.definitions
        }


@dataclass
class SkillOutputSchema:
    """JSON schema for skill output validation."""
    type: str = "object"
    properties: Dict[str, Any] = field(default_factory=dict)
    required: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize schema to dictionary."""
        return {
            "type": self.type,
            "properties": self.properties,
            "required": self.required
        }


@dataclass
class SkillMetadata:
    """Metadata for a registered skill."""
    skill_id: str
    name: str
    version: str
    description: str
    skill_type: SkillType
    author: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    file_path: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize metadata to dictionary."""
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "skill_type": self.skill_type.value,
            "author": self.author,
            "tags": self.tags,
            "dependencies": self.dependencies,
            "file_path": self.file_path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


@dataclass
class SkillDefinition:
    """Complete definition of a skill."""
    metadata: SkillMetadata
    input_schema: SkillInputSchema
    output_schema: SkillOutputSchema
    execution_handler: Optional[Union[Callable, Awaitable]] = None
    validation_handler: Optional[Union[Callable, Awaitable]] = None
    status: SkillStatus = SkillStatus.REGISTERED
    config: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize definition to dictionary."""
        return {
            "metadata": self.metadata.to_dict(),
            "input_schema": self.input_schema.to_dict(),
            "output_schema": self.output_schema.to_dict(),
            "status": self.status.value,
            "config": self.config,
            "has_execution_handler": self.execution_handler is not None,
            "has_validation_handler": self.validation_handler is not None
        }


class SkillValidationError(Exception):
    """Raised when skill input/output validation fails."""
    def __init__(self, message: str, skill_id: str, errors: Optional[List[str]] = None):
        self.skill_id = skill_id
        self.errors = errors or []
        super().__init__(f"[{skill_id}] {message}")


class SkillResolutionError(Exception):
    """Raised when skill resolution fails."""
    def __init__(self, message: str, skill_id: Optional[str] = None):
        self.skill_id = skill_id
        super().__init__(f"[{skill_id or 'unknown'}] {message}")


class SkillRegistry:
    """
    Central registry for all skills with lifecycle management.

    Provides registration, resolution, validation, execution, and lifecycle
    management for all skills in the system.
    """

    def __init__(self, hook_registry: Optional[HookRegistry] = None):
        self._skills: Dict[str, SkillDefinition] = {}
        self._skill_index: Dict[str, str] = {}  # name → skill_id mapping
        self._tag_index: Dict[str, List[str]] = {}  # tag → [skill_ids] mapping
        self._type_index: Dict[SkillType, List[str]] = {  # type → [skill_ids] mapping
            skill_type: [] for skill_type in SkillType
        }

        self.hook_registry = hook_registry
        self._resolution_cache: Dict[str, Optional[SkillDefinition]] = {}
        self._execution_count: Dict[str, int] = {}

    def generate_skill_id(self, name: str, version: str) -> str:
        """Generate unique skill ID from name and version."""
        key = f"{name}:{version}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    def register(
        self,
        name: str,
        version: str,
        description: str,
        skill_type: SkillType,
        input_schema: Optional[SkillInputSchema] = None,
        output_schema: Optional[SkillOutputSchema] = None,
        execution_handler: Optional[Union[Callable, Awaitable]] = None,
        validation_handler: Optional[Union[Callable, Awaitable]] = None,
        author: Optional[str] = None,
        tags: Optional[List[str]] = None,
        dependencies: Optional[List[str]] = None,
        file_path: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Register a new skill in the registry.

        Args:
            name: Skill name
            version: Skill version
            description: Skill description
            skill_type: Type of skill
            input_schema: Input validation schema
            output_schema: Output validation schema
            execution_handler: Function to execute the skill
            validation_handler: Function to validate skill execution
            author: Skill author
            tags: Skill tags for discovery
            dependencies: List of skill IDs this skill depends on
            file_path: Path to skill file (if loading from file)
            config: Additional configuration

        Returns:
            The generated skill ID
        """
        skill_id = self.generate_skill_id(name, version)

        metadata = SkillMetadata(
            skill_id=skill_id,
            name=name,
            version=version,
            description=description,
            skill_type=skill_type,
            author=author,
            tags=tags or [],
            dependencies=dependencies or [],
            file_path=file_path,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        definition = SkillDefinition(
            metadata=metadata,
            input_schema=input_schema or SkillInputSchema(),
            output_schema=output_schema or SkillOutputSchema(),
            execution_handler=execution_handler,
            validation_handler=validation_handler,
            status=SkillStatus.REGISTERED,
            config=config or {}
        )

        # Check for duplicate
        if skill_id in self._skills:
            logger.warning(f"Skill '{name}:{version}' already registered, updating")

        # Store skill
        self._skills[skill_id] = definition
        self._skill_index[name] = skill_id

        # Update indexes
        for tag in metadata.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = []
            self._tag_index[tag].append(skill_id)

        self._type_index[skill_type].append(skill_id)

        # Initialize stats
        self._execution_count[skill_id] = 0

        logger.info(f"Registered skill '{name}:{version}' (ID: {skill_id})")

        # Emit hook
        if self.hook_registry:
            asyncio.create_task(
                self.hook_registry.emit_with_interceptors(
                    HookEvent.ON_AGENT_START,
                    hook_context := HookContext(
                        event=HookEvent.ON_AGENT_START,
                        data={"skill_id": skill_id, "name": name}
                    )
                )
            )

        return skill_id

    def unregister(self, skill_id: str) -> bool:
        """
        Unregister a skill from the registry.

        Args:
            skill_id: The skill ID to unregister

        Returns:
            True if skill was found and removed, False otherwise
        """
        if skill_id not in self._skills:
            return False

        skill = self._skills[skill_id]

        # Remove from indexes
        if skill.metadata.name in self._skill_index:
            del self._skill_index[skill.metadata.name]

        for tag in skill.metadata.tags:
            if tag in self._tag_index and skill_id in self._tag_index[tag]:
                self._tag_index[tag].remove(skill_id)

        self._type_index[skill.metadata.skill_type].remove(skill_id)

        # Remove skill
        del self._skills[skill_id]
        del self._execution_count[skill_id]

        # Clear cache
        self._resolution_cache.clear()

        logger.info(f"Unregistered skill '{skill.metadata.name}' (ID: {skill_id})")

        return True

    def resolve(self, identifier: str, version: Optional[str] = None) -> Optional[SkillDefinition]:
        """
        Resolve a skill by name or ID.

        Args:
            identifier: Skill name or ID
            version: Optional version to require

        Returns:
            SkillDefinition if found, None otherwise
        """
        # Check cache
        cache_key = f"{identifier}:{version or 'latest'}"
        if cache_key in self._resolution_cache:
            return self._resolution_cache[cache_key]

        # Try as skill ID first
        if identifier in self._skills:
            skill = self._skills[identifier]
            if version is None or skill.metadata.version == version:
                self._resolution_cache[cache_key] = skill
                return skill

        # Try as skill name
        if identifier in self._skill_index:
            skill_id = self._skill_index[identifier]
            skill = self._skills[skill_id]
            if version is None or skill.metadata.version == version:
                self._resolution_cache[cache_key] = skill
                return skill

        # Not found
        self._resolution_cache[cache_key] = None
        return None

    def resolve_by_tag(self, tag: str) -> List[SkillDefinition]:
        """Resolve all skills with a given tag."""
        skill_ids = self._tag_index.get(tag, [])
        return [self._skills[sid] for sid in skill_ids if sid in self._skills]

    def resolve_by_type(self, skill_type: SkillType) -> List[SkillDefinition]:
        """Resolve all skills of a given type."""
        skill_ids = self._type_index.get(skill_type, [])
        return [self._skills[sid] for sid in skill_ids if sid in self._skills]

    def validate_input(self, skill_id: str, input_data: Dict[str, Any]) -> bool:
        """
        Validate input data against skill's input schema.

        Args:
            skill_id: The skill ID
            input_data: Input data to validate

        Returns:
            True if validation passes

        Raises:
            SkillValidationError: If validation fails
        """
        skill = self.resolve(skill_id)
        if skill is None:
            raise SkillResolutionError(f"Skill not found: {skill_id}")

        schema = skill.input_schema
        errors = []

        # Check required fields
        for required_field in schema.required:
            if required_field not in input_data:
                errors.append(f"Missing required field: {required_field}")

        # Type validation
        for field_name, field_value in input_data.items():
            if field_name in schema.properties:
                field_schema = schema.properties[field_name]
                expected_type = field_schema.get("type")

                if expected_type and not self._check_type(field_value, expected_type):
                    errors.append(f"Field '{field_name}' has wrong type. Expected {expected_type}")

        if errors:
            raise SkillValidationError(
                f"Input validation failed with {len(errors)} error(s)",
                skill_id,
                errors
            )

        return True

    def validate_output(self, skill_id: str, output_data: Dict[str, Any]) -> bool:
        """
        Validate output data against skill's output schema.

        Args:
            skill_id: The skill ID
            output_data: Output data to validate

        Returns:
            True if validation passes

        Raises:
            SkillValidationError: If validation fails
        """
        skill = self.resolve(skill_id)
        if skill is None:
            raise SkillResolutionError(f"Skill not found: {skill_id}")

        schema = skill.output_schema
        errors = []

        # Check required fields
        for required_field in schema.required:
            if required_field not in output_data:
                errors.append(f"Missing required output field: {required_field}")

        if errors:
            raise SkillValidationError(
                f"Output validation failed with {len(errors)} error(s)",
                skill_id,
                errors
            )

        return True

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected type."""
        type_map = {
            "string": str,
            "integer": int,
            "number": (int, float),
            "boolean": bool,
            "array": list,
            "object": dict
        }

        python_type = type_map.get(expected_type)
        if python_type is None:
            return True  # Unknown type, assume valid

        return isinstance(value, python_type)

    async def execute(
        self,
        skill_id: str,
        input_data: Dict[str, Any],
        skip_validation: bool = False,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a skill with input data.

        Args:
            skill_id: The skill ID to execute
            input_data: Input data for the skill
            skip_validation: If True, skip input/output validation
            correlation_id: Optional correlation ID for tracking

        Returns:
            Dict containing execution results

        Raises:
            SkillResolutionError: If skill not found
            SkillValidationError: If validation fails
        """
        skill = self.resolve(skill_id)
        if skill is None:
            raise SkillResolutionError(f"Skill not found: {skill_id}")

        if skill.execution_handler is None:
            raise SkillResolutionError(f"Skill '{skill_id}' has no execution handler")

        emitter = create_emitter(correlation_id).with_agent(skill.metadata.name)

        try:
            await emitter.init(skill_id=skill_id, input=input_data)

            # Validate input
            if not skip_validation and skill.validation_handler is None:
                self.validate_input(skill_id, input_data)

            # Execute skill
            if asyncio.iscoroutinefunction(skill.execution_handler):
                result = await skill.execution_handler(**input_data)
            else:
                result = skill.execution_handler(**input_data)

            # Validate output
            if not skip_validation and skill.validation_handler is None:
                self.validate_output(skill_id, result)

            # Update stats
            self._execution_count[skill_id] += 1

            await emitter.complete(result=result)

            return {
                "success": True,
                "result": result,
                "skill_id": skill_id,
                "execution_count": self._execution_count[skill_id]
            }

        except Exception as e:
            await emitter.error(e)
            return {
                "success": False,
                "error": str(e),
                "skill_id": skill_id
            }

    def load_from_skill_file(self, file_path: str) -> str:
        """
        Load and register a skill from a SKILL.md file.

        Args:
            file_path: Path to the SKILL.md file

        Returns:
            The registered skill ID
        """
        skill_file = Path(file_path)
        if not skill_file.exists():
            raise SkillResolutionError(f"Skill file not found: {file_path}")

        content = skill_file.read_text(encoding='utf-8')

        # Parse frontmatter
        frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not frontmatter_match:
            raise SkillResolutionError(f"Invalid skill file format (missing frontmatter): {file_path}")

        frontmatter_text = frontmatter_match.group(1)
        frontmatter = {}

        for line in frontmatter_text.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                frontmatter[key.strip()] = value.strip()

        # Extract skill information
        name = frontmatter.get('name', skill_file.stem)
        version = frontmatter.get('version', '1.0.0')
        description = frontmatter.get('description', '')
        skill_type_str = frontmatter.get('type', 'sub_skill')
        skill_type = SkillType(skill_type_str) if skill_type_str in [st.value for st in SkillType] else SkillType.SUB_SKILL

        # Parse tags from frontmatter or content
        tags = []
        if 'tags' in frontmatter:
            tags = [t.strip() for t in frontmatter['tags'].split(',')]

        # Create schemas (basic implementation)
        input_schema = SkillInputSchema()
        output_schema = SkillOutputSchema()

        # Register the skill
        skill_id = self.register(
            name=name,
            version=version,
            description=description,
            skill_type=skill_type,
            input_schema=input_schema,
            output_schema=output_schema,
            tags=tags,
            file_path=file_path
        )

        logger.info(f"Loaded skill from file: {file_path} → {skill_id}")

        return skill_id

    def load_skills_from_directory(self, directory: str, pattern: str = "*.md") -> List[str]:
        """
        Load and register all skill files from a directory.

        Args:
            directory: Directory containing skill files
            pattern: File pattern to match (default: *.md)

        Returns:
            List of registered skill IDs
        """
        skill_dir = Path(directory)
        if not skill_dir.exists() or not skill_dir.is_dir():
            raise SkillResolutionError(f"Directory not found: {directory}")

        skill_ids = []

        for skill_file in skill_dir.glob(pattern):
            try:
                skill_id = self.load_from_skill_file(str(skill_file))
                skill_ids.append(skill_id)
            except Exception as e:
                logger.error(f"Failed to load skill from {skill_file}: {e}")

        logger.info(f"Loaded {len(skill_ids)} skills from {directory}")

        return skill_ids

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics."""
        return {
            "total_skills": len(self._skills),
            "by_type": {
                skill_type.value: len(skill_ids)
                for skill_type, skill_ids in self._type_index.items()
            },
            "by_tag": {
                tag: len(skill_ids)
                for tag, skill_ids in self._tag_index.items()
            },
            "execution_counts": self._execution_count.copy(),
            "cache_size": len(self._resolution_cache)
        }

    def clear_cache(self):
        """Clear the resolution cache."""
        self._resolution_cache.clear()
        logger.debug("Cleared skill resolution cache")


# Global skill registry
_global_skill_registry: Optional[SkillRegistry] = None


def get_skill_registry() -> SkillRegistry:
    """Get the global skill registry (singleton pattern)."""
    global _global_skill_registry
    if _global_skill_registry is None:
        from hooks.system import get_hook_registry
        _global_skill_registry = SkillRegistry(hook_registry=get_hook_registry())
        _register_default_skills(_global_skill_registry)
    return _global_skill_registry


def _register_default_skills(registry: SkillRegistry):
    """Register default skills from the skills directory."""
    # This would load skills from the skills/ directory
    skills_dir = Path(__file__).parent.parent / "skills"

    if skills_dir.exists():
        try:
            registry.load_skills_from_directory(str(skills_dir))
        except Exception as e:
            logger.warning(f"Failed to load default skills: {e}")


# Import for async support
import asyncio
