"""Triage agent for automated bug classification."""

from datetime import datetime
from typing import Optional

from src.bug_tracker.domain.entities import Bug, TriageResult
from src.bug_tracker.domain.enums import Status
from src.bug_tracker.database.connection import get_database
from src.bug_tracker.database.repositories import BugRepository, TriageResultRepository, CommentRepository
from .classification import ClassificationEngine, ClassificationResult


class TriageAgent:
    """Agent for automated bug triage."""

    def __init__(self):
        self.classifier = ClassificationEngine()

    async def triage_bug(self, bug: Bug, auto_apply: bool = False) -> TriageResult:
        """Triage a single bug."""
        classification = self.classifier.classify(bug)

        reasoning = self._generate_reasoning(classification)

        suggested_team = self._suggest_team(classification)

        confidence = self._calculate_overall_confidence(classification)

        result = TriageResult(
            bug_id=bug.id,
            suggested_severity=classification.severity,
            suggested_priority=self._severity_to_priority(classification.severity),
            suggested_component=classification.component,
            suggested_chip_family=classification.chip_family,
            suggested_category=classification.category,
            suggested_team=suggested_team,
            confidence_score=confidence,
            reasoning=reasoning,
            auto_applied=auto_apply,
            field_reasons=self._field_reasons(bug, classification, suggested_team, confidence)
        )

        if auto_apply and confidence >= 0.7:
            await self._apply_triage(bug.id, result)

        return result

    async def triage_batch(
        self,
        bugs: list[Bug],
        auto_apply: bool = False,
        min_confidence: float = 0.7
    ) -> list[TriageResult]:
        """Triage multiple bugs."""
        results = []
        for bug in bugs:
            result = await self.triage_bug(bug, auto_apply=auto_apply and result.confidence_score >= min_confidence)
            results.append(result)
        return results

    async def get_untriaged_and_triage(
        self,
        limit: int = 50,
        auto_apply: bool = False
    ) -> list[TriageResult]:
        """Get untriaged bugs and triage them."""
        db = await get_database()
        bug_repo = BugRepository(db)

        untriaged = await bug_repo.get_untriaged(limit=limit)
        return await self.triage_batch(untriaged, auto_apply=auto_apply)

    def _generate_reasoning(self, classification: ClassificationResult) -> str:
        """Generate human-readable reasoning for triage decision."""
        parts = []

        parts.append(f"Severity: {classification.severity.value} (confidence: {classification.severity_confidence:.0%})")
        if classification.severity_indicators:
            parts.append(f"  - Indicators: {', '.join(classification.severity_indicators[:3])}")

        parts.append(f"Component: {classification.component.value} (confidence: {classification.component_confidence:.0%})")
        if classification.component_indicators:
            parts.append(f"  - Indicators: {', '.join(classification.component_indicators[:3])}")

        if classification.chip_family:
            parts.append(f"Chip Family: {classification.chip_family.value} (confidence: {classification.chip_family_confidence:.0%})")
            if classification.microarchitecture:
                parts.append(f"  - Microarchitecture: {classification.microarchitecture}")

        parts.append(f"Category: {classification.category.value} (confidence: {classification.category_confidence:.0%})")

        if classification.is_security:
            parts.append("** SECURITY BUG - Requires security team review **")

        if classification.needs_review:
            parts.append("** LOW CONFIDENCE - Manual review recommended **")

        return "\n".join(parts)

    def _field_reasons(
        self,
        bug: Bug,
        c: ClassificationResult,
        team: Optional[str],
        confidence: float,
    ) -> dict[str, str]:
        """One-line reason per bugs-table field, stored in history.change_reason."""
        def evidence(indicators: list[str]) -> str:
            return ", ".join(indicators[:3]) if indicators else "no keywords matched"

        if bug.cvss_score is not None:
            severity_reason = f"CVSS {bug.cvss_score} -> {c.severity.value} (CVSS rule)"
        else:
            severity_reason = f"keywords: {evidence(c.severity_indicators)}"

        if c.is_security and c.severity.value in ("critical", "high"):
            team_reason = f"security bug with {c.severity.value} severity -> security-team"
        else:
            team_reason = f"component '{c.component.value}' maps to {team}"

        reasons = {
            "severity": f"{severity_reason} [{c.severity_confidence:.0%}]",
            "priority": f"derived from severity {c.severity.value}",
            "component": f"keywords: {evidence(c.component_indicators)} [{c.component_confidence:.0%}]",
            "category": f"{evidence(c.category_indicators)} [{c.category_confidence:.0%}]",
            "team": team_reason,
            "status": f"auto-triage applied, overall confidence {confidence:.0%}",
            "triaged_at": "auto-triage applied",
        }
        if c.chip_family:
            reasons["chip_family"] = (
                f"keywords: {evidence(c.chip_family_indicators)} [{c.chip_family_confidence:.0%}]"
            )
        return reasons

    def _suggest_team(self, classification: ClassificationResult) -> Optional[str]:
        """Suggest team assignment based on classification."""
        if classification.is_security and classification.severity in ["critical", "high"]:
            return "security-team"

        team_mapping = {
            "cpu": "cpu-team",
            "gpu": "graphics-team",
            "firmware": "firmware-team",
            "driver": "driver-team",
            "kernel": "kernel-team",
            "memory": "memory-team",
            "bios": "firmware-team",
            "microcode": "cpu-team",
            "io": "io-team"
        }

        component_name = classification.component.value
        return team_mapping.get(component_name, "general-team")

    def _calculate_overall_confidence(self, classification: ClassificationResult) -> float:
        """Calculate overall confidence score."""
        weights = {
            "severity": 0.3,
            "component": 0.25,
            "chip_family": 0.2,
            "category": 0.25
        }

        chip_conf = classification.chip_family_confidence if classification.chip_family else 0.5

        score = (
            classification.severity_confidence * weights["severity"] +
            classification.component_confidence * weights["component"] +
            chip_conf * weights["chip_family"] +
            classification.category_confidence * weights["category"]
        )

        return round(score, 2)

    def _severity_to_priority(self, severity):
        """Map severity to priority."""
        from src.bug_tracker.domain.enums import Priority, Severity
        mapping = {
            Severity.CRITICAL: Priority.P0,
            Severity.HIGH: Priority.P1,
            Severity.MEDIUM: Priority.P2,
            Severity.LOW: Priority.P3,
            Severity.INFO: Priority.P4
        }
        return mapping.get(severity, Priority.P2)

    async def _apply_triage(self, bug_id: str, result: TriageResult) -> None:
        """Apply triage results to the bug."""
        db = await get_database()
        bug_repo = BugRepository(db)
        triage_repo = TriageResultRepository(db)
        comment_repo = CommentRepository(db)

        updates = {
            "severity": result.suggested_severity.value,
            "priority": result.suggested_priority.value,
            "component": result.suggested_component.value,
            "category": result.suggested_category.value,
            "status": Status.TRIAGED.value,
            "triaged_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }

        if result.suggested_chip_family:
            updates["chip_family"] = result.suggested_chip_family.value

        if result.suggested_team:
            updates["team"] = result.suggested_team

        await bug_repo.update(
            bug_id, updates, changed_by="triage_agent", reasons=result.field_reasons
        )

        await triage_repo.create(result)

        from src.bug_tracker.domain.entities import Comment
        comment = Comment(
            bug_id=bug_id,
            author="triage_agent",
            content=f"Auto-triage applied (confidence: {result.confidence_score:.0%})\n\n{result.reasoning}",
            comment_type="triage_note"
        )
        await comment_repo.create(comment)
