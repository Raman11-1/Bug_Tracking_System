"""Classification engine for bug analysis."""

import re
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from src.bug_tracker.domain.entities import Bug
from src.bug_tracker.domain.enums import Severity, Priority, Component, ChipFamily, BugCategory
from src.bug_tracker.domain.keywords import keyword_pattern  # re-exported for triage_agent


@dataclass
class ClassificationResult:
    """Result of classification analysis."""
    severity: Severity
    severity_confidence: float
    severity_indicators: list[str]

    component: Component
    component_confidence: float
    component_indicators: list[str]

    chip_family: Optional[ChipFamily]
    chip_family_confidence: float
    microarchitecture: Optional[str]
    chip_family_indicators: list[str]

    category: BugCategory
    category_confidence: float
    category_indicators: list[str]

    is_security: bool
    needs_review: bool

    # Every component whose keywords matched: [(component, [matched keywords]), ...],
    # strongest first. Lets the triage reason say which alternatives lost.
    component_candidates: list = field(default_factory=list)


class ClassificationEngine:
    """Engine for classifying bugs based on content analysis."""

    def __init__(self):
        self.patterns = self._load_patterns()

    def _load_patterns(self) -> dict:
        """Load classification patterns from reference files."""
        reference_path = Path(__file__).parent.parent.parent / "reference" / "chip_components.json"
        patterns = self._default_patterns()
        if reference_path.exists():
            with open(reference_path, encoding="utf-8") as f:
                loaded = json.load(f)
            # The file's sections replace the defaults; sections it lacks keep the default.
            # (Previously a file without "severity_keywords" disabled keyword severity entirely.)
            patterns.update(loaded)
            if "components" in loaded:
                patterns.pop("component_keywords", None)
            if "bug_categories" in loaded:
                patterns.pop("category_keywords", None)
        return patterns

    def _default_patterns(self) -> dict:
        """Default patterns if config file not found."""
        return {
            "severity_keywords": {
                "critical": ["remote code execution", "rce", "arbitrary code", "privilege escalation", "0-day", "zero-day"],
                "high": ["denial of service", "crash", "data loss", "security", "vulnerability", "buffer overflow"],
                "medium": ["performance", "memory leak", "slow", "regression"],
                "low": ["cosmetic", "typo", "minor", "documentation"]
            },
            "component_keywords": {
                "cpu": ["cpu", "processor", "core", "microcode", "spectre", "meltdown", "branch predictor"],
                "gpu": ["gpu", "graphics", "display", "shader", "render", "drm", "vulkan"],
                "firmware": ["firmware", "bios", "uefi", "smc", "ec", "nvram", "acpi"],
                "driver": ["driver", "module", "kmod", "kernel module"],
                "kernel": ["kernel", "scheduler", "syscall", "mm"],
                "memory": ["dram", "cache", "numa", "memory controller"]
            },
            "chip_families": {
                "Intel": ["intel", "core i", "xeon", "atom", "skylake", "icelake", "alderlake", "raptorlake"],
                "AMD": ["amd", "ryzen", "epyc", "radeon", "zen"],
                "ARM": ["arm", "cortex", "neoverse", "aarch64"],
                "Qualcomm": ["qualcomm", "snapdragon"],
                "NVIDIA": ["nvidia", "geforce", "cuda", "tesla"]
            },
            "category_keywords": {
                "security": ["cve", "vulnerability", "exploit", "attack", "bypass", "injection"],
                "performance": ["slow", "latency", "throughput", "regression", "benchmark"],
                "stability": ["crash", "hang", "freeze", "panic", "bsod"],
                "compatibility": ["incompatible", "unsupported", "conflict"],
                "power": ["battery", "power", "thermal", "suspend", "resume"]
            }
        }

    def classify(self, bug: Bug) -> ClassificationResult:
        """Classify a bug based on its content."""
        text = f"{bug.title} {bug.description}".lower()

        severity, sev_conf, sev_ind = self._classify_severity(bug, text)
        component, comp_conf, comp_ind = self._classify_component(text)
        chip_family, chip_conf, micro, chip_ind = self._classify_chip_family(text)
        category, cat_conf, cat_ind = self._classify_category(bug, text)

        is_security = (
            category == BugCategory.SECURITY or
            bug.cwe_id is not None or
            bug.cvss_score is not None
        )

        needs_review = (
            sev_conf < 0.6 or
            comp_conf < 0.6 or
            (is_security and sev_conf < 0.8)
        )

        return ClassificationResult(
            severity=severity,
            severity_confidence=sev_conf,
            severity_indicators=sev_ind,
            component=component,
            component_confidence=comp_conf,
            component_indicators=comp_ind,
            chip_family=chip_family,
            chip_family_confidence=chip_conf,
            microarchitecture=micro,
            chip_family_indicators=chip_ind,
            category=category,
            category_confidence=cat_conf,
            category_indicators=cat_ind,
            is_security=is_security,
            needs_review=needs_review,
            component_candidates=self._component_candidates(text)
        )

    def _component_candidates(self, text: str) -> list[tuple[str, list[str]]]:
        """All components with at least one keyword hit, most hits first."""
        keywords = self.patterns.get("component_keywords") or self.patterns.get("components", {})
        found = []
        for comp_name, comp_data in keywords.items():
            kw_list = comp_data if isinstance(comp_data, list) else comp_data.get("keywords", [])
            matched = [kw for kw in kw_list if self._keyword_match(kw, text)]
            if matched:
                found.append((comp_name.lower(), matched))
        return sorted(found, key=lambda item: -len(item[1]))

    def _classify_severity(self, bug: Bug, text: str) -> tuple[Severity, float, list[str]]:
        """Classify severity based on CVSS, keywords, and patterns."""
        indicators = []

        if bug.cvss_score is not None:
            indicators.append(f"CVSS: {bug.cvss_score}")
            if bug.cvss_score >= 9.0:
                return Severity.CRITICAL, 0.95, indicators
            elif bug.cvss_score >= 7.0:
                return Severity.HIGH, 0.9, indicators
            elif bug.cvss_score >= 4.0:
                return Severity.MEDIUM, 0.85, indicators
            else:
                return Severity.LOW, 0.85, indicators

        keywords = self.patterns.get("severity_keywords", {})

        for sev_name, kw_list in [
            ("critical", keywords.get("critical", [])),
            ("high", keywords.get("high", [])),
            ("medium", keywords.get("medium", [])),
            ("low", keywords.get("low", []))
        ]:
            matched = [kw for kw in kw_list if self._keyword_match(kw, text)]
            if matched:
                indicators.extend(matched)
                confidence = min(0.5 + len(matched) * 0.1, 0.85)
                return Severity(sev_name), confidence, indicators

        return Severity.MEDIUM, 0.4, ["default"]

    def _classify_component(self, text: str) -> tuple[Component, float, list[str]]:
        """Classify component based on keywords."""
        keywords = self.patterns.get("component_keywords", {})
        if not keywords:
            keywords = self.patterns.get("components", {})

        best_component = Component.OTHER
        best_confidence = 0.0
        best_indicators = []

        for comp_name, comp_data in keywords.items():
            kw_list = comp_data if isinstance(comp_data, list) else comp_data.get("keywords", [])
            matched = [kw for kw in kw_list if self._keyword_match(kw, text)]

            if matched:
                confidence = min(0.5 + len(matched) * 0.15, 0.9)
                if confidence > best_confidence:
                    try:
                        best_component = Component(comp_name.lower())
                    except ValueError:
                        continue
                    best_confidence = confidence
                    best_indicators = matched

        if best_confidence == 0.0:
            return Component.OTHER, 0.3, ["no matches"]

        return best_component, best_confidence, best_indicators

    def _keyword_match(self, keyword: str, text: str) -> bool:
        """Match keyword as a whole word (see keyword_pattern)."""
        return bool(re.search(keyword_pattern(keyword), text, re.IGNORECASE))


    def _classify_chip_family(self, text: str) -> tuple[Optional[ChipFamily], float, Optional[str], list[str]]:
        """Classify chip family based on keywords."""
        families = self.patterns.get("chip_families", {})

        best_family = None
        best_confidence = 0.0
        best_indicators = []
        microarchitecture = None

        for family_name, family_data in families.items():
            if isinstance(family_data, dict):
                kw_list = family_data.get("keywords", [])
                micros = family_data.get("microarchitectures", [])
            else:
                kw_list = family_data
                micros = []

            matched = [kw for kw in kw_list if self._keyword_match(kw, text)]

            micro_matches = [m for m in micros if m.lower() in text]
            if micro_matches:
                matched.extend(micro_matches)
                microarchitecture = micro_matches[0]

            if matched:
                confidence = min(0.6 + len(matched) * 0.1, 0.95)
                if confidence > best_confidence:
                    try:
                        best_family = ChipFamily(family_name)
                    except ValueError:
                        continue
                    best_confidence = confidence
                    best_indicators = matched

        return best_family, best_confidence, microarchitecture, best_indicators

    def _classify_category(self, bug: Bug, text: str) -> tuple[BugCategory, float, list[str]]:
        """Classify bug category."""
        indicators = []

        if bug.cwe_id or bug.cvss_score or "cve" in text:
            indicators.append("has_security_identifier")
            return BugCategory.SECURITY, 0.9, indicators

        keywords = self.patterns.get("category_keywords", {})
        if not keywords:
            keywords = self.patterns.get("bug_categories", {})

        for cat_name, cat_data in keywords.items():
            kw_list = cat_data if isinstance(cat_data, list) else cat_data.get("keywords", [])
            matched = [kw for kw in kw_list if self._keyword_match(kw, text)]

            if matched:
                indicators.extend(matched)
                confidence = min(0.5 + len(matched) * 0.1, 0.85)
                try:
                    return BugCategory(cat_name), confidence, indicators
                except ValueError:
                    continue

        return BugCategory.OTHER, 0.3, ["default"]
