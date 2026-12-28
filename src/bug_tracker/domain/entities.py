"""Domain entities for bug tracking."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import uuid4

from .enums import (
    Status, Severity, Priority, BugCategory, Component,
    Resolution, DataSource, RelationshipType, ChipFamily
)


def generate_id() -> str:
    """Generate a unique ID."""
    return str(uuid4())


def now() -> datetime:
    """Get current datetime."""
    return datetime.utcnow()


@dataclass
class Bug:
    """Core bug entity representing a defect or vulnerability."""

    title: str
    description: str = ""
    id: str = field(default_factory=generate_id)

    # Source tracking
    source: DataSource = DataSource.MANUAL
    external_id: Optional[str] = None

    # Semiconductor-specific fields
    chip_family: Optional[ChipFamily] = None
    chip_model: Optional[str] = None
    microarchitecture: Optional[str] = None
    component: Component = Component.OTHER
    affected_versions: list[str] = field(default_factory=list)

    # Classification
    severity: Severity = Severity.MEDIUM
    priority: Priority = Priority.P2
    category: BugCategory = BugCategory.OTHER
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None

    # Workflow
    status: Status = Status.NEW
    resolution: Optional[Resolution] = None
    assignee: Optional[str] = None
    team: Optional[str] = None

    # Relationships
    parent_bug_id: Optional[str] = None
    duplicate_of_id: Optional[str] = None

    # Timestamps
    created_at: datetime = field(default_factory=now)
    updated_at: datetime = field(default_factory=now)
    triaged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    # Metadata
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def is_security_bug(self) -> bool:
        """Check if this is a security-related bug."""
        return (
            self.category == BugCategory.SECURITY
            or self.cwe_id is not None
            or self.cvss_score is not None
        )

    def is_high_priority(self) -> bool:
        """Check if bug is high priority."""
        return (
            self.severity in (Severity.CRITICAL, Severity.HIGH)
            or self.priority in (Priority.P0, Priority.P1)
        )

    def can_transition_to(self, new_status: Status) -> bool:
        """Check if status transition is valid."""
        valid_transitions = {
            Status.NEW: [Status.TRIAGED, Status.IN_PROGRESS, Status.CLOSED],
            Status.TRIAGED: [Status.IN_PROGRESS, Status.CLOSED],
            Status.IN_PROGRESS: [Status.RESOLVED, Status.TRIAGED],
            Status.RESOLVED: [Status.CLOSED, Status.REOPENED],
            Status.CLOSED: [Status.REOPENED],
            Status.REOPENED: [Status.IN_PROGRESS, Status.CLOSED],
        }
        return new_status in valid_transitions.get(self.status, [])


@dataclass
class Comment:
    """Comment on a bug."""

    bug_id: str
    author: str
    content: str
    id: str = field(default_factory=generate_id)
    comment_type: str = "comment"
    created_at: datetime = field(default_factory=now)
    updated_at: datetime = field(default_factory=now)


@dataclass
class HistoryEntry:
    """Audit trail entry for bug changes."""

    bug_id: str
    field_name: str
    old_value: Optional[str]
    new_value: Optional[str]
    changed_by: str
    id: str = field(default_factory=generate_id)
    changed_at: datetime = field(default_factory=now)
    change_reason: Optional[str] = None


@dataclass
class BugRelationship:
    """Relationship between two bugs."""

    source_bug_id: str
    target_bug_id: str
    relationship_type: RelationshipType
    id: str = field(default_factory=generate_id)
    created_at: datetime = field(default_factory=now)


@dataclass
class TriageResult:
    """Result of bug triage analysis."""

    bug_id: str
    suggested_severity: Severity
    suggested_priority: Priority
    suggested_component: Component
    suggested_chip_family: Optional[ChipFamily]
    suggested_category: BugCategory
    suggested_team: Optional[str]
    confidence_score: float
    reasoning: str
    auto_applied: bool = False
    triaged_at: datetime = field(default_factory=now)
    # Per-field explanation, keyed by bugs-table column ("severity", "team", ...)
    field_reasons: dict[str, str] = field(default_factory=dict)


@dataclass
class BugStats:
    """Aggregated bug statistics."""

    total_bugs: int = 0
    open_bugs: int = 0
    closed_bugs: int = 0
    by_severity: dict[str, int] = field(default_factory=dict)
    by_status: dict[str, int] = field(default_factory=dict)
    by_component: dict[str, int] = field(default_factory=dict)
    by_chip_family: dict[str, int] = field(default_factory=dict)
    avg_resolution_time_hours: Optional[float] = None
    generated_at: datetime = field(default_factory=now)


@dataclass
class FieldExplanation:
    """Explanation for a single classification field."""

    field_name: str
    value: str
    confidence: float
    evidence: list[str] = field(default_factory=list)
    rule_applied: str = ""
    alternatives: list[str] = field(default_factory=list)
    reasoning: str = ""


@dataclass
class BugExplanation:
    """Complete explanation for a bug's classification."""

    bug_id: str
    bug_title: str
    source: str
    severity: FieldExplanation
    chip_family: FieldExplanation
    component: FieldExplanation
    category: FieldExplanation
    team_assignment: str
    overall_confidence: float
    summary: str
    explained_at: datetime = field(default_factory=now)
