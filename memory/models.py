from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import uuid4


class MemoryType(Enum):
    """Types of long-term memory."""
    SEMANTIC = "semantic"  # Facts, preferences, knowledge
    EPISODIC = "episodic"  # Events, experiences
    PROCEDURAL = "procedural"  # Workflows, procedures


class MemoryCategory(Enum):
    """Categories for semantic/episodic memories."""
    PREFERENCE = "preference"
    PERSONAL = "personal"
    PROJECT = "project"
    GOAL = "goal"
    FACT = "fact"
    DECISION = "decision"
    EVENT = "event"
    CONFIGURATION = "configuration"


@dataclass
class Memory:
    """
    A single long-term memory entry.
    """
    id: str = field(default_factory=lambda: str(uuid4()))
    content: str = ""
    memory_type: MemoryType = MemoryType.SEMANTIC
    category: MemoryCategory = MemoryCategory.FACT
    importance: int = 3  # 0-5 scale
    confidence: float = 1.0  # 0.0-1.0 scale
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_accessed_at: datetime = field(default_factory=datetime.utcnow)
    access_count: int = 0
    source: str = "user"  # user, tool, system
    embedding: Optional[List[float]] = None
    is_active: bool = True

    def to_dict(self) -> dict:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "category": self.category.value,
            "importance": self.importance,
            "confidence": self.confidence,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_accessed_at": self.last_accessed_at.isoformat(),
            "access_count": self.access_count,
            "source": self.source,
            "embedding": self.embedding,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Memory":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            content=data["content"],
            memory_type=MemoryType(data["memory_type"]),
            category=MemoryCategory(data["category"]),
            importance=data["importance"],
            confidence=data["confidence"],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            last_accessed_at=datetime.fromisoformat(data["last_accessed_at"]),
            access_count=data["access_count"],
            source=data["source"],
            embedding=data.get("embedding"),
            is_active=data["is_active"],
        )


@dataclass
class WorkflowStep:
    """A single step in a workflow."""
    tool_name: str
    arguments: dict
    description: str = ""


@dataclass
class Workflow:
    """
    A learned procedural memory (workflow).
    """
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    trigger: str = ""  # Description of when to apply
    steps: List[WorkflowStep] = field(default_factory=list)
    observations: int = 0  # How many times this pattern was seen
    confidence: float = 0.0  # 0.0-1.0 scale
    success_count: int = 0
    failure_count: int = 0
    last_used: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    is_active: bool = True

    def to_dict(self) -> dict:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "name": self.name,
            "trigger": self.trigger,
            "steps": [
                {
                    "tool_name": step.tool_name,
                    "arguments": step.arguments,
                    "description": step.description,
                }
                for step in self.steps
            ],
            "observations": self.observations,
            "confidence": self.confidence,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "last_used": self.last_used.isoformat() if self.last_used else None,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Workflow":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            trigger=data["trigger"],
            steps=[
                WorkflowStep(
                    tool_name=step["tool_name"],
                    arguments=step["arguments"],
                    description=step.get("description", ""),
                )
                for step in data["steps"]
            ],
            observations=data["observations"],
            confidence=data["confidence"],
            success_count=data["success_count"],
            failure_count=data["failure_count"],
            last_used=datetime.fromisoformat(data["last_used"]) if data.get("last_used") else None,
            created_at=datetime.fromisoformat(data["created_at"]),
            is_active=data["is_active"],
        )


@dataclass
class MemoryCandidate:
    """
    A candidate memory extracted from conversation, awaiting evaluation.
    """
    content: str
    memory_type: MemoryType
    category: MemoryCategory
    importance: int  # 0-5 score from model
    confidence: float  # 0.0-1.0 score from model
    reason: str  # Why this should be remembered
    source: str = "conversation"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "content": self.content,
            "memory_type": self.memory_type.value,
            "category": self.category.value,
            "importance": self.importance,
            "confidence": self.confidence,
            "reason": self.reason,
            "source": self.source,
        }
