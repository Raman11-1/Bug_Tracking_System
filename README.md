# Bug Tracking System

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://raman-bug-tracker.streamlit.app)

A semiconductor-focused bug tracking system with MCP (Model Context Protocol) integration for Claude Code.

**Live app:** https://raman-bug-tracker.streamlit.app

> The live app keeps its data in a SQLite file on Streamlit Cloud. It is separate from a local
> run's `data/bug_tracker.db`, and it is reset whenever the app restarts or redeploys.

## Features

- **MCP Server Integration** - Native Claude Code integration via MCP tools
- **Multi-source Data Import** - Import from NVD (CVE vulnerabilities) and GitHub Issues
- **Rule-based Triage** - Keyword and CVSS classification and team routing, with a recorded reason for every decision
- **Web Dashboard** - Streamlit app: import, triage, add bugs manually, and a Bug Details view with change history
- **Semiconductor Focus** - Chip family detection (Intel, AMD, ARM, NVIDIA)
- **Custom Skills** - `/bug-triage`, `/data-import`, `/bug-report`

## Quick Start

```bash
# Install dependencies
uv sync

# Initialize database
uv run python main.py init

# Import sample data from NVD
uv run python main.py import-data nvd --limit=50

# View statistics
uv run python main.py stats

# Run triage
uv run python main.py triage --auto
```

## Project Structure

```
├── mcp/                    # MCP Server
├── src/bug_tracker/        # Core source code
├── api/                    # External API clients (GitHub, NVD)
├── agents/                 # Agent definitions (MD files)
├── skills/                 # Skill implementations
├── reference/              # Reference data
├── memory/                 # Agent memory
└── data/                   # SQLite database
```

## Skills

| Skill | Usage | Description |
|-------|-------|-------------|
| `/bug-triage` | `/bug-triage --auto` | Triage bugs interactively or automatically |
| `/data-import` | `/data-import nvd --limit=100` | Import from external sources |
| `/bug-report` | `/bug-report summary` | Generate reports and analytics |
| `/bug-explain` | `/bug-explain --bug-id=<id>` | Explain why bugs were classified |

## MCP Tools

- **CRUD**: `create_bug`, `get_bug`, `update_bug`, `delete_bug`
- **Workflow**: `transition_bug`, `assign_bug`, `add_comment`
- **Query**: `list_bugs`, `search_bugs`, `get_security_bugs`
- **Analytics**: `get_bug_stats`

## Data Sources

- **NVD** - National Vulnerability Database (CVE/CVSS data)
- **GitHub Issues** - Open source project bugs (Intel, AMD, ARM repos)

## Requirements

- Python 3.11+
- uv package manager

## License

MIT
