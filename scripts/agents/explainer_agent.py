"""Explainer Agent - Uses bug-explain skill to explain classifications."""

import asyncio
import sys
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / ".claude" / "skills" / "bug-explain" / "Scripts"))

from bug_explain import BugExplainSkill


@dataclass
class FieldExplanation:
    """Explanation for a single classification field."""
    field_name: str
    value: str
    confidence: float
    evidence: list[str]
    rule_applied: str
    alternatives: list[str]
    reasoning: str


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
    explained_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "bug_id": self.bug_id,
            "bug_title": self.bug_title,
            "source": self.source,
            "severity": {
                "value": self.severity.value,
                "confidence": self.severity.confidence,
                "evidence": self.severity.evidence,
                "rule": self.severity.rule_applied,
                "reasoning": self.severity.reasoning
            },
            "chip_family": {
                "value": self.chip_family.value,
                "confidence": self.chip_family.confidence,
                "evidence": self.chip_family.evidence,
                "rule": self.chip_family.rule_applied,
                "reasoning": self.chip_family.reasoning
            },
            "component": {
                "value": self.component.value,
                "confidence": self.component.confidence,
                "evidence": self.component.evidence,
                "rule": self.component.rule_applied,
                "reasoning": self.component.reasoning
            },
            "category": {
                "value": self.category.value,
                "confidence": self.category.confidence,
                "evidence": self.category.evidence,
                "rule": self.category.rule_applied,
                "reasoning": self.category.reasoning
            },
            "team_assignment": self.team_assignment,
            "overall_confidence": self.overall_confidence,
            "summary": self.summary,
            "explained_at": self.explained_at.isoformat()
        }


class ExplainerAgent:
    """Agent that explains bug classifications using the bug-explain skill."""

    TEAM_ROUTING = {
        ("security", "critical"): "security-team",
        ("security", "high"): "security-team",
        "cpu": "cpu-team",
        "gpu": "graphics-team",
        "firmware": "firmware-team",
        "driver": "driver-team",
        "kernel": "kernel-team",
    }

    def __init__(self):
        """Initialize with bug-explain skill."""
        self.skill = BugExplainSkill()

    def _parse_confidence(self, conf_str: str) -> float:
        """Parse confidence string like '90%' to float 0.9."""
        return float(conf_str.rstrip('%')) / 100

    def _determine_team(self, category: str, severity: str, component: str) -> str:
        """Determine team assignment."""
        if category.lower() == "security" and severity.lower() in ["critical", "high"]:
            return "security-team"

        comp_lower = component.lower()
        if comp_lower in self.TEAM_ROUTING:
            return self.TEAM_ROUTING[comp_lower]

        return "general-team"

    def explain_classification(self, bug_data: dict, classification_result: dict) -> BugExplanation:
        """
        Explain a bug's classification using the bug-explain skill.

        This method is called by the frontend/other components.
        It uses the skill internally to generate explanations.
        """
        from src.bug_tracker.domain.entities import Bug
        from src.bug_tracker.domain.enums import (
            Status, Severity, Priority, BugCategory, Component, DataSource, ChipFamily
        )

        bug = Bug(
            id=bug_data.get("id", ""),
            title=bug_data.get("title", ""),
            description=bug_data.get("description", ""),
            source=DataSource(bug_data.get("source", "manual")),
            external_id=bug_data.get("external_id"),
            cvss_score=bug_data.get("cvss_score"),
            cwe_id=bug_data.get("cwe_id")
        )

        exp = self.skill.explain_bug(bug)

        severity_exp = FieldExplanation(
            field_name="severity",
            value=exp["severity"]["value"],
            confidence=self._parse_confidence(exp["severity"]["confidence"]),
            evidence=exp["severity"]["evidence"],
            rule_applied=exp["severity"]["rule"],
            alternatives=[],
            reasoning=exp["severity"]["reasoning"]
        )

        chip_family_exp = FieldExplanation(
            field_name="chip_family",
            value=exp["chip_family"]["value"],
            confidence=self._parse_confidence(exp["chip_family"]["confidence"]),
            evidence=exp["chip_family"]["evidence"],
            rule_applied=exp["chip_family"]["rule"],
            alternatives=[],
            reasoning=exp["chip_family"]["reasoning"]
        )

        component_exp = FieldExplanation(
            field_name="component",
            value=exp["component"]["value"],
            confidence=self._parse_confidence(exp["component"]["confidence"]),
            evidence=exp["component"]["evidence"],
            rule_applied=exp["component"]["rule"],
            alternatives=[],
            reasoning=exp["component"]["reasoning"]
        )

        category_exp = FieldExplanation(
            field_name="category",
            value=exp["category"]["value"],
            confidence=self._parse_confidence(exp["category"]["confidence"]),
            evidence=exp["category"]["evidence"],
            rule_applied=exp["category"]["rule"],
            alternatives=[],
            reasoning=exp["category"]["reasoning"]
        )

        overall_confidence = (
            severity_exp.confidence +
            chip_family_exp.confidence +
            component_exp.confidence +
            category_exp.confidence
        ) / 4

        team = self._determine_team(
            exp["category"]["value"],
            exp["severity"]["value"],
            exp["component"]["value"]
        )

        summary = f"{exp['severity']['value']} severity {exp['chip_family']['value']} {exp['component']['value']} {exp['category']['value']} bug"

        return BugExplanation(
            bug_id=bug_data.get("id", ""),
            bug_title=bug_data.get("title", ""),
            source=bug_data.get("source", ""),
            severity=severity_exp,
            chip_family=chip_family_exp,
            component=component_exp,
            category=category_exp,
            team_assignment=team,
            overall_confidence=round(overall_confidence, 2),
            summary=summary
        )

    async def explain_all(self) -> list[BugExplanation]:
        """Explain all bugs using the skill."""
        explanations_data = await self.skill.explain_all_bugs()

        results = []
        for exp in explanations_data:
            severity_exp = FieldExplanation(
                field_name="severity",
                value=exp["severity"]["value"],
                confidence=self._parse_confidence(exp["severity"]["confidence"]),
                evidence=exp["severity"]["evidence"],
                rule_applied=exp["severity"]["rule"],
                alternatives=[],
                reasoning=exp["severity"]["reasoning"]
            )

            chip_family_exp = FieldExplanation(
                field_name="chip_family",
                value=exp["chip_family"]["value"],
                confidence=self._parse_confidence(exp["chip_family"]["confidence"]),
                evidence=exp["chip_family"]["evidence"],
                rule_applied=exp["chip_family"]["rule"],
                alternatives=[],
                reasoning=exp["chip_family"]["reasoning"]
            )

            component_exp = FieldExplanation(
                field_name="component",
                value=exp["component"]["value"],
                confidence=self._parse_confidence(exp["component"]["confidence"]),
                evidence=exp["component"]["evidence"],
                rule_applied=exp["component"]["rule"],
                alternatives=[],
                reasoning=exp["component"]["reasoning"]
            )

            category_exp = FieldExplanation(
                field_name="category",
                value=exp["category"]["value"],
                confidence=self._parse_confidence(exp["category"]["confidence"]),
                evidence=exp["category"]["evidence"],
                rule_applied=exp["category"]["rule"],
                alternatives=[],
                reasoning=exp["category"]["reasoning"]
            )

            overall_confidence = (
                severity_exp.confidence +
                chip_family_exp.confidence +
                component_exp.confidence +
                category_exp.confidence
            ) / 4

            team = self._determine_team(
                exp["category"]["value"],
                exp["severity"]["value"],
                exp["component"]["value"]
            )

            summary = f"{exp['severity']['value']} severity {exp['chip_family']['value']} {exp['component']['value']} {exp['category']['value']} bug"

            results.append(BugExplanation(
                bug_id=exp["bug_id"],
                bug_title=exp["bug_title"],
                source=exp["source"],
                severity=severity_exp,
                chip_family=chip_family_exp,
                component=component_exp,
                category=category_exp,
                team_assignment=team,
                overall_confidence=round(overall_confidence, 2),
                summary=summary
            ))

        return results


async def main():
    """Run the explainer agent."""
    print("=" * 80)
    print("EXPLAINER AGENT - Using bug-explain skill")
    print("=" * 80)

    agent = ExplainerAgent()
    explanations = await agent.explain_all()

    for exp in explanations:
        print(f"\n{'='*80}")
        print(f"BUG: {exp.bug_title}")
        print(f"{'='*80}")
        print(f"ID: {exp.bug_id[:8]}...")
        print(f"Source: {exp.source}")
        print(f"Overall Confidence: {exp.overall_confidence:.0%}")
        print(f"Summary: {exp.summary}")
        print(f"Team: {exp.team_assignment}")

        print(f"\n--- SEVERITY: {exp.severity.value} ({exp.severity.confidence:.0%}) ---")
        print(f"  Evidence: {exp.severity.evidence}")
        print(f"  Rule: {exp.severity.rule_applied}")
        print(f"  Reasoning: {exp.severity.reasoning}")

        print(f"\n--- CHIP FAMILY: {exp.chip_family.value} ({exp.chip_family.confidence:.0%}) ---")
        print(f"  Evidence: {exp.chip_family.evidence}")
        print(f"  Rule: {exp.chip_family.rule_applied}")
        print(f"  Reasoning: {exp.chip_family.reasoning}")

        print(f"\n--- COMPONENT: {exp.component.value} ({exp.component.confidence:.0%}) ---")
        print(f"  Evidence: {exp.component.evidence}")
        print(f"  Rule: {exp.component.rule_applied}")
        print(f"  Reasoning: {exp.component.reasoning}")

        print(f"\n--- CATEGORY: {exp.category.value} ({exp.category.confidence:.0%}) ---")
        print(f"  Evidence: {exp.category.evidence}")
        print(f"  Rule: {exp.category.rule_applied}")
        print(f"  Reasoning: {exp.category.reasoning}")


if __name__ == "__main__":
    asyncio.run(main())
