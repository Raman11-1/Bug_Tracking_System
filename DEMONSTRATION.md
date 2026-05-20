# Bug Tracking System - Complete Demonstration

## Overview

This document demonstrates the complete flow of processing bugs from external APIs through classification.

---

## System Components

| Component Type | File Location | Purpose |
|----------------|---------------|---------|
| **Entry Point** | `main.py` | Routes CLI commands |
| **SKILL: Import** | `skills/data-import/` | Imports bugs from APIs |
| **SKILL: Triage** | `skills/bug-triage/` | Classifies bugs |
| **SKILL: Report** | `skills/bug-report/` | Generates reports |
| **SKILL: Explain** | `skills/bug-explain/` | Explains classifications |
| **API: NVD** | `api/nvd/client.py` | Fetches CVE vulnerabilities |
| **API: GitHub** | `api/github/client.py` | Fetches GitHub issues |
| **AGENT: Triage** | `agents/triage-agent.md` | Triage rules and instructions |
| **AGENT: Classification** | `agents/classification-agent.md` | Classification rules |
| **AGENT: Explainer** | `agents/explainer-agent.md` | Explanation rules |
| **AGENT: Routing** | `agents/routing-agent.md` | Team routing rules |
| **MCP SERVER** | `mcp/server.py` | Claude Code integration |
| **DATABASE** | `data/bug_tracker.db` | SQLite storage |

---

## Bug 1: CVE-2007-0661 (NVD API)

### Step 1: Import Command
```bash
uv run python main.py import-data nvd --limit=10
```

**Files Used:**
| File | Role |
|------|------|
| `main.py` | Entry Point |
| `skills/data-import/data_import.py` | **SKILL** |
| `api/nvd/client.py` | **API CLIENT** |

### Step 2: Raw Data from NVD API

**API:** `https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch=Intel`

| Field | Value |
|-------|-------|
| CVE ID | CVE-2007-0661 |
| Description | Intel Enterprise Southbridge 2 BMC, Intel Server Boards allow remote attackers to issue IPMI commands |
| CVSS Score | 5.4 |

### Step 3: Classification Logic

**File:** `api/nvd/client.py`

| Field | Method | Input | Rule | Result |
|-------|--------|-------|------|--------|
| **Severity** | `_cvss_to_severity()` | CVSS=5.4 | 4.0 <= 5.4 < 7.0 | **MEDIUM** |
| **Chip Family** | `_detect_chip_family()` | Description | Found "Intel" | **INTEL** |
| **Component** | `_detect_component()` | Description | Found "firmware", "BMC" | **FIRMWARE** |
| **Category** | Hardcoded | All CVEs | Security vulnerability | **SECURITY** |

### Step 4: Triage Command
```bash
uv run python main.py triage --auto
```

**Files Used:**
| File | Role |
|------|------|
| `skills/bug-triage/bug_triage.py` | **SKILL** |
| `scripts/agents/triage_agent.py` | **AGENT** |
| `scripts/agents/classification.py` | **CLASSIFICATION ENGINE** |
| `reference/chip_components.json` | **REFERENCE DATA** |

### Step 5: Final Triage Result

| Field | Value | Confidence | Reasoning |
|-------|-------|------------|-----------|
| Severity | MEDIUM | 85% | CVSS 5.4 = moderate risk |
| Chip Family | INTEL | 70% | Found "Intel" keyword |
| Component | FIRMWARE | 80% | Found "BMC", "firmware" |
| Category | SECURITY | 90% | CVE = security issue |
| Team | firmware-team | - | Firmware component routing |

---

## Bug 2: intel/linux-intel-lts#82 (GitHub API)

### Step 1: Import Command
```bash
uv run python main.py import-data github --limit=10
```

**Files Used:**
| File | Role |
|------|------|
| `main.py` | Entry Point |
| `skills/data-import/data_import.py` | **SKILL** |
| `api/github/client.py` | **API CLIENT** |

### Step 2: Raw Data from GitHub API

**API:** `https://api.github.com/repos/intel/linux-intel-lts/issues`

| Field | Value |
|-------|-------|
| Issue # | 82 |
| Title | [BUG] NULL pointer dereference in xe_display_flush_cleanup_work (Alder Lake + Arc A370M) |
| Body | CPU/iGPU: Intel Core i7-1260P (Alder Lake-P), dGPU: Intel Arc A370M |
| State | open |

### Step 3: Classification Logic

**File:** `api/github/client.py`

| Field | Method | Input | Rule | Result |
|-------|--------|-------|------|--------|
| **Severity** | `_detect_severity()` | Title+Body | No CVSS, found "BUG" | **MEDIUM** |
| **Chip Family** | `_detect_chip_family()` | Title+Body | Found "Intel", "Alder Lake" | **INTEL** |
| **Component** | `_detect_component()` | Title+Body | Found "CPU" in text | **CPU** |
| **Category** | `_detect_category()` | Title+Body | Found crash keywords | **STABILITY** |

### Step 4 & 5: Triage Result

| Field | Value | Confidence | Reasoning |
|-------|-------|------------|-----------|
| Severity | HIGH | 80% | "NULL pointer dereference" = crash |
| Chip Family | INTEL | 90% | Multiple Intel keywords |
| Component | GPU | 75% | "xe driver", "Arc A370M" |
| Category | STABILITY | 85% | System crash during suspend |
| Team | graphics-team | - | GPU component routing |

---

## MCP Server Integration

### Start Server
```bash
uv run python main.py server
```

**File:** `mcp/server.py`

### Available Tools

| Tool | Description |
|------|-------------|
| `create_bug` | Create new bug |
| `get_bug` | Get bug by ID |
| `update_bug` | Update fields |
| `list_bugs` | List with filters |
| `search_bugs` | Full-text search |
| `transition_bug` | Change status |
| `assign_bug` | Assign to team |
| `get_bug_stats` | Statistics |

---

## Commands Reference

```bash
# Import from NVD
uv run python main.py import-data nvd --limit=50

# Import from GitHub
uv run python main.py import-data github --limit=50

# Auto-triage all bugs
uv run python main.py triage --auto

# View statistics
uv run python main.py stats

# Generate report
uv run python main.py report summary

# Start MCP server
uv run python main.py server
```
