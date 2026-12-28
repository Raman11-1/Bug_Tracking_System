"""Repository classes for data access."""

import json
from datetime import datetime
from typing import Optional

from .connection import Database
from ..domain.entities import Bug, Comment, HistoryEntry, BugRelationship, TriageResult
from ..domain.enums import (
    Status, Severity, Priority, BugCategory, Component,
    Resolution, DataSource, RelationshipType, ChipFamily
)


class BugRepository:
    """Repository for Bug entity operations."""

    def __init__(self, db: Database):
        self.db = db

    async def create(self, bug: Bug) -> str:
        """Create a new bug."""
        data = self._bug_to_dict(bug)
        return await self.db.insert("bugs", data)

    async def get_by_id(self, bug_id: str) -> Optional[Bug]:
        """Get bug by ID."""
        row = await self.db.fetchone("SELECT * FROM bugs WHERE id = ?", (bug_id,))
        return self._row_to_bug(row) if row else None

    async def get_by_external_id(self, external_id: str, source: str) -> Optional[Bug]:
        """Get bug by external ID and source."""
        row = await self.db.fetchone(
            "SELECT * FROM bugs WHERE external_id = ? AND source = ?",
            (external_id, source)
        )
        return self._row_to_bug(row) if row else None

    async def update(
        self,
        bug_id: str,
        updates: dict,
        changed_by: str = "system",
        reasons: Optional[dict[str, str]] = None,
    ) -> bool:
        """Update bug fields and record history.

        Args:
            reasons: Optional per-field explanation, e.g. {"team": "security bug with high severity"}.
                     Stored in history.change_reason for the matching field.
        """
        current = await self.get_by_id(bug_id)
        if not current:
            return False

        reasons = reasons or {}
        updates["updated_at"] = datetime.utcnow().isoformat()

        for field, new_value in updates.items():
            if field == "updated_at":
                continue  # bookkeeping timestamp, not a meaningful change
            old_value = getattr(current, field, None)
            if hasattr(old_value, "value"):  # Enum -> plain value ("driver", not "Component.DRIVER")
                old_value = old_value.value
            if hasattr(new_value, "value"):
                new_value = new_value.value
            if old_value != new_value:
                await self._record_history(
                    bug_id, field, old_value, new_value, changed_by, reasons.get(field)
                )

        return await self.db.update("bugs", bug_id, updates)

    async def delete(self, bug_id: str) -> bool:
        """Delete a bug."""
        return await self.db.delete("bugs", bug_id)

    async def list_bugs(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        component: Optional[str] = None,
        chip_family: Optional[str] = None,
        assignee: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[Bug]:
        """List bugs with optional filters."""
        query = "SELECT * FROM bugs WHERE 1=1"
        params = []

        if status:
            query += " AND status = ?"
            params.append(status)
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        if component:
            query += " AND component = ?"
            params.append(component)
        if chip_family:
            query += " AND chip_family = ?"
            params.append(chip_family)
        if assignee:
            query += " AND assignee = ?"
            params.append(assignee)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = await self.db.fetchall(query, tuple(params))
        return [self._row_to_bug(row) for row in rows]

    async def search(self, query_text: str, limit: int = 50) -> list[Bug]:
        """Full-text search across bugs."""
        query = """
            SELECT * FROM bugs
            WHERE title LIKE ? OR description LIKE ? OR external_id LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        """
        pattern = f"%{query_text}%"
        rows = await self.db.fetchall(query, (pattern, pattern, pattern, limit))
        return [self._row_to_bug(row) for row in rows]

    async def get_untriaged(self, limit: int = 50) -> list[Bug]:
        """Get bugs that haven't been triaged."""
        rows = await self.db.fetchall(
            "SELECT * FROM bugs WHERE status = 'new' AND triaged_at IS NULL ORDER BY created_at LIMIT ?",
            (limit,)
        )
        return [self._row_to_bug(row) for row in rows]

    async def get_security_bugs(self, min_cvss: float = 0.0) -> list[Bug]:
        """Get security-related bugs."""
        rows = await self.db.fetchall(
            """SELECT * FROM bugs
               WHERE category = 'security' OR cwe_id IS NOT NULL OR cvss_score >= ?
               ORDER BY cvss_score DESC NULLS LAST, severity DESC""",
            (min_cvss,)
        )
        return [self._row_to_bug(row) for row in rows]

    async def count_by_status(self) -> dict[str, int]:
        """Count bugs grouped by status."""
        rows = await self.db.fetchall(
            "SELECT status, COUNT(*) as count FROM bugs GROUP BY status"
        )
        return {row["status"]: row["count"] for row in rows}

    async def count_by_severity(self) -> dict[str, int]:
        """Count bugs grouped by severity."""
        rows = await self.db.fetchall(
            "SELECT severity, COUNT(*) as count FROM bugs GROUP BY severity"
        )
        return {row["severity"]: row["count"] for row in rows}

    async def _record_history(
        self, bug_id: str, field: str, old_value, new_value, changed_by: str,
        change_reason: Optional[str] = None
    ) -> None:
        """Record a change in bug history."""
        entry = HistoryEntry(
            bug_id=bug_id,
            field_name=field,
            old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
            changed_by=changed_by,
            change_reason=change_reason
        )
        await self.db.insert("history", {
            "id": entry.id,
            "bug_id": entry.bug_id,
            "field_name": entry.field_name,
            "old_value": entry.old_value,
            "new_value": entry.new_value,
            "changed_by": entry.changed_by,
            "changed_at": entry.changed_at.isoformat(),
            "change_reason": entry.change_reason
        })

    def _bug_to_dict(self, bug: Bug) -> dict:
        """Convert Bug entity to database dict."""
        return {
            "id": bug.id,
            "external_id": bug.external_id,
            "source": bug.source.value if isinstance(bug.source, DataSource) else bug.source,
            "title": bug.title,
            "description": bug.description,
            "chip_family": bug.chip_family.value if isinstance(bug.chip_family, ChipFamily) else bug.chip_family,
            "chip_model": bug.chip_model,
            "microarchitecture": bug.microarchitecture,
            "component": bug.component.value if isinstance(bug.component, Component) else bug.component,
            "affected_versions": json.dumps(bug.affected_versions),
            "severity": bug.severity.value if isinstance(bug.severity, Severity) else bug.severity,
            "priority": bug.priority.value if isinstance(bug.priority, Priority) else bug.priority,
            "category": bug.category.value if isinstance(bug.category, BugCategory) else bug.category,
            "cwe_id": bug.cwe_id,
            "cvss_score": bug.cvss_score,
            "status": bug.status.value if isinstance(bug.status, Status) else bug.status,
            "resolution": bug.resolution.value if isinstance(bug.resolution, Resolution) else bug.resolution,
            "assignee": bug.assignee,
            "team": bug.team,
            "parent_bug_id": bug.parent_bug_id,
            "duplicate_of_id": bug.duplicate_of_id,
            "created_at": bug.created_at.isoformat() if bug.created_at else None,
            "updated_at": bug.updated_at.isoformat() if bug.updated_at else None,
            "triaged_at": bug.triaged_at.isoformat() if bug.triaged_at else None,
            "resolved_at": bug.resolved_at.isoformat() if bug.resolved_at else None,
            "closed_at": bug.closed_at.isoformat() if bug.closed_at else None,
            "tags": json.dumps(bug.tags),
            "metadata": json.dumps(bug.metadata)
        }

    def _row_to_bug(self, row: dict) -> Bug:
        """Convert database row to Bug entity."""
        return Bug(
            id=row["id"],
            external_id=row.get("external_id"),
            source=DataSource(row["source"]) if row.get("source") else DataSource.MANUAL,
            title=row["title"],
            description=row.get("description", ""),
            chip_family=ChipFamily(row["chip_family"]) if row.get("chip_family") else None,
            chip_model=row.get("chip_model"),
            microarchitecture=row.get("microarchitecture"),
            component=Component(row["component"]) if row.get("component") else Component.OTHER,
            affected_versions=json.loads(row["affected_versions"]) if row.get("affected_versions") else [],
            severity=Severity(row["severity"]) if row.get("severity") else Severity.MEDIUM,
            priority=Priority(row["priority"]) if row.get("priority") else Priority.P2,
            category=BugCategory(row["category"]) if row.get("category") else BugCategory.OTHER,
            cwe_id=row.get("cwe_id"),
            cvss_score=row.get("cvss_score"),
            status=Status(row["status"]) if row.get("status") else Status.NEW,
            resolution=Resolution(row["resolution"]) if row.get("resolution") else None,
            assignee=row.get("assignee"),
            team=row.get("team"),
            parent_bug_id=row.get("parent_bug_id"),
            duplicate_of_id=row.get("duplicate_of_id"),
            created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.utcnow(),
            updated_at=datetime.fromisoformat(row["updated_at"]) if row.get("updated_at") else datetime.utcnow(),
            triaged_at=datetime.fromisoformat(row["triaged_at"]) if row.get("triaged_at") else None,
            resolved_at=datetime.fromisoformat(row["resolved_at"]) if row.get("resolved_at") else None,
            closed_at=datetime.fromisoformat(row["closed_at"]) if row.get("closed_at") else None,
            tags=json.loads(row["tags"]) if row.get("tags") else [],
            metadata=json.loads(row["metadata"]) if row.get("metadata") else {}
        )


class CommentRepository:
    """Repository for Comment entity operations."""

    def __init__(self, db: Database):
        self.db = db

    async def create(self, comment: Comment) -> str:
        """Create a new comment."""
        return await self.db.insert("comments", {
            "id": comment.id,
            "bug_id": comment.bug_id,
            "author": comment.author,
            "content": comment.content,
            "comment_type": comment.comment_type,
            "created_at": comment.created_at.isoformat(),
            "updated_at": comment.updated_at.isoformat()
        })

    async def get_by_bug_id(self, bug_id: str) -> list[Comment]:
        """Get all comments for a bug."""
        rows = await self.db.fetchall(
            "SELECT * FROM comments WHERE bug_id = ? ORDER BY created_at",
            (bug_id,)
        )
        return [self._row_to_comment(row) for row in rows]

    def _row_to_comment(self, row: dict) -> Comment:
        """Convert database row to Comment entity."""
        return Comment(
            id=row["id"],
            bug_id=row["bug_id"],
            author=row["author"],
            content=row["content"],
            comment_type=row.get("comment_type", "comment"),
            created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.utcnow(),
            updated_at=datetime.fromisoformat(row["updated_at"]) if row.get("updated_at") else datetime.utcnow()
        )


class HistoryRepository:
    """Repository for HistoryEntry operations."""

    def __init__(self, db: Database):
        self.db = db

    async def get_by_bug_id(self, bug_id: str) -> list[HistoryEntry]:
        """Get history for a bug."""
        rows = await self.db.fetchall(
            "SELECT * FROM history WHERE bug_id = ? ORDER BY changed_at",
            (bug_id,)
        )
        return [self._row_to_history(row) for row in rows]

    def _row_to_history(self, row: dict) -> HistoryEntry:
        """Convert database row to HistoryEntry."""
        return HistoryEntry(
            id=row["id"],
            bug_id=row["bug_id"],
            field_name=row["field_name"],
            old_value=row.get("old_value"),
            new_value=row.get("new_value"),
            changed_by=row["changed_by"],
            changed_at=datetime.fromisoformat(row["changed_at"]) if row.get("changed_at") else datetime.utcnow(),
            change_reason=row.get("change_reason")
        )


class TriageResultRepository:
    """Repository for TriageResult operations."""

    def __init__(self, db: Database):
        self.db = db

    async def create(self, result: TriageResult) -> str:
        """Save a triage result, replacing any earlier one for the same bug."""
        await self.db.execute("DELETE FROM triage_results WHERE bug_id = ?", (result.bug_id,))
        return await self.db.insert("triage_results", {
            "id": result.bug_id + "_triage",
            "bug_id": result.bug_id,
            "suggested_severity": result.suggested_severity.value,
            "suggested_priority": result.suggested_priority.value,
            "suggested_component": result.suggested_component.value,
            "suggested_chip_family": result.suggested_chip_family.value if result.suggested_chip_family else None,
            "suggested_category": result.suggested_category.value,
            "suggested_team": result.suggested_team,
            "confidence_score": result.confidence_score,
            "reasoning": result.reasoning,
            "auto_applied": 1 if result.auto_applied else 0,
            "triaged_at": result.triaged_at.isoformat()
        })

    async def get_by_bug_id(self, bug_id: str) -> Optional[TriageResult]:
        """Get triage result for a bug."""
        row = await self.db.fetchone(
            "SELECT * FROM triage_results WHERE bug_id = ? ORDER BY triaged_at DESC LIMIT 1",
            (bug_id,)
        )
        return self._row_to_triage_result(row) if row else None

    def _row_to_triage_result(self, row: dict) -> TriageResult:
        """Convert database row to TriageResult."""
        return TriageResult(
            bug_id=row["bug_id"],
            suggested_severity=Severity(row["suggested_severity"]),
            suggested_priority=Priority(row["suggested_priority"]),
            suggested_component=Component(row["suggested_component"]),
            suggested_chip_family=ChipFamily(row["suggested_chip_family"]) if row.get("suggested_chip_family") else None,
            suggested_category=BugCategory(row["suggested_category"]),
            suggested_team=row.get("suggested_team"),
            confidence_score=row["confidence_score"],
            reasoning=row["reasoning"],
            auto_applied=bool(row.get("auto_applied")),
            triaged_at=datetime.fromisoformat(row["triaged_at"]) if row.get("triaged_at") else datetime.utcnow()
        )
