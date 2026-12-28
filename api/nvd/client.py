"""NVD (National Vulnerability Database) API client."""

import httpx
import asyncio
from datetime import datetime, timedelta
from typing import AsyncIterator, Optional
import json
from pathlib import Path

from src.bug_tracker.domain.entities import Bug
from src.bug_tracker.domain.keywords import has_keyword
from src.bug_tracker.domain.enums import (
    DataSource, Status, Severity, Priority, BugCategory, Component, ChipFamily
)


class NVDClient:
    """Client for NVD/CVE API."""

    def __init__(self, api_key: Optional[str] = None):
        self.base_url = "https://services.nvd.nist.gov/rest/json/cves/2.0"
        self.api_key = api_key
        self.headers = {}
        if api_key:
            self.headers["apiKey"] = api_key

        config_path = Path(__file__).parent / "config.json"
        with open(config_path) as f:
            self.config = json.load(f)

        rate_limits = self.config.get("rate_limits", {})
        key_type = "with_api_key" if api_key else "without_api_key"
        self.rate_limit = rate_limits.get(key_type, {}).get("requests", 5)
        self.rate_window = rate_limits.get(key_type, {}).get("window_seconds", 30)

    async def fetch_cves(
        self,
        keywords: Optional[list[str]] = None,
        since: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> AsyncIterator[Bug]:
        """Fetch CVEs from NVD.

        Args:
            keywords: Search keywords (e.g., ["Intel"])
            since: Only fetch CVEs modified after this date
            limit: Maximum number of CVEs to fetch
            offset: Starting index (use to skip already-imported CVEs)
        """
        params = {
            "resultsPerPage": min(limit, 100)
        }

        if keywords:
            params["keywordSearch"] = keywords[0]

        if since:
            params["lastModStartDate"] = since.strftime("%Y-%m-%dT%H:%M:%S.000")
            params["lastModEndDate"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000")

        async with httpx.AsyncClient(timeout=60.0) as client:
            start_index = offset  # Start from offset instead of 0
            fetched = 0

            while fetched < limit:
                params["startIndex"] = start_index

                response = await client.get(
                    self.base_url,
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()
                data = response.json()

                vulnerabilities = data.get("vulnerabilities", [])
                if not vulnerabilities:
                    break

                for vuln in vulnerabilities:
                    if fetched >= limit:
                        break

                    cve = vuln.get("cve", {})
                    bug = self._transform_cve(cve)
                    if bug:
                        yield bug
                        fetched += 1

                total_results = data.get("totalResults", 0)
                start_index += len(vulnerabilities)

                if start_index >= total_results:
                    break

                await asyncio.sleep(self.rate_window / self.rate_limit)

    async def fetch_cve_by_id(self, cve_id: str) -> Optional[Bug]:
        """Fetch a specific CVE by ID."""
        params = {"cveId": cve_id}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                self.base_url,
                headers=self.headers,
                params=params
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()

            data = response.json()
            vulnerabilities = data.get("vulnerabilities", [])
            if vulnerabilities:
                return self._transform_cve(vulnerabilities[0].get("cve", {}))
            return None

    async def fetch_semiconductor_cves(self, limit: int = 100) -> AsyncIterator[Bug]:
        """Fetch CVEs related to semiconductors/chips."""
        keywords = self.config.get("search_keywords", {}).get("semiconductor", [])
        async for bug in self.fetch_cves(keywords=keywords, limit=limit):
            yield bug

    def _transform_cve(self, cve: dict) -> Optional[Bug]:
        """Transform CVE to Bug entity."""
        cve_id = cve.get("id")
        if not cve_id:
            return None

        descriptions = cve.get("descriptions", [])
        description = ""
        for desc in descriptions:
            if desc.get("lang") == "en":
                description = desc.get("value", "")
                break

        cvss_score = self._extract_cvss_score(cve)
        severity = self._cvss_to_severity(cvss_score)
        cwe_ids = self._extract_cwe_ids(cve)
        chip_family = self._detect_chip_family(cve_id, description)
        component = self._detect_component(description)

        published = cve.get("published")
        modified = cve.get("lastModified")

        return Bug(
            title=cve_id,
            description=description,
            external_id=cve_id,
            source=DataSource.NVD,
            severity=severity,
            priority=self._severity_to_priority(severity),
            category=BugCategory.SECURITY,
            component=component,
            chip_family=chip_family,
            cvss_score=cvss_score,
            cwe_id=cwe_ids[0] if cwe_ids else None,
            status=Status.NEW,
            tags=cwe_ids,
            metadata={
                "nvd_url": f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                "cvss_version": "3.1",
                "cwe_ids": cwe_ids
            },
            created_at=datetime.fromisoformat(published.replace("Z", "+00:00")) if published else datetime.utcnow(),
            updated_at=datetime.fromisoformat(modified.replace("Z", "+00:00")) if modified else datetime.utcnow()
        )

    def _extract_cvss_score(self, cve: dict) -> Optional[float]:
        """Extract CVSS score from CVE data."""
        metrics = cve.get("metrics", {})

        for version in ["cvssMetricV31", "cvssMetricV30", "cvssMetricV2"]:
            metric_list = metrics.get(version, [])
            if metric_list:
                cvss_data = metric_list[0].get("cvssData", {})
                score = cvss_data.get("baseScore")
                if score is not None:
                    return float(score)
        return None

    def _extract_cwe_ids(self, cve: dict) -> list[str]:
        """Extract CWE IDs from CVE data."""
        cwe_ids = []
        weaknesses = cve.get("weaknesses", [])
        for weakness in weaknesses:
            for desc in weakness.get("description", []):
                value = desc.get("value", "")
                if value.startswith("CWE-"):
                    cwe_ids.append(value)
        return cwe_ids

    def _cvss_to_severity(self, cvss_score: Optional[float]) -> Severity:
        """Convert CVSS score to severity."""
        if cvss_score is None:
            return Severity.MEDIUM

        mappings = self.config.get("cvss_severity_mapping", {})
        if cvss_score >= mappings.get("critical", {}).get("min", 9.0):
            return Severity.CRITICAL
        if cvss_score >= mappings.get("high", {}).get("min", 7.0):
            return Severity.HIGH
        if cvss_score >= mappings.get("medium", {}).get("min", 4.0):
            return Severity.MEDIUM
        return Severity.LOW

    def _detect_chip_family(self, cve_id: str, description: str) -> Optional[ChipFamily]:
        """Detect chip family from CVE content."""
        text = f"{cve_id} {description}".lower()

        if any(has_keyword(text, w) for w in ["intel", "xeon", "core i", "atom", "icelake", "skylake"]):
            return ChipFamily.INTEL
        if any(has_keyword(text, w) for w in ["amd", "ryzen", "epyc", "zen"]):
            return ChipFamily.AMD
        if any(has_keyword(text, w) for w in ["arm", "cortex", "aarch64", "neoverse"]):
            return ChipFamily.ARM
        if any(has_keyword(text, w) for w in ["qualcomm", "snapdragon"]):
            return ChipFamily.QUALCOMM
        if any(has_keyword(text, w) for w in ["nvidia", "geforce", "cuda", "tesla"]):
            return ChipFamily.NVIDIA
        return None

    def _detect_component(self, description: str) -> Component:
        """Detect component from description."""
        text = description.lower()

        if any(has_keyword(text, w) for w in ["microcode", "cpu", "processor", "spectre", "meltdown"]):
            return Component.CPU
        if any(has_keyword(text, w) for w in ["gpu", "graphics", "display"]):
            return Component.GPU
        if any(has_keyword(text, w) for w in ["firmware", "bios", "uefi", "smc"]):
            return Component.FIRMWARE
        if any(has_keyword(text, w) for w in ["driver", "kernel module"]):
            return Component.DRIVER
        return Component.OTHER

    def _severity_to_priority(self, severity: Severity) -> Priority:
        """Map severity to priority."""
        mapping = {
            Severity.CRITICAL: Priority.P0,
            Severity.HIGH: Priority.P1,
            Severity.MEDIUM: Priority.P2,
            Severity.LOW: Priority.P3,
            Severity.INFO: Priority.P4
        }
        return mapping.get(severity, Priority.P2)
