"""Triage agent for automated bug classification."""

import re
from datetime import datetime
from typing import Optional

from src.bug_tracker.domain.entities import Bug, TriageResult
from src.bug_tracker.domain.enums import Status
from src.bug_tracker.database.connection import get_database
from src.bug_tracker.database.repositories import BugRepository, TriageResultRepository, CommentRepository
from .classification import ClassificationEngine, ClassificationResult, keyword_pattern


class TriageAgent:
    """Agent for automated bug triage."""

    def __init__(self):
        self.classifier = ClassificationEngine()

    async def triage_bug(self, bug: Bug, auto_apply: bool = False) -> TriageResult:
        """Triage a single bug."""
        classification = self.classifier.classify(bug)

        suggested_team = self._suggest_team(classification)

        confidence = self._calculate_overall_confidence(classification)

        field_reasons = self._field_reasons(bug, classification, suggested_team, confidence)
        reasoning = self._reasoning_text(field_reasons)
        if classification.needs_review:
            reasoning += "\n** LOW CONFIDENCE - Manual review recommended **"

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
            field_reasons=field_reasons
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

    # Overall-confidence weights (keep in sync with _calculate_overall_confidence)
    WEIGHTS = {"severity": 0.30, "component": 0.25, "chip_family": 0.20, "category": 0.25}
    AUTO_APPLY_THRESHOLD = 0.7

    TEAM_MAPPING = {
        "cpu": "cpu-team", "gpu": "graphics-team", "firmware": "firmware-team",
        "driver": "driver-team", "kernel": "kernel-team", "memory": "memory-team",
        "bios": "firmware-team", "microcode": "cpu-team", "io": "io-team",
    }

    @staticmethod
    def _snippet(text: str, keyword: str, width: int = 35) -> str:
        """Return the words around the first whole-word hit of keyword, e.g. '...drm/i915/hwmon: Get rid...'."""
        m = re.search(keyword_pattern(keyword), text, re.IGNORECASE)
        if not m:
            return ""
        a, b = max(0, m.start() - width), min(len(text), m.end() + width)
        piece = " ".join(text[a:b].split())
        return f'"{"..." if a > 0 else ""}{piece}{"..." if b < len(text) else ""}"'

    def _keyword_evidence(self, text: str, keywords: list[str]) -> str:
        """'drm', 'i915' found in "...drm/i915/hwmon..." """
        quoted = ", ".join(f"'{k}'" for k in keywords[:4])
        snippet = self._snippet(text, keywords[0]) if keywords else ""
        return f"{quoted} found in {snippet}" if snippet else quoted

    def _field_reasons(
        self,
        bug: Bug,
        c: ClassificationResult,
        team: Optional[str],
        confidence: float,
    ) -> dict[str, str]:
        """A full explanation per bugs-table field, stored in history.change_reason.

        Each reason states: the evidence found, the rule applied, and the confidence.
        """
        text = f"{bug.title} {bug.description or ''}"
        reasons: dict[str, str] = {}

        # --- severity ---------------------------------------------------
        sev = c.severity.value.upper()
        if bug.cvss_score is not None:
            bands = [(9.0, "9.0-10.0"), (7.0, "7.0-8.9"), (4.0, "4.0-6.9"), (0.0, "0.1-3.9")]
            band = next(r for lo, r in bands if bug.cvss_score >= lo)
            reasons["severity"] = (
                f"CVSS base score {bug.cvss_score} is in the {sev} band ({band}) of the CVSS v3 "
                f"severity scale, so severity = {sev}. A CVSS score takes precedence over "
                f"keyword matching. Confidence {c.severity_confidence:.0%}."
            )
        elif c.severity_indicators and c.severity_indicators != ["default"]:
            reasons["severity"] = (
                f"No CVSS score. {sev}-severity keywords "
                f"{self._keyword_evidence(text, c.severity_indicators)}, so severity = {sev}. "
                f"Confidence {c.severity_confidence:.0%} (50% + 10% per keyword)."
            )
        else:
            reasons["severity"] = (
                f"No CVSS score and no severity keywords in the title or description; "
                f"defaulted to {sev}. Confidence only {c.severity_confidence:.0%}: needs manual review."
            )

        # --- priority ---------------------------------------------------
        reasons["priority"] = (
            f"Priority follows severity: CRITICAL->P0, HIGH->P1, MEDIUM->P2, LOW->P3. "
            f"Severity is {sev}, so priority = {self._severity_to_priority(c.severity).value.upper()}."
        )

        # --- component --------------------------------------------------
        comp = c.component.value
        if c.component_indicators and c.component_indicators != ["no matches"]:
            others = [
                f"{name} ({len(kws)} hit{'s' if len(kws) > 1 else ''}: {', '.join(kws[:3])})"
                for name, kws in c.component_candidates if name != comp
            ]
            n = len(c.component_indicators)
            reasons["component"] = (
                f"{comp.upper()} keywords {self._keyword_evidence(text, c.component_indicators)}. "
                f"{n} keyword hit{'s' if n > 1 else ''} -> confidence {c.component_confidence:.0%} "
                f"(50% + 15% per hit). "
                + (f"Also matched but scored lower: {'; '.join(others)}." if others
                   else "No other component matched.")
            )
        else:
            reasons["component"] = (
                "No component keywords (cpu, gpu, firmware, driver, memory, io, kernel) in the "
                f"title or description; set to OTHER. Confidence {c.component_confidence:.0%}: "
                "needs manual review."
            )

        # --- chip family ------------------------------------------------
        if c.chip_family:
            micro = f" Microarchitecture: {c.microarchitecture}." if c.microarchitecture else ""
            reasons["chip_family"] = (
                f"{c.chip_family.value} keywords "
                f"{self._keyword_evidence(text, c.chip_family_indicators)}.{micro} "
                f"Confidence {c.chip_family_confidence:.0%} (60% + 10% per keyword)."
            )
        else:
            reasons["chip_family"] = (
                "No chip-vendor keyword (Intel, AMD, ARM, NVIDIA, Qualcomm, Apple) appears as a whole "
                "word in the title or description, so no chip family is assigned."
            )

        # --- category ---------------------------------------------------
        cat = c.category.value.upper()
        if "has_security_identifier" in c.category_indicators:
            ids = []
            if bug.cvss_score is not None:
                ids.append(f"a CVSS score ({bug.cvss_score})")
            if bug.cwe_id:
                ids.append(f"a CWE weakness ID ({bug.cwe_id})")
            if re.search(r"\bcve\b", text, re.IGNORECASE):
                ids.append(f"a CVE reference ({bug.external_id or 'in text'})")
            reasons["category"] = (
                f"The bug has {' and '.join(ids)}; any security identifier makes it "
                f"category = SECURITY. Confidence {c.category_confidence:.0%}."
            )
        elif c.category_indicators and c.category_indicators != ["default"]:
            reasons["category"] = (
                f"{cat} keywords {self._keyword_evidence(text, c.category_indicators)}, "
                f"so category = {cat}. Confidence {c.category_confidence:.0%}."
            )
        else:
            reasons["category"] = (
                f"No security identifier and no category keywords; set to OTHER. "
                f"Confidence {c.category_confidence:.0%}."
            )

        # --- team -------------------------------------------------------
        component_team = self.TEAM_MAPPING.get(comp, "general-team")
        if team == "security-team":
            reasons["team"] = (
                f"Routing rule 1: security bugs with CRITICAL or HIGH severity go to security-team. "
                f"This bug is SECURITY with severity {sev}, so team = security-team "
                f"(overrides the component route {comp.upper()} -> {component_team})."
            )
        else:
            why_not = (f"Rule 1 (security-team) does not apply: severity {sev} is not CRITICAL/HIGH. "
                       if c.is_security else "Rule 1 (security-team) does not apply: not a security bug. ")
            reasons["team"] = (
                f"{why_not}Rule 2 routes by component: {comp.upper()} -> {team}."
            )

        # --- status / triaged_at ------------------------------------------
        chip_conf = c.chip_family_confidence if c.chip_family else 0.5
        w = self.WEIGHTS
        breakdown = (
            f"severity {c.severity_confidence:.0%} x {w['severity']:.2f} + "
            f"component {c.component_confidence:.0%} x {w['component']:.2f} + "
            f"chip {chip_conf:.0%} x {w['chip_family']:.2f}"
            f"{'' if c.chip_family else ' (no chip found, neutral 50%)'} + "
            f"category {c.category_confidence:.0%} x {w['category']:.2f} = {confidence:.0%}"
        )
        if confidence >= self.AUTO_APPLY_THRESHOLD:
            verdict = f"which meets the {self.AUTO_APPLY_THRESHOLD:.0%} auto-apply threshold, so the bug is marked TRIAGED."
        else:
            verdict = (f"which is BELOW the {self.AUTO_APPLY_THRESHOLD:.0%} auto-apply threshold, "
                       f"so this triage should not be applied without manual review.")
        reasons["status"] = f"Overall triage confidence: {breakdown}, {verdict}"
        reasons["triaged_at"] = f"Time the triage_agent applied this triage (overall confidence {confidence:.0%})."
        return reasons

    def _reasoning_text(self, reasons: dict[str, str]) -> str:
        """Multi-line summary of all field reasons (stored in triage_results and comments)."""
        order = ["severity", "priority", "component", "chip_family", "category", "team", "status"]
        return "\n".join(f"{f.upper()}: {reasons[f]}" for f in order if f in reasons)

    def _suggest_team(self, classification: ClassificationResult) -> Optional[str]:
        """Suggest team assignment based on classification."""
        if classification.is_security and classification.severity in ["critical", "high"]:
            return "security-team"

        component_name = classification.component.value
        return self.TEAM_MAPPING.get(component_name, "general-team")

    def _calculate_overall_confidence(self, classification: ClassificationResult) -> float:
        """Calculate overall confidence score."""
        weights = self.WEIGHTS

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

        # Always set chip_family: clears a wrong guess made at import time when no chip keyword is found
        updates["chip_family"] = (
            result.suggested_chip_family.value if result.suggested_chip_family else None
        )

        if result.suggested_team:
            updates["team"] = result.suggested_team

        await bug_repo.update(
            bug_id, updates, changed_by="triage_agent", reasons=result.field_reasons
        )

        result.auto_applied = True
        await triage_repo.create(result)

        from src.bug_tracker.domain.entities import Comment
        comment = Comment(
            bug_id=bug_id,
            author="triage_agent",
            content=f"Auto-triage applied (confidence: {result.confidence_score:.0%})\n\n{result.reasoning}",
            comment_type="triage_note"
        )
        await comment_repo.create(comment)

    async def record_not_applied(self, bug_id: str, result: TriageResult) -> None:
        """Save a below-threshold triage as a suggestion: the bug stays NEW, but the
        triage_results row and a comment explain what was suggested and why it was held back."""
        from src.bug_tracker.domain.entities import Comment

        db = await get_database()
        result.auto_applied = False
        await TriageResultRepository(db).create(result)
        await CommentRepository(db).create(Comment(
            bug_id=bug_id,
            author="triage_agent",
            content=(
                f"Triage NOT applied: overall confidence {result.confidence_score:.0%} is below the "
                f"{self.AUTO_APPLY_THRESHOLD:.0%} auto-apply threshold. Bug left as NEW for manual "
                f"review. Suggested values and evidence:\n\n{result.reasoning}"
            ),
            comment_type="triage_note"
        ))
