"""Data ingestion clients for external bug sources."""

from .github_client import GitHubClient
from .nvd_client import NVDClient

__all__ = ["GitHubClient", "NVDClient"]
