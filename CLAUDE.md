# Bug Tracking System

Semiconductor-focused bug tracking system with MCP integration for Claude Code.

## Project Overview

This system tracks bugs and vulnerabilities related to chip manufacturing and semiconductor components (Intel, AMD, ARM, NVIDIA, Qualcomm). It integrates with external data sources (NVD, GitHub) and provides intelligent triage via AI agents.

## Architecture

```
├── CLAUDE.md                   # Project instructions
├── .mcp.json                   # MCP Server configuration (root level)
│
├── .claude/                    # Claude Code configuration
│   ├── settings.json           # Claude Code settings
│   ├── agents/                 # Agent definitions (MD files)
│   │   ├── triage-agent/triage-agent.md
│   │   ├── routing-agent/routing-agent.md
│   │   ├── classification-agent/classification-agent.md
│   │   └── explainer-agent/explainer-agent.md
│   ├── agent-memory/           # Agent memory storage
│   ├── hooks/                  # Hook scripts
│   └── skills/                 # Skill definitions
│       ├── bug-triage/
│       │   ├── SKILL.md
│       │   └── Scripts/bug_triage.py
│       ├── data-import/
│       │   ├── SKILL.md
│       │   └── Scripts/data_import.py
│       ├── bug-report/
│       │   ├── SKILL.md
│       │   └── Scripts/bug_report.py
│       └── bug-explain/
│           ├── SKILL.md
│           └── Scripts/bug_explain.py
│
├── main.py                     # CLI Entry Point
│
├── frontend/                   # Streamlit Web UI
│   └── app.py                  # Interactive 5-step workflow dashboard
│
├── mcp/                        # MCP Server implementation
│   ├── server.py               # Main MCP server with 14 tools
│   └── config/server.json      # Tool definitions
│
├── src/bug_tracker/            # Core source code
│   ├── domain/                 # Entities, enums
│   │   ├── entities.py         # Bug, Comment, HistoryEntry, TriageResult
│   │   └── enums.py            # Status, Severity, Priority, ChipFamily, Component
│   ├── database/               # SQLite connection, repositories
│   │   ├── connection.py       # Async database with context manager
│   │   ├── schema.py           # Table definitions
│   │   └── repositories.py     # Data access layer
│   └── services/               # Business logic
│
├── api/                        # External API clients
│   ├── github/                 # GitHub Issues API
│   │   ├── client.py           # GitHubClient class
│   │   └── config.json         # Repo configurations
│   └── nvd/                    # NVD/CVE API
│       ├── client.py           # NVDClient class
│       └── config.json         # API settings
│
├── scripts/                    # Utility scripts
│   ├── agents/                 # Agent Python implementations
│   │   ├── triage_agent.py     # TriageAgent class
│   │   ├── classification.py   # ClassificationEngine
│   │   └── explainer_agent.py  # ExplainerAgent
│   ├── create_demo_pdf.py
│   └── generate_plan_pdf.py
│
├── reference/                  # Reference data
│   ├── chip_components.json    # Chip families, keywords
│   └── data_sources.json       # Data source configs
│
├── memory/                     # Agent memory storage
│   └── teams.json              # Team routing config
│
├── data/                       # SQLite database
│   └── bug_tracker.db          # Main database file (WAL mode)
│
└── docs/                       # Documentation
    ├── DEMONSTRATION.md        # Full system walkthrough
    └── Bug_Tracking_Demonstration.pdf
```

## Quick Start

### 1. Install Dependencies
```bash
uv sync
```

### 2. Initialize Database
```bash
uv run python main.py init
```

### 3. Start Web Frontend (Recommended)
```bash
uv run streamlit run frontend/app.py
```
Open http://localhost:8501 in your browser.

### 4. Or Use CLI Commands
```bash
# Import from NVD (CVE vulnerabilities)
uv run python main.py import-data nvd --limit=50

# Import from GitHub (Intel repo issues)
uv run python main.py import-data github --limit=50

# Auto-triage all bugs
uv run python main.py triage --auto

# View statistics
uv run python main.py stats

# Generate report
uv run python main.py report summary
```

## Frontend (Streamlit Dashboard)

Interactive 5-step workflow for bug tracking with AI-powered triage.

### Start Frontend
```bash
uv run streamlit run frontend/app.py
```

### Workflow Steps

| Step | Action | Description |
|------|--------|-------------|
| **1. Select Source** | Click NVD or GitHub button | Choose data source |
| **2. Import Bugs** | Slider + Import button | Fetch 1-20 bugs from API |
| **3. Triage & Classify** | Run AI Triage button | Classify severity, component, chip family |
| **4. AI Explanations** | Generate Explanations button | Get Claude-powered reasoning (optional) |
| **5. Dashboard** | View results | Charts, tables, detailed analysis |

### Frontend Features
- **Interactive Buttons** - No commands needed, click to execute
- **Real-time Import** - Fetch bugs from NVD/GitHub APIs
- **AI Triage** - Automatic classification using TriageAgent
- **Explainer Agent** - Claude-powered explanations for classifications
- **Charts** - Plotly pie/bar charts for severity, chip family, source
- **Clear Database** - Reset and start fresh
- **Triage Pending** - Process existing untriaged bugs

### Sidebar Controls
- **Reset Workflow** - Start over from Step 1
- **Skip to Dashboard** - Jump to results view
- **Clear Database** - Delete all bugs and start fresh

## CLI Commands Reference

| Command | Description |
|---------|-------------|
| `uv run python main.py init` | Initialize database |
| `uv run python main.py import-data nvd --limit=50` | Import CVEs from NVD |
| `uv run python main.py import-data github --limit=50` | Import issues from GitHub |
| `uv run python main.py triage --auto` | Auto-classify all bugs |
| `uv run python main.py stats` | View bug statistics |
| `uv run python main.py report summary` | Generate summary report |
| `uv run python main.py server` | Start MCP server |

## MCP Tools (for Claude Code)

### CRUD Operations
- `create_bug` - Create new bug
- `get_bug` - Get bug by ID
- `update_bug` - Update bug fields
- `delete_bug` - Delete bug

### Workflow
- `transition_bug` - Change status (new → triaged → resolved)
- `assign_bug` - Assign to user/team
- `add_comment` - Add comment to bug

### Queries
- `list_bugs` - List with filters (status, severity, chip_family)
- `search_bugs` - Full-text search
- `get_untriaged_bugs` - Bugs needing triage
- `get_security_bugs` - Security vulnerabilities
- `get_bug_stats` - Statistics by status/severity

### History
- `get_bug_history` - Audit trail for bug
- `get_bug_comments` - Comments on bug

## Skills (Slash Commands)

Skills are Claude Code slash commands located in `.claude/skills/`. Each skill has a `SKILL.md` file with frontmatter.

| Skill | Command | Description |
|-------|---------|-------------|
| **Bug Triage** | `/bug-triage` | Classify bugs by severity, component, chip family, assign to teams |
| **Data Import** | `/data-import` | Import bugs from NVD (CVE) or GitHub Issues |
| **Bug Report** | `/bug-report` | Generate summary, security, component, or chip family reports |
| **Bug Explain** | `/bug-explain` | Explain how bugs were classified with evidence and reasoning |

### Skill File Format
```markdown
---
name: skill-name
description: What the skill does
---
# Skill instructions...
```

## Agents

Agents are defined in `.claude/agents/` with markdown specifications and Python implementations in `scripts/agents/`.

| Agent | Definition | Implementation | Purpose |
|-------|------------|----------------|---------|
| **Triage Agent** | `.claude/agents/triage-agent/` | `scripts/agents/triage_agent.py` | Analyzes bugs, assigns severity/component/chip family/team |
| **Classification Agent** | `.claude/agents/classification-agent/` | `scripts/agents/classification.py` | Pattern matching with keywords from reference files |
| **Explainer Agent** | `.claude/agents/explainer-agent/` | `scripts/agents/explainer_agent.py` | Rule-based explanations for classifications |
| **Routing Agent** | `.claude/agents/routing-agent/` | - | Routes bugs to appropriate teams |

### Classification Logic

**Severity (from CVSS or keywords):**
| CVSS Score | Keywords | Severity |
|------------|----------|----------|
| >= 9.0 | remote code execution, privilege escalation | CRITICAL |
| >= 7.0 | crash, security, vulnerability, buffer overflow | HIGH |
| >= 4.0 | bug, error, performance, memory leak | MEDIUM |
| < 4.0 | cosmetic, typo, minor | LOW |

**Chip Family Detection:**
| Keywords | Chip Family |
|----------|-------------|
| intel, xeon, core i, atom, i915, xe, skylake | INTEL |
| amd, ryzen, epyc, radeon, zen | AMD |
| arm, cortex, aarch64, neoverse | ARM |
| nvidia, geforce, cuda, tesla | NVIDIA |
| qualcomm, snapdragon | QUALCOMM |

**Component Detection:**
| Keywords | Component |
|----------|-----------|
| microcode, cpu, processor, spectre, meltdown | CPU |
| gpu, graphics, display, drm, shader | GPU |
| firmware, bios, uefi, bmc, acpi | FIRMWARE |
| driver, module, kmod | DRIVER |
| kernel, scheduler, syscall | KERNEL |

**Team Routing:**
| Component/Category | Team |
|--------------------|------|
| Security + Critical/High | security-team |
| CPU, Microcode | cpu-team |
| GPU, Graphics | graphics-team |
| Firmware, BIOS | firmware-team |
| Driver | driver-team |
| Kernel | kernel-team |

## Data Sources

| Source | API | What It Provides |
|--------|-----|------------------|
| **NVD** | `services.nvd.nist.gov` | CVE vulnerabilities with CVSS scores |
| **GitHub** | `api.github.com` | Issues from Intel/AMD/ARM repos |

### Default GitHub Repos
- `intel/linux-intel-lts` - Intel Linux LTS kernel
- `AMDESE/linux` - AMD Linux development
- `ARM-software/arm-trusted-firmware` - ARM firmware

## Database

SQLite database at `data/bug_tracker.db` with WAL mode for concurrency.

### Tables
| Table | Purpose |
|-------|---------|
| `bugs` | Main bug tracking with chip/component fields |
| `comments` | Bug comments |
| `history` | Audit trail (field changes) |
| `bug_relationships` | Bug links (duplicate, related) |
| `triage_results` | Triage agent outputs |

### Key Fields in `bugs` Table
- `id`, `external_id`, `source`, `title`, `description`
- `chip_family`, `chip_model`, `microarchitecture`, `component`
- `severity`, `priority`, `category`, `cwe_id`, `cvss_score`
- `status`, `resolution`, `assignee`, `team`, `triaged_at`

## Environment Variables

```bash
# Optional (increases API rate limits)
GITHUB_TOKEN=your-github-token
NVD_API_KEY=your-nvd-key

# Database (default: data/bug_tracker.db)
DATABASE_PATH=data/bug_tracker.db

# Logging
LOG_LEVEL=INFO
```

## Configuration Files

| File | Purpose |
|------|---------|
| `.env` | Environment variables (API keys) |
| `api/nvd/config.json` | NVD API settings |
| `api/github/config.json` | GitHub repos and mappings |
| `reference/chip_components.json` | Chip family keywords |
| `memory/teams.json` | Team routing configuration |

## Development

```bash
# Run tests
uv run pytest

# Format code
uv run ruff format .

# Type check
uv run mypy src/

# Run frontend
uv run streamlit run frontend/app.py

# Start MCP server
uv run python main.py server
```

## Troubleshooting

### Database Locked Error
The frontend uses context managers for database connections. If you see "database is locked":
1. Click "Clear Database" in sidebar
2. Or restart the Streamlit server: `Ctrl+C` then `uv run streamlit run frontend/app.py`

### No Bugs After Import
- Check if bugs already exist (shows as "duplicates")
- Use "Clear Database" to start fresh
- Or click "Triage Existing Untriaged Bugs Instead"

### AI Explanations Not Working
- The Explainer Agent now uses rule-based explanations (no API key needed)
- Check that bugs exist in the database: `uv run python main.py stats`

## Documentation

- `DEMONSTRATION.md` - Full system walkthrough with examples
- `Bug_Tracking_Demonstration.pdf` - PDF documentation
- `Bug_Tracking_System_Plan.pdf` - Original architecture plan
