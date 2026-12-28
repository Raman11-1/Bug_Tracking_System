"""GitHub Issues API client."""

import httpx
import asyncio
from datetime import datetime
from typing import AsyncIterator, Optional
import json
from pathlib import Path

from src.bug_tracker.domain.entities import Bug
from src.bug_tracker.domain.keywords import has_keyword
from src.bug_tracker.domain.enums import (
    DataSource, Status, Severity, Priority, BugCategory, Component, ChipFamily
)


class GitHubClient:
    """Client for GitHub Issues API."""

    def __init__(self, token: Optional[str] = None):
        self.base_url = "https://api.github.com"
        self.token = token
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

        config_path = Path(__file__).parent / "config.json"
        with open(config_path) as f:
            self.config = json.load(f)

    async def fetch_issues(
        self,
        owner: str,
        repo: str,
        state: str = "all",
        since: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> AsyncIterator[Bug]:
        """Fetch issues from a GitHub repository.

        Args:
            owner: Repository owner
            repo: Repository name
            state: Issue state filter (all, open, closed)
            since: Only fetch issues updated after this date
            limit: Maximum number of issues to fetch
            offset: Number of issues to skip (use to avoid duplicates)
        """
        params = {
            "state": state,
            "per_page": min(limit, 100),
            "sort": "updated",
            "direction": "desc"
        }
        if since:
            params["since"] = since.isoformat()

        async with httpx.AsyncClient() as client:
            # Calculate starting page from offset
            page = (offset // 100) + 1
            skip_in_page = offset % 100
            fetched = 0

            while fetched < limit:
                params["page"] = page
                response = await client.get(
                    f"{self.base_url}/repos/{owner}/{repo}/issues",
                    headers=self.headers,
                    params=params
                )
                response.raise_for_status()
                issues = response.json()

                if not issues:
                    break

                for i, issue in enumerate(issues):
                    # Skip items on first page if offset specified
                    if skip_in_page > 0 and i < skip_in_page:
                        continue
                    skip_in_page = 0  # Only skip on first page

                    if fetched >= limit:
                        break
                    if "pull_request" in issue:
                        continue

                    yield self._transform_issue(issue, owner, repo)
                    fetched += 1

                page += 1
                await asyncio.sleep(0.1)

    async def fetch_issue(self, owner: str, repo: str, issue_number: int) -> Optional[Bug]:
        """Fetch a single issue."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/repos/{owner}/{repo}/issues/{issue_number}",
                headers=self.headers
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return self._transform_issue(response.json(), owner, repo)

    def _transform_issue(self, issue: dict, owner: str, repo: str) -> Bug:
        """Transform GitHub issue to Bug entity."""
        labels = [l["name"].lower() for l in issue.get("labels", [])]

        severity = self._detect_severity(labels, issue.get("title", ""), issue.get("body", ""))
        component = self._detect_component(labels, issue.get("title", ""), issue.get("body", ""))
        chip_family = self._detect_chip_family(issue.get("title", ""), issue.get("body", ""))
        category = self._detect_category(labels)

        status = Status.CLOSED if issue.get("state") == "closed" else Status.NEW

        return Bug(
            title=issue["title"],
            description=issue.get("body", "") or "",
            external_id=f"github:{owner}/{repo}#{issue['number']}",
            source=DataSource.GITHUB,
            severity=severity,
            priority=self._severity_to_priority(severity),
            component=component,
            chip_family=chip_family,
            category=category,
            status=status,
            assignee=issue["assignee"]["login"] if issue.get("assignee") else None,
            tags=labels,
            metadata={
                "github_url": issue["html_url"],
                "github_user": issue["user"]["login"],
                "github_repo": f"{owner}/{repo}",
                "github_number": issue["number"]
            },
            created_at=datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(issue["updated_at"].replace("Z", "+00:00")),
            closed_at=datetime.fromisoformat(issue["closed_at"].replace("Z", "+00:00")) if issue.get("closed_at") else None
        )

    def _detect_severity(self, labels: list, title: str, body: str) -> Severity:
        """Detect severity from labels and content."""
        text = f"{title} {body}".lower()
        mappings = self.config.get("label_mappings", {}).get("severity", {})

        for sev, keywords in mappings.items():
            if any(k in labels or has_keyword(text, k) for k in keywords):
                return Severity(sev)

        if any(has_keyword(text, w) for w in ["crash", "security", "vulnerability", "critical"]):
            return Severity.HIGH
        if any(has_keyword(text, w) for w in ["bug", "error", "fail"]):
            return Severity.MEDIUM
        return Severity.LOW

    def _detect_component(self, labels: list, title: str, body: str) -> Component:
        """Detect component from labels and content."""
        text = f"{title} {body}".lower()
        mappings = self.config.get("label_mappings", {}).get("component", {})

        for comp, keywords in mappings.items():
            if any(k in labels or has_keyword(text, k) for k in keywords):
                try:
                    return Component(comp.lower())
                except ValueError:
                    pass

        if any(has_keyword(text, w) for w in ["cpu", "processor", "core"]):
            return Component.CPU
        if any(has_keyword(text, w) for w in ["gpu", "graphics"]):
            return Component.GPU
        if any(has_keyword(text, w) for w in ["firmware", "bios", "uefi"]):
            return Component.FIRMWARE
        if any(has_keyword(text, w) for w in ["driver", "module"]):
            return Component.DRIVER
        return Component.OTHER

    def _detect_chip_family(self, title: str, body: str) -> Optional[ChipFamily]:
        """Detect chip family from content."""
        text = f"{title} {body}".lower()

        if any(has_keyword(text, w) for w in ["intel", "core i", "xeon", "atom"]):
            return ChipFamily.INTEL
        if any(has_keyword(text, w) for w in ["amd", "ryzen", "epyc", "radeon"]):
            return ChipFamily.AMD
        if any(has_keyword(text, w) for w in ["arm", "cortex", "aarch64"]):
            return ChipFamily.ARM
        if any(has_keyword(text, w) for w in ["qualcomm", "snapdragon"]):
            return ChipFamily.QUALCOMM
        if any(has_keyword(text, w) for w in ["nvidia", "geforce", "cuda"]):
            return ChipFamily.NVIDIA
        return None

    def _detect_category(self, labels: list) -> BugCategory:
        """Detect bug category from labels."""
        if any(l in labels for l in ["security", "vulnerability", "cve"]):
            return BugCategory.SECURITY
        if any(l in labels for l in ["performance", "slow", "optimization"]):
            return BugCategory.PERFORMANCE
        if any(l in labels for l in ["crash", "hang", "stability"]):
            return BugCategory.STABILITY
        return BugCategory.OTHER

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
