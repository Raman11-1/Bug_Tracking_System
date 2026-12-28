"""Bug Tracking Dashboard - Interactive UI with Claude-powered backend."""

import streamlit as st
import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env
from dotenv import load_dotenv
load_dotenv(project_root / ".env")

# Force reload of API modules to pick up changes
import importlib

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.set_page_config(
    page_title="Bug Tracking System",
    page_icon="🐛",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .step-indicator {
        background: linear-gradient(90deg, #1E88E5, #42A5F5);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 1rem;
    }
    /* Boxes use translucent tints and inherit the text colour, so they stay
       readable in both Streamlit's light and dark themes. */
    .success-box, .info-box, .warning-box {
        color: inherit;
        padding: 1rem 1.25rem;
        border-radius: 6px;
        margin: 1rem 0;
    }
    .success-box { background: rgba(76, 175, 80, 0.12);  border-left: 4px solid #4CAF50; }
    .info-box    { background: rgba(30, 136, 229, 0.12); border-left: 4px solid #1E88E5; }
    .warning-box { background: rgba(255, 152, 0, 0.12);  border-left: 4px solid #FF9800; }
    .info-box h4, .success-box h4, .warning-box h4 { margin-top: 0; color: inherit; }
    .info-box li, .success-box li, .warning-box li { margin-bottom: 0.25rem; }
    .metric-card {
        background: rgba(128, 128, 128, 0.10);
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
    }
    /* Bug details view */
    .badge {
        display: inline-block;
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 0.35rem;
        border: 1px solid rgba(128, 128, 128, 0.35);
    }
    .sev-critical { background: rgba(211, 47, 47, 0.20);  color: #EF5350; border-color: #EF5350; }
    .sev-high     { background: rgba(245, 124, 0, 0.20);  color: #FF9800; border-color: #FF9800; }
    .sev-medium   { background: rgba(251, 192, 45, 0.20); color: #FBC02D; border-color: #FBC02D; }
    .sev-low, .sev-info { background: rgba(67, 160, 71, 0.20); color: #66BB6A; border-color: #66BB6A; }
    .reason {
        border-left: 3px solid rgba(30, 136, 229, 0.7);
        padding: 0.4rem 0.8rem;
        margin: 0.25rem 0 0.9rem 0;
        background: rgba(128, 128, 128, 0.08);
        border-radius: 0 6px 6px 0;
        font-size: 0.92rem;
    }
    .change { font-family: monospace; font-size: 0.9rem; }
    .value-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .value-card {
        background: rgba(128, 128, 128, 0.10);
        border-radius: 8px;
        padding: 0.6rem 0.8rem;
    }
    .value-label { font-size: 0.8rem; opacity: 0.7; }
    .value-text  { font-size: 1.15rem; font-weight: 600; overflow-wrap: anywhere; }
    .stButton > button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if "step" not in st.session_state:
    st.session_state.step = 1
if "imported_bugs" not in st.session_state:
    st.session_state.imported_bugs = []
if "triaged_bugs" not in st.session_state:
    st.session_state.triaged_bugs = []
if "explanations" not in st.session_state:
    st.session_state.explanations = []
if "import_results" not in st.session_state:
    st.session_state.import_results = None
if "triage_results" not in st.session_state:
    st.session_state.triage_results = None


async def import_bugs_from_source(source: str, limit: int) -> dict:
    """Import bugs using the data import skill with auto-offset."""
    from src.bug_tracker.database.connection import get_db_connection
    from src.bug_tracker.database.repositories import BugRepository

    results = {"fetched": 0, "created": 0, "duplicates": 0, "bugs": []}

    try:
        # First, calculate offset from existing bugs
        offset = 0
        async with get_db_connection() as db:
            bug_repo = BugRepository(db)
            existing_bugs = await bug_repo.list_bugs(limit=1000)
            if source == "nvd":
                offset = sum(1 for b in existing_bugs if b.source.value == "nvd")
            else:
                offset = sum(1 for b in existing_bugs if b.source.value == "github")

        # Fetch bugs from API with offset (outside of DB connection)
        bugs_to_process = []

        if source == "nvd":
            import api.nvd.client as nvd_module
            importlib.reload(nvd_module)
            client = nvd_module.NVDClient()
            async for bug in client.fetch_cves(keywords=["Intel", "AMD", "ARM"], limit=limit, offset=offset):
                bugs_to_process.append(bug)
                results["fetched"] += 1

        elif source == "github":
            import api.github.client as github_module
            importlib.reload(github_module)
            # Use GitHub token from environment if available
            github_token = os.environ.get("GITHUB_TOKEN")
            client = github_module.GitHubClient(token=github_token)
            async for bug in client.fetch_issues("intel", "linux-intel-lts", limit=limit, offset=offset):
                bugs_to_process.append(bug)
                results["fetched"] += 1

        # Now save to database with context manager
        async with get_db_connection() as db:
            bug_repo = BugRepository(db)

            for bug in bugs_to_process:
                try:
                    existing = await bug_repo.get_by_external_id(bug.external_id, bug.source.value)
                    if existing:
                        results["duplicates"] += 1
                        continue
                    await bug_repo.create(bug)
                    results["created"] += 1
                    results["bugs"].append(bug)
                except Exception as e:
                    # Log but continue
                    pass

    except Exception as e:
        results["error"] = str(e)

    return results


async def run_triage_on_bugs(bugs: list) -> list:
    """Run Claude-powered triage on bugs using the TriageAgent."""
    from scripts.agents.triage_agent import TriageAgent

    agent = TriageAgent()
    triage_results = []

    for bug in bugs:
        try:
            # First get triage result without applying
            result = await agent.triage_bug(bug, auto_apply=False)
            triage_results.append({
                "bug": bug,
                "triage": result,
                "success": True
            })

            # Then try to apply to database separately
            try:
                await agent._apply_triage(bug.id, result)
            except Exception as db_error:
                # Log but don't fail - we still have the result
                pass

        except Exception as e:
            triage_results.append({
                "bug": bug,
                "error": str(e),
                "success": False
            })

    return triage_results


async def get_ai_explanations(triaged_bugs: list) -> list:
    """Get AI explanations for bug classifications using BugExplainSkill (via MCP server logic)."""
    explanations = []

    try:
        # Use the same skill that MCP server uses
        sys.path.insert(0, str(project_root / ".claude" / "skills" / "bug-explain" / "Scripts"))
        from bug_explain import BugExplainSkill

        skill = BugExplainSkill()

        for item in triaged_bugs:
            if not item.get("success"):
                continue

            bug = item["bug"]

            try:
                # Use the skill's explain_bug method directly - returns dict
                exp = skill.explain_bug(bug)

                # Parse confidence strings to floats
                def parse_conf(conf_str):
                    if isinstance(conf_str, str):
                        return float(conf_str.rstrip('%')) / 100
                    return conf_str

                # Build explanation dict
                explanations.append({
                    "bug_id": bug.id,
                    "bug_title": bug.title,
                    "explanation": {
                        "summary": f"{exp['severity']['value']} severity {exp['chip_family']['value']} {exp['component']['value']} {exp['category']['value']} bug",
                        "overall_confidence": (
                            parse_conf(exp['severity']['confidence']) +
                            parse_conf(exp['chip_family']['confidence']) +
                            parse_conf(exp['component']['confidence']) +
                            parse_conf(exp['category']['confidence'])
                        ) / 4,
                        "severity": {
                            "value": exp['severity']['value'],
                            "confidence": parse_conf(exp['severity']['confidence']),
                            "evidence": exp['severity']['evidence'],
                            "reasoning": exp['severity']['reasoning']
                        },
                        "component": {
                            "value": exp['component']['value'],
                            "confidence": parse_conf(exp['component']['confidence']),
                            "evidence": exp['component']['evidence'],
                            "reasoning": exp['component']['reasoning']
                        },
                        "chip_family": {
                            "value": exp['chip_family']['value'],
                            "confidence": parse_conf(exp['chip_family']['confidence']),
                            "evidence": exp['chip_family']['evidence'],
                            "reasoning": exp['chip_family']['reasoning']
                        },
                        "category": {
                            "value": exp['category']['value'],
                            "confidence": parse_conf(exp['category']['confidence']),
                            "evidence": exp['category']['evidence'],
                            "reasoning": exp['category']['reasoning']
                        },
                        "is_security_bug": exp.get('is_security_bug', False),
                        "needs_review": exp.get('needs_review', False)
                    },
                    "success": True
                })
            except Exception as e:
                explanations.append({
                    "bug_id": bug.id,
                    "bug_title": bug.title,
                    "error": str(e),
                    "success": False
                })

    except ImportError as e:
        for item in triaged_bugs:
            if item.get("success"):
                explanations.append({
                    "bug_id": item["bug"].id,
                    "bug_title": item["bug"].title,
                    "error": f"BugExplainSkill import failed: {str(e)}",
                    "success": False
                })
    except Exception as e:
        for item in triaged_bugs:
            if item.get("success"):
                explanations.append({
                    "bug_id": item["bug"].id,
                    "bug_title": item["bug"].title,
                    "error": f"Error: {str(e)}",
                    "success": False
                })

    return explanations


async def get_database_stats() -> dict:
    """Get current database statistics."""
    try:
        from src.bug_tracker.database.connection import get_db_connection

        async with get_db_connection() as db:
            total = await db.fetchone("SELECT COUNT(*) as count FROM bugs")
            by_status = await db.fetchall("SELECT status, COUNT(*) as count FROM bugs GROUP BY status")
            by_severity = await db.fetchall("SELECT severity, COUNT(*) as count FROM bugs GROUP BY severity")
            by_chip = await db.fetchall("SELECT chip_family, COUNT(*) as count FROM bugs GROUP BY chip_family")
            by_source = await db.fetchall("SELECT source, COUNT(*) as count FROM bugs GROUP BY source")
            # Newest-added first. rowid grows with each insert; created_at can't be used
            # because for NVD bugs it holds the CVE's publish date (e.g. 2004), not import time.
            recent = await db.fetchall("SELECT * FROM bugs ORDER BY rowid DESC LIMIT 50")

            return {
                "total": total["count"] if total else 0,
                "by_status": {r["status"]: r["count"] for r in by_status},
                "by_severity": {r["severity"]: r["count"] for r in by_severity},
                "by_chip": {r["chip_family"]: r["count"] for r in by_chip if r["chip_family"]},
                "by_source": {r["source"]: r["count"] for r in by_source},
                "recent_bugs": recent
            }
    except Exception as e:
        return {"total": 0, "by_status": {}, "by_severity": {}, "by_chip": {}, "by_source": {}, "recent_bugs": [], "error": str(e)}


def render_sidebar():
    """Render sidebar with workflow steps."""
    with st.sidebar:
        st.markdown("## 🐛 Bug Tracker")
        st.markdown("---")

        st.markdown("### Workflow Steps")

        steps = [
            ("1️⃣", "Select Source", st.session_state.step >= 1),
            ("2️⃣", "Import Bugs", st.session_state.step >= 2),
            ("3️⃣", "Triage & Classify", st.session_state.step >= 3),
            ("4️⃣", "AI Explanations", st.session_state.step >= 4),
            ("5️⃣", "Dashboard", st.session_state.step >= 5),
        ]

        for emoji, name, completed in steps:
            if completed:
                st.markdown(f"✅ {emoji} **{name}**")
            else:
                st.markdown(f"⬜ {emoji} {name}")

        st.markdown("---")

        if st.button("🔄 Reset Workflow", width="stretch"):
            st.session_state.step = 1
            st.session_state.imported_bugs = []
            st.session_state.triaged_bugs = []
            st.session_state.explanations = []
            st.session_state.import_results = None
            st.session_state.triage_results = None
            st.rerun()

        if st.button("🗑️ Clear Database", width="stretch"):
            async def clear_db():
                from src.bug_tracker.database.connection import get_db_connection
                async with get_db_connection() as db:
                    await db.execute("DELETE FROM comments")
                    await db.execute("DELETE FROM history")
                    await db.execute("DELETE FROM triage_results")
                    await db.execute("DELETE FROM bugs")
                return True
            asyncio.run(clear_db())
            st.session_state.step = 1
            st.session_state.imported_bugs = []
            st.session_state.triaged_bugs = []
            st.session_state.explanations = []
            st.success("Database cleared!")
            st.rerun()

        if st.button("📊 Skip to Dashboard", width="stretch"):
            st.session_state.step = 5
            st.rerun()

        if st.button("➕ Add Bug", width="stretch", type="primary" if st.session_state.step == 7 else "secondary"):
            if st.session_state.step != 7:
                st.session_state.prev_step = st.session_state.step
            st.session_state.step = 7
            st.rerun()

        if st.button("🔎 Bug Details", width="stretch", type="primary" if st.session_state.step == 6 else "secondary"):
            open_bug_details()
            st.rerun()

        st.markdown("---")
        st.markdown("### Backend Services")
        st.markdown("""
        - 🧠 **Triage Agent** - rule-based classification
        - 🗄️ **SQLite** - bugs, history, triage results
        - 📡 **APIs** - NVD & GitHub
        - 🔧 **MCP Server** - for Claude Code
        """)


def render_step_1():
    """Step 1: Select data source."""
    st.markdown('<p class="step-indicator">Step 1 of 5</p>', unsafe_allow_html=True)
    st.markdown("## 📥 Select Data Source")

    st.markdown("""
    Choose where to import bug data from. Each source provides different types of bugs:
    """)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🔒 NVD (CVE Database)")
        st.markdown("""
        **National Vulnerability Database**
        - Security vulnerabilities (CVEs)
        - CVSS severity scores
        - Chip-related security issues
        - Intel, AMD, ARM vulnerabilities
        """)
        if st.button("Select NVD", key="select_nvd", width="stretch", type="primary"):
            st.session_state.selected_source = "nvd"
            st.session_state.step = 2
            st.rerun()

    with col2:
        st.markdown("### 🐙 GitHub Issues")
        st.markdown("""
        **Intel Linux Repository**
        - Kernel bugs and issues
        - Driver problems
        - Hardware compatibility
        - Community-reported bugs
        """)
        if st.button("Select GitHub", key="select_github", width="stretch", type="primary"):
            st.session_state.selected_source = "github"
            st.session_state.step = 2
            st.rerun()


def render_step_2():
    """Step 2: Import bugs."""
    st.markdown('<p class="step-indicator">Step 2 of 5</p>', unsafe_allow_html=True)

    source = st.session_state.get("selected_source", "nvd")
    source_name = "NVD (CVE Database)" if source == "nvd" else "GitHub Issues"

    st.markdown(f"## 📥 Import from {source_name}")

    col1, col2 = st.columns([2, 1])

    with col1:
        bug_count = st.slider(
            "Number of bugs to import:",
            min_value=1,
            max_value=20,
            value=5,
            help="Select how many bugs to fetch from the API"
        )

        st.markdown(f"""
        <div class="info-box">
        <strong>What happens when you import:</strong>
        <ol>
        <li>Fetches {bug_count} bugs from {source_name} API</li>
        <li>Stores raw bug data in SQLite database</li>
        <li>Checks for duplicates (skips existing bugs)</li>
        <li>Prepares bugs for AI-powered triage</li>
        </ol>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("### Selected Source")
        if source == "nvd":
            st.info("🔒 NVD CVE Database")
        else:
            st.info("🐙 GitHub: intel/linux-intel-lts")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if st.button("⬅️ Back", width="stretch"):
            st.session_state.step = 1
            st.rerun()

    with col2:
        if st.button(f"🚀 Import {bug_count} Bugs", width="stretch", type="primary"):
            with st.spinner(f"Importing bugs from {source_name}..."):
                results = asyncio.run(import_bugs_from_source(source, bug_count))
                st.session_state.import_results = results
                st.session_state.imported_bugs = results.get("bugs", [])

                if results.get("error"):
                    st.error(f"Error: {results['error']}")
                elif results.get("created", 0) > 0 or results.get("bugs"):
                    st.session_state.step = 3
                    st.rerun()
                else:
                    st.warning("No new bugs to import (all duplicates)")

    with col3:
        pass

    if st.session_state.import_results:
        results = st.session_state.import_results
        st.markdown("### Import Results")
        col1, col2, col3 = st.columns(3)
        col1.metric("Fetched", results.get("fetched", 0))
        col2.metric("Created", results.get("created", 0))
        col3.metric("Duplicates", results.get("duplicates", 0))

        # If all duplicates, offer to triage pending bugs instead
        if results.get("duplicates", 0) > 0 and results.get("created", 0) == 0:
            st.markdown("---")
            if st.button("🔍 Triage Existing Untriaged Bugs Instead", width="stretch", type="primary"):
                async def load_untriaged():
                    from src.bug_tracker.database.connection import get_db_connection
                    from src.bug_tracker.database.repositories import BugRepository
                    async with get_db_connection() as db:
                        repo = BugRepository(db)
                        return await repo.get_untriaged(limit=10)
                bugs = asyncio.run(load_untriaged())
                if bugs:
                    st.session_state.imported_bugs = bugs
                    st.session_state.step = 3
                    st.rerun()
                else:
                    st.info("No untriaged bugs in database. Try clearing database and importing fresh.")


def render_step_3():
    """Step 3: Triage and classify bugs."""
    st.markdown('<p class="step-indicator">Step 3 of 5</p>', unsafe_allow_html=True)
    st.markdown("## 🔍 Triage & Classify Bugs")

    bugs = st.session_state.imported_bugs

    if not bugs:
        st.warning("No bugs to triage. Please import bugs first.")
        if st.button("⬅️ Back to Import"):
            st.session_state.step = 2
            st.rerun()
        return

    st.markdown(f"""
    <div class="info-box">
    <strong>Claude AI Triage Process:</strong>
    <ul>
    <li>🎯 <strong>Severity Analysis</strong> - Determines Critical/High/Medium/Low based on CVSS + context</li>
    <li>🔧 <strong>Component Detection</strong> - Identifies CPU/GPU/Firmware/Driver affected</li>
    <li>💻 <strong>Chip Family</strong> - Maps to Intel/AMD/ARM/NVIDIA/Qualcomm</li>
    <li>📁 <strong>Category</strong> - Security/Stability/Performance/Compatibility</li>
    <li>👥 <strong>Team Routing</strong> - Suggests appropriate engineering team</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"### {len(bugs)} Bugs Ready for Triage")

    bug_df = pd.DataFrame([{
        "Bug ID": b.id,
        "External ID": b.external_id or "-",
        "Title": b.title[:50] + "..." if len(b.title) > 50 else b.title,
        "Source": b.source.value if hasattr(b.source, 'value') else str(b.source),
        "CVSS": b.cvss_score or "N/A"
    } for b in bugs])

    st.dataframe(bug_df, width="stretch", hide_index=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if st.button("⬅️ Back", width="stretch"):
            st.session_state.step = 2
            st.rerun()

    with col2:
        if st.button("🤖 Run AI Triage", width="stretch", type="primary"):
            with st.spinner("Running Claude-powered triage on all bugs..."):
                progress = st.progress(0)
                status = st.empty()

                triage_results = asyncio.run(run_triage_on_bugs(bugs))
                st.session_state.triaged_bugs = triage_results

                progress.progress(100)
                status.success(f"Triaged {len(triage_results)} bugs!")

                st.session_state.step = 4
                st.rerun()

    with col3:
        pass


def render_step_4():
    """Step 4: AI Explanations."""
    st.markdown('<p class="step-indicator">Step 4 of 5</p>', unsafe_allow_html=True)
    st.markdown("## 🧠 AI-Powered Explanations")

    triaged = st.session_state.triaged_bugs

    if not triaged:
        st.warning("No triaged bugs. Please run triage first.")
        if st.button("⬅️ Back to Triage"):
            st.session_state.step = 3
            st.rerun()
        return

    st.markdown(f"""
    <div class="info-box">
    <strong>Explainer Agent (Claude AI):</strong>
    <p>The Explainer Agent uses Claude to analyze each bug and explain WHY it was classified the way it was. This provides:</p>
    <ul>
    <li>📝 Evidence extracted from bug description</li>
    <li>📏 Rules that were applied</li>
    <li>🎯 Confidence scores for each decision</li>
    <li>🔄 Alternative classifications considered</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"### {len(triaged)} Triaged Bugs")

    results_df = pd.DataFrame([{
        "Bug ID": item["bug"].id,
        "External ID": item["bug"].external_id or "-",
        "Bug": item["bug"].title[:40] + "..." if len(item["bug"].title) > 40 else item["bug"].title,
        "Severity": item["triage"].suggested_severity.value if item.get("success") else "Error",
        "Component": item["triage"].suggested_component.value if item.get("success") else "Error",
        "Chip": item["triage"].suggested_chip_family.value if item.get("success") and item["triage"].suggested_chip_family else "Unknown",
        "Team": item["triage"].suggested_team if item.get("success") else "N/A"
    } for item in triaged])

    st.dataframe(results_df, width="stretch", hide_index=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if st.button("⬅️ Back", width="stretch"):
            st.session_state.step = 3
            st.rerun()

    with col2:
        if st.button("💡 Generate AI Explanations", width="stretch", type="primary"):
            with st.spinner("Claude is analyzing classifications..."):
                explanations = asyncio.run(get_ai_explanations(triaged))
                st.session_state.explanations = explanations
                st.session_state.step = 5
                st.rerun()

    with col3:
        if st.button("Skip ➡️", width="stretch"):
            st.session_state.step = 5
            st.rerun()


def render_step_5():
    """Step 5: Final Dashboard."""
    st.markdown('<p class="step-indicator">Step 5 of 5 - Dashboard</p>', unsafe_allow_html=True)
    st.markdown("## 📊 Bug Tracking Dashboard")

    stats = asyncio.run(get_database_stats())

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Bugs", stats["total"])
    with col2:
        triaged_count = stats["by_status"].get("triaged", 0)
        st.metric("Triaged", triaged_count)
    with col3:
        new_count = stats["by_status"].get("new", 0)
        st.metric("New (Pending)", new_count)
    with col4:
        critical = stats["by_severity"].get("critical", 0) + stats["by_severity"].get("high", 0)
        st.metric("Critical/High", critical)

    st.markdown("---")

    # Charts
    if stats["total"] > 0:
        col1, col2, col3 = st.columns(3)

        with col1:
            if stats["by_severity"]:
                fig = px.pie(
                    values=list(stats["by_severity"].values()),
                    names=list(stats["by_severity"].keys()),
                    title="By Severity",
                    color_discrete_map={
                        "critical": "#F44336",
                        "high": "#FF5722",
                        "medium": "#FF9800",
                        "low": "#4CAF50",
                        "info": "#2196F3"
                    }
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, width="stretch")

        with col2:
            if stats["by_chip"]:
                fig = px.bar(
                    x=list(stats["by_chip"].keys()),
                    y=list(stats["by_chip"].values()),
                    title="By Chip Family",
                    color=list(stats["by_chip"].keys())
                )
                fig.update_layout(height=300, showlegend=False)
                st.plotly_chart(fig, width="stretch")

        with col3:
            if stats["by_source"]:
                fig = px.pie(
                    values=list(stats["by_source"].values()),
                    names=list(stats["by_source"].keys()),
                    title="By Source"
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, width="stretch")

        st.markdown("---")

        # AI Explanations Section
        if st.session_state.explanations:
            st.markdown("### 🧠 AI Classification Explanations")

            for exp in st.session_state.explanations:
                if exp.get("success") and exp.get("explanation"):
                    explanation = exp["explanation"]
                    with st.expander(f"📋 {exp['bug_title'][:60]}  ·  Bug ID {exp['bug_id']}", expanded=False):
                        # Handle both dict and object access
                        summary = explanation.get("summary", "") if isinstance(explanation, dict) else explanation.summary
                        confidence = explanation.get("overall_confidence", 0) if isinstance(explanation, dict) else explanation.overall_confidence

                        st.markdown(f"**Summary:** {summary}")
                        st.markdown(f"**Overall Confidence:** {confidence:.0%}")

                        col1, col2 = st.columns(2)

                        # Get severity data
                        sev = explanation.get("severity", {}) if isinstance(explanation, dict) else explanation.severity
                        sev_value = sev.get("value", "") if isinstance(sev, dict) else sev.value
                        sev_conf = sev.get("confidence", 0) if isinstance(sev, dict) else sev.confidence
                        sev_evidence = sev.get("evidence", []) if isinstance(sev, dict) else sev.evidence
                        sev_reasoning = sev.get("reasoning", "") if isinstance(sev, dict) else sev.reasoning

                        with col1:
                            st.markdown("**Severity Analysis:**")
                            st.markdown(f"- Value: `{sev_value}`")
                            st.markdown(f"- Confidence: {sev_conf:.0%}" if isinstance(sev_conf, float) else f"- Confidence: {sev_conf}")
                            st.markdown(f"- Evidence: {', '.join(sev_evidence[:3]) if sev_evidence else 'N/A'}")
                            st.markdown(f"- Reasoning: {sev_reasoning}")

                        # Get component data
                        comp = explanation.get("component", {}) if isinstance(explanation, dict) else explanation.component
                        comp_value = comp.get("value", "") if isinstance(comp, dict) else comp.value
                        comp_conf = comp.get("confidence", 0) if isinstance(comp, dict) else comp.confidence
                        comp_reasoning = comp.get("reasoning", "") if isinstance(comp, dict) else comp.reasoning

                        with col2:
                            st.markdown("**Component Analysis:**")
                            st.markdown(f"- Value: `{comp_value}`")
                            st.markdown(f"- Confidence: {comp_conf:.0%}" if isinstance(comp_conf, float) else f"- Confidence: {comp_conf}")
                            st.markdown(f"- Reasoning: {comp_reasoning}")

                        # Get chip family data
                        chip = explanation.get("chip_family", {}) if isinstance(explanation, dict) else explanation.chip_family
                        chip_value = chip.get("value", "") if isinstance(chip, dict) else chip.value
                        chip_reasoning = chip.get("reasoning", "") if isinstance(chip, dict) else chip.reasoning

                        st.markdown("**Chip Family:**")
                        st.markdown(f"- Value: `{chip_value}`")
                        st.markdown(f"- Reasoning: {chip_reasoning}")
                elif not exp.get("success"):
                    with st.expander(f"⚠️ {exp['bug_title'][:60]}  ·  Bug ID {exp['bug_id']}", expanded=False):
                        st.warning(f"Could not generate explanation: {exp.get('error', 'Unknown error')}")

        st.markdown("---")

        # Recent bugs table
        st.markdown("### 📋 Recent Bugs")

        if stats["recent_bugs"]:
            df = pd.DataFrame(stats["recent_bugs"])
            display_cols = ["id", "external_id", "title", "severity", "chip_family", "component", "status", "team", "triaged_at"]
            available_cols = [c for c in display_cols if c in df.columns]
            table = df[available_cols].rename(columns={"id": "bug_id"})
            st.caption("Click a row to open the bug's details, history and triage reasoning.")
            event = st.dataframe(
                table, width="stretch", hide_index=True,
                on_select="rerun", selection_mode="single-row", key="recent_bugs_table",
            )
            if event and event.selection.rows:
                open_bug_details(df.iloc[event.selection.rows[0]]["id"])
                st.rerun()

    else:
        st.info("No bugs in database yet. Start by importing some bugs!")
        if st.button("🚀 Start Import Workflow", width="stretch", type="primary"):
            st.session_state.step = 1
            st.rerun()

    st.markdown("---")

    # Action buttons
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("📥 Import More Bugs", width="stretch"):
            st.session_state.step = 1
            st.rerun()

    with col2:
        if st.button("🔍 Triage Pending Bugs", width="stretch"):
            # Load untriaged bugs from database as Bug objects
            async def load_untriaged():
                from src.bug_tracker.database.connection import get_db_connection
                from src.bug_tracker.database.repositories import BugRepository
                async with get_db_connection() as db:
                    repo = BugRepository(db)
                    return await repo.get_untriaged(limit=10)

            bugs = asyncio.run(load_untriaged())
            if bugs:
                st.session_state.imported_bugs = bugs
                st.session_state.step = 3
                st.rerun()
            else:
                st.info("No untriaged bugs found!")

    with col3:
        if st.button("🔄 Refresh Dashboard", width="stretch"):
            st.rerun()


def open_bug_details(bug_id: str | None = None):
    """Switch to the Bug Details view, remembering where we came from for the Back button."""
    if st.session_state.step != 6:
        st.session_state.prev_step = st.session_state.step
    if bug_id:
        st.session_state.detail_bug_id = bug_id
    st.session_state.step = 6
    st.rerun()


def leave_bug_details(step: int):
    """Return from Bug Details. Clears the clicked row in Recent Bugs, otherwise the
    still-selected row would send the user straight back here."""
    st.session_state.pop("recent_bugs_table", None)
    st.session_state.step = step
    st.rerun()


async def load_bug_list() -> list[dict]:
    """All bugs for the picker, newest-added first."""
    from src.bug_tracker.database.connection import get_db_connection
    async with get_db_connection() as db:
        return await db.fetchall(
            "SELECT id, external_id, title, status, severity, team, source "
            "FROM bugs ORDER BY rowid DESC"
        )


async def load_bug_details(bug_id: str) -> dict:
    """One bug with everything recorded about it."""
    from src.bug_tracker.database.connection import get_db_connection
    async with get_db_connection() as db:
        return {
            "bug": await db.fetchone("SELECT * FROM bugs WHERE id = ?", (bug_id,)),
            "history": await db.fetchall(
                "SELECT * FROM history WHERE bug_id = ? ORDER BY changed_at, rowid", (bug_id,)),
            "triage": await db.fetchone(
                "SELECT * FROM triage_results WHERE bug_id = ? ORDER BY triaged_at DESC", (bug_id,)),
            "comments": await db.fetchall(
                "SELECT * FROM comments WHERE bug_id = ? ORDER BY created_at", (bug_id,)),
        }


REASON_FIELDS = ["SEVERITY", "PRIORITY", "COMPONENT", "CHIP_FAMILY", "CATEGORY", "TEAM", "STATUS"]


def parse_reasoning(text: str) -> dict[str, str]:
    """Split triage reasoning ('SEVERITY: ...' one per line) into {field: reason}."""
    out = {}
    for line in (text or "").splitlines():
        head, _, rest = line.partition(": ")
        if head in REASON_FIELDS and rest:
            out[head] = rest
    return out


def _fmt_time(value) -> str:
    if not value:
        return "—"
    return str(value).replace("T", " ")[:19]


def render_bug_details():
    """Bug Details: pick any bug and see its values, triage reasoning, change history and comments."""
    import html
    import json

    back_col, dash_col, _ = st.columns([1, 1, 3])
    with back_col:
        prev = st.session_state.get("prev_step", 5)
        if st.button("⬅️ Back", width="stretch", key="details_back"):
            leave_bug_details(prev)
    with dash_col:
        if prev != 5 and st.button("📊 Dashboard", width="stretch", key="details_dashboard"):
            leave_bug_details(5)

    st.markdown('<p class="step-indicator">🔎 Bug Details</p>', unsafe_allow_html=True)

    bugs = asyncio.run(load_bug_list())
    if not bugs:
        st.info("No bugs in the database yet. Import some from Step 1.")
        return

    # --- picker -----------------------------------------------------------
    col_search, col_status = st.columns([3, 1])
    with col_search:
        query = st.text_input("Search", placeholder="Bug ID, CVE ID, GitHub issue or words in the title",
                              key="detail_search").strip().lower()
    with col_status:
        status_filter = st.selectbox("Status", ["all", "new", "triaged", "in_progress", "resolved", "closed"],
                                     key="detail_status")

    shown = [
        b for b in bugs
        if (status_filter == "all" or b["status"] == status_filter)
        and (not query or query in b["id"].lower()
             or query in (b["external_id"] or "").lower() or query in (b["title"] or "").lower())
    ]
    if not shown:
        st.warning("No bug matches that search.")
        return

    ids = [b["id"] for b in shown]
    labels = {
        b["id"]: f'{b["external_id"] or b["id"][:8]}  ·  {b["status"]}  ·  {b["severity"]}'
                 f'{"  ·  " + b["team"] if b["team"] else ""}'
        for b in shown
    }
    wanted = st.session_state.get("detail_bug_id")
    index = ids.index(wanted) if wanted in ids else 0
    bug_id = st.selectbox(f"Bug ({len(shown)} of {len(bugs)}, newest first)", ids, index=index,
                          format_func=lambda i: labels[i], key="detail_picker")
    st.session_state.detail_bug_id = bug_id

    d = asyncio.run(load_bug_details(bug_id))
    bug = d["bug"]
    if not bug:
        st.error("That bug no longer exists.")
        return

    # --- header -----------------------------------------------------------
    esc = lambda v: html.escape(str(v)) if v is not None else "—"
    sev = (bug["severity"] or "medium").lower()
    meta = {}
    try:
        meta = json.loads(bug["metadata"]) if bug["metadata"] else {}
    except (TypeError, ValueError):
        pass
    link = meta.get("nvd_url") or meta.get("github_url")

    st.markdown(f"### {esc(bug['external_id'] or bug['title'])}")
    if bug["title"] and bug["title"] != bug["external_id"]:
        st.markdown(f"**{esc(bug['title'])}**")
    st.markdown(
        f'<span class="badge sev-{esc(sev)}">{esc(sev.upper())}</span>'
        f'<span class="badge">{esc((bug["priority"] or "").upper())}</span>'
        f'<span class="badge">status: {esc(bug["status"])}</span>'
        f'<span class="badge">source: {esc(bug["source"])}</span>',
        unsafe_allow_html=True,
    )
    if link:
        st.markdown(f"[Open original ↗]({link})")

    st.markdown("**Bug ID**: the same value is the `bug_id` in the history, comments and "
                "triage_results tables. Copy it with the button on the right.")
    st.code(bug["id"], language=None)

    with st.expander("Description", expanded=True):
        st.write(bug["description"] or "_No description._")

    # --- current values ---------------------------------------------------
    st.markdown("#### Current values")
    values = [
        ("Component", (bug["component"] or "—").upper()),
        ("Chip family", bug["chip_family"] or "—"),
        ("Category", (bug["category"] or "—").upper()),
        ("Team", bug["team"] or "unassigned"),
        ("CVSS", bug["cvss_score"] if bug["cvss_score"] is not None else "—"),
        ("CWE", bug["cwe_id"] or "—"),
        ("Published", _fmt_time(bug["created_at"])[:10]),
        ("Triaged", _fmt_time(bug["triaged_at"])[:16]),
    ]
    st.markdown(
        '<div class="value-grid">' + "".join(
            f'<div class="value-card"><div class="value-label">{esc(k)}</div>'
            f'<div class="value-text">{esc(v)}</div></div>' for k, v in values
        ) + "</div>",
        unsafe_allow_html=True,
    )

    tab_triage, tab_history, tab_comments = st.tabs([
        "🧠 Triage reasoning",
        f"📜 Change history ({len(d['history'])})",
        f"💬 Comments ({len(d['comments'])})",
    ])

    # --- triage reasoning -------------------------------------------------
    with tab_triage:
        t = d["triage"]
        if not t:
            st.info("This bug has not been triaged yet. Use **Triage Pending Bugs** on the dashboard.")
        else:
            applied = bool(t["auto_applied"])
            st.caption(f'Triage result ID: {t["id"]}  ·  triaged {_fmt_time(t["triaged_at"])}')
            k1, k2, k3 = st.columns(3)
            k1.metric("Overall confidence", f'{(t["confidence_score"] or 0):.0%}')
            k2.metric("Applied to bug", "Yes" if applied else "No — needs review")
            k3.metric("Suggested team", t["suggested_team"] or "—")
            if not applied:
                st.warning("Confidence was below the 70% threshold, so these are suggestions only. "
                           "The bug's values above were not changed by triage.")
            reasons = parse_reasoning(t["reasoning"])
            if reasons:
                for field in REASON_FIELDS:
                    if field in reasons:
                        st.markdown(f"**{field.replace('_', ' ').title()}**")
                        st.markdown(f'<div class="reason">{esc(reasons[field])}</div>', unsafe_allow_html=True)
            else:  # triaged before reasons were itemised
                st.code(t["reasoning"] or "No reasoning recorded.", language=None)

    # --- history ----------------------------------------------------------
    with tab_history:
        if not d["history"]:
            st.info("No field has changed since import.")
        else:
            st.caption("Only fields whose value changed get a row here. "
                       "Values that triage confirmed unchanged are explained in the Triage reasoning tab.")
            for h in d["history"]:
                st.markdown(
                    f'<div class="change"><b>{esc(h["field_name"])}</b>: '
                    f'{esc(h["old_value"] or "(empty)")} → <b>{esc(h["new_value"] or "(empty)")}</b>'
                    f' &nbsp;·&nbsp; {esc(h["changed_by"])} &nbsp;·&nbsp; {esc(_fmt_time(h["changed_at"]))}</div>',
                    unsafe_allow_html=True,
                )
                reason = h["change_reason"] or "No reason was recorded for this change."
                st.markdown(f'<div class="reason">{esc(reason)}</div>', unsafe_allow_html=True)

    # --- comments ---------------------------------------------------------
    with tab_comments:
        if not d["comments"]:
            st.info("No comments.")
        for cmt in d["comments"]:
            with st.container(border=True):
                st.markdown(f'**{esc(cmt["author"])}** · {esc(cmt["comment_type"])} · {esc(_fmt_time(cmt["created_at"]))}',
                            unsafe_allow_html=True)
                st.text(cmt["content"])


AUTO = "Auto (let triage decide)"


async def create_manual_bug(form: dict) -> dict:
    """Save a bug entered in the Add Bug form, triage it, then apply any values the user chose.

    Returns {"bug_id", "applied", "confidence", "overrides", "error"}.
    """
    from src.bug_tracker.database.connection import get_db_connection
    from src.bug_tracker.database.repositories import BugRepository
    from src.bug_tracker.domain.entities import Bug
    from src.bug_tracker.domain.enums import DataSource
    from scripts.agents.triage_agent import TriageAgent

    async with get_db_connection() as db:
        repo = BugRepository(db)
        if form["external_id"] and await repo.get_by_external_id(form["external_id"], DataSource.MANUAL.value):
            return {"error": f'A manual bug with reference {form["external_id"]} already exists.'}
        bug = Bug(
            title=form["title"],
            description=form["description"],
            source=DataSource.MANUAL,
            external_id=form["external_id"] or None,
            cvss_score=form["cvss"],
            cwe_id=form["cwe"] or None,
            assignee=form["assignee"] or None,
            tags=form["tags"],
            metadata={"created_via": "web_form", "reported_by": form["reporter"] or "anonymous"},
        )
        await repo.create(bug)

    out = {"bug_id": bug.id, "applied": False, "confidence": None, "overrides": {}, "error": None}

    if form["run_triage"]:
        agent = TriageAgent()
        result = await agent.triage_bug(bug, auto_apply=False)
        out["confidence"] = result.confidence_score
        if result.confidence_score >= agent.AUTO_APPLY_THRESHOLD:
            await agent._apply_triage(bug.id, result)
            out["applied"] = True
        else:
            await agent.record_not_applied(bug.id, result)
        suggested = {
            "severity": result.suggested_severity.value,
            "component": result.suggested_component.value,
            "chip_family": result.suggested_chip_family.value if result.suggested_chip_family else None,
            "category": result.suggested_category.value,
            "team": result.suggested_team,
        }
    else:
        suggested = {}

    # Values the user picked win over triage; history records who set them and what triage said.
    overrides = {k: v for k, v in form["manual"].items() if v is not None}
    if overrides:
        if "severity" in overrides:
            sev_to_pri = {"critical": "p0", "high": "p1", "medium": "p2", "low": "p3", "info": "p4"}
            overrides["priority"] = sev_to_pri[overrides["severity"]]
        reporter = form["reporter"] or "web form user"
        reasons = {}
        for field, value in overrides.items():
            if field == "priority":
                reasons[field] = f"Follows the severity chosen manually ({overrides['severity'].upper()})."
            elif field in suggested:
                reasons[field] = (f"Set manually by {reporter} in the Add Bug form. "
                                  f"Triage had suggested: {suggested[field] or '(none)'}.")
            else:
                reasons[field] = f"Set manually by {reporter} in the Add Bug form."
        async with get_db_connection() as db:
            await BugRepository(db).update(bug.id, dict(overrides), changed_by=f"web_form:{reporter}",
                                           reasons=reasons)
        out["overrides"] = overrides
    return out


def render_add_bug():
    """Form to enter a bug by hand, then triage it like an imported one."""
    from src.bug_tracker.domain.enums import Severity, Component, ChipFamily, BugCategory

    prev = st.session_state.get("prev_step", 5)
    back_col, _ = st.columns([1, 4])
    with back_col:
        if st.button("⬅️ Back", width="stretch", key="add_back"):
            st.session_state.step = prev if prev != 7 else 5
            st.rerun()

    st.markdown('<p class="step-indicator">➕ Add a Bug Manually</p>', unsafe_allow_html=True)

    done = st.session_state.get("added_bug")
    if done:
        st.success(f'Bug saved. Bug ID: {done["bug_id"]}')
        if done["confidence"] is not None:
            if done["applied"]:
                st.info(f'Triage applied (confidence {done["confidence"]:.0%}). '
                        "Every decision and its reason is on the Bug Details page.")
            else:
                st.warning(f'Triage confidence {done["confidence"]:.0%} is below 70%, so the bug stays NEW '
                           "and triage only saved suggestions. Add more detail to the description "
                           "(chip, component, symptoms) for a confident triage.")
        if done["overrides"]:
            st.caption("Values you set manually: " + ", ".join(f"{k} = {v}" for k, v in done["overrides"].items()))
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🔎 Open in Bug Details", width="stretch", type="primary", key="add_open"):
                st.session_state.added_bug = None
                open_bug_details(done["bug_id"])
        with c2:
            if st.button("➕ Add another bug", width="stretch", key="add_another"):
                st.session_state.added_bug = None
                st.rerun()
        return

    st.markdown("""
    <div class="info-box">
    Describe the bug. Triage then classifies it with the same rules as imported bugs and records
    a reason for every decision. Leave the classification fields on <b>Auto</b> to let triage decide,
    or pick a value to override it.
    </div>
    """, unsafe_allow_html=True)

    def options(enum_cls):
        return [AUTO] + [e.value for e in enum_cls]

    with st.form("add_bug_form", clear_on_submit=False):
        title = st.text_input("Title *", placeholder="e.g. Xeon server hangs after microcode update")
        description = st.text_area(
            "Description", height=140,
            placeholder="What happens, on which chip/driver/firmware, how to reproduce, impact...")
        c1, c2, c3 = st.columns(3)
        with c1:
            external_id = st.text_input("Reference (optional)", placeholder="e.g. TICKET-123 or CVE-2025-1234")
        with c2:
            cvss_text = st.text_input("CVSS score (optional)", placeholder="0.0 – 10.0")
        with c3:
            cwe = st.text_input("CWE (optional)", placeholder="e.g. CWE-787")
        c4, c5, c6 = st.columns(3)
        with c4:
            reporter = st.text_input("Reported by", placeholder="your name")
        with c5:
            assignee = st.text_input("Assignee (optional)")
        with c6:
            tags_text = st.text_input("Tags (comma separated)")

        st.markdown("**Classification**")
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            severity = st.selectbox("Severity", options(Severity))
        with k2:
            component = st.selectbox("Component", options(Component))
        with k3:
            chip = st.selectbox("Chip family", options(ChipFamily))
        with k4:
            category = st.selectbox("Category", options(BugCategory))
        run_triage = st.checkbox("Run triage now", value=True,
                                 help="Classify the bug and record the reason for every field.")
        submitted = st.form_submit_button("💾 Save bug", type="primary", width="stretch")

    if not submitted:
        return

    errors = []
    if not title.strip():
        errors.append("Title is required.")
    cvss = None
    if cvss_text.strip():
        try:
            cvss = float(cvss_text)
            if not 0.0 <= cvss <= 10.0:
                errors.append("CVSS must be between 0.0 and 10.0.")
        except ValueError:
            errors.append("CVSS must be a number, e.g. 7.5.")
    cwe = cwe.strip().upper()
    if cwe and not cwe.startswith("CWE-"):
        cwe = f"CWE-{cwe}"
    if errors:
        for e in errors:
            st.error(e)
        return

    form = {
        "title": title.strip(),
        "description": description.strip(),
        "external_id": external_id.strip(),
        "cvss": cvss,
        "cwe": cwe,
        "reporter": reporter.strip(),
        "assignee": assignee.strip(),
        "tags": [t.strip() for t in tags_text.split(",") if t.strip()],
        "run_triage": run_triage,
        "manual": {
            "severity": None if severity == AUTO else severity,
            "component": None if component == AUTO else component,
            "chip_family": None if chip == AUTO else chip,
            "category": None if category == AUTO else category,
        },
    }
    with st.spinner("Saving and triaging..."):
        result = asyncio.run(create_manual_bug(form))
    if result.get("error"):
        st.error(result["error"])
        return
    st.session_state.added_bug = result
    st.rerun()


def main():
    """Main application entry point."""
    st.markdown('<p class="main-header">🐛 Bug Tracking System</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; opacity: 0.7;">Import from NVD &amp; GitHub · rule-based triage · an explanation for every decision</p>', unsafe_allow_html=True)

    render_sidebar()

    # Route to current step
    if st.session_state.step == 1:
        render_step_1()
    elif st.session_state.step == 2:
        render_step_2()
    elif st.session_state.step == 3:
        render_step_3()
    elif st.session_state.step == 4:
        render_step_4()
    elif st.session_state.step == 6:
        render_bug_details()
    elif st.session_state.step == 7:
        render_add_bug()
    else:
        render_step_5()


if __name__ == "__main__":
    main()
