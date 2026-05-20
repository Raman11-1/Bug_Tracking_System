"""Enumerations for bug tracking domain."""

from enum import Enum


class Status(str, Enum):
    """Bug lifecycle status."""
    NEW = "new"
    TRIAGED = "triaged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class Severity(str, Enum):
    """Bug severity levels based on impact."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Priority(str, Enum):
    """Bug priority for scheduling."""
    P0 = "p0"
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"
    P4 = "p4"


class BugCategory(str, Enum):
    """Bug category/type."""
    SECURITY = "security"
    PERFORMANCE = "performance"
    STABILITY = "stability"
    COMPATIBILITY = "compatibility"
    POWER = "power"
    FUNCTIONALITY = "functionality"
    OTHER = "other"


class Component(str, Enum):
    """Hardware/software component affected."""
    CPU = "cpu"
    GPU = "gpu"
    FIRMWARE = "firmware"
    DRIVER = "driver"
    BIOS = "bios"
    MICROCODE = "microcode"
    KERNEL = "kernel"
    MEMORY = "memory"
    IO = "io"
    OTHER = "other"


class Resolution(str, Enum):
    """Bug resolution type."""
    FIXED = "fixed"
    WONTFIX = "wontfix"
    DUPLICATE = "duplicate"
    INVALID = "invalid"
    WORKS_AS_DESIGNED = "works_as_designed"
    CANNOT_REPRODUCE = "cannot_reproduce"


class DataSource(str, Enum):
    """Source of bug data."""
    MANUAL = "manual"
    GITHUB = "github"
    NVD = "nvd"
    OSV = "osv"
    INTEL_SECURITY = "intel_security"


class RelationshipType(str, Enum):
    """Bug relationship types."""
    BLOCKS = "blocks"
    BLOCKED_BY = "blocked_by"
    RELATES_TO = "relates_to"
    DUPLICATES = "duplicates"
    DUPLICATED_BY = "duplicated_by"


class ChipFamily(str, Enum):
    """Chip manufacturer families."""
    INTEL = "Intel"
    AMD = "AMD"
    ARM = "ARM"
    QUALCOMM = "Qualcomm"
    NVIDIA = "NVIDIA"
    APPLE = "Apple"
    OTHER = "Other"
