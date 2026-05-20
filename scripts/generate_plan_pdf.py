"""Generate PDF from Bug Tracking System Implementation Plan."""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from pathlib import Path


def create_pdf():
    output_path = Path(r"c:\Users\rmankar\Desktop\Claude_code\Bug_Tracking_System_Plan.pdf")

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.darkblue
    )

    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Heading1'],
        fontSize=18,
        spaceBefore=20,
        spaceAfter=12,
        textColor=colors.darkblue
    )

    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=8,
        textColor=colors.darkblue
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        spaceBefore=4,
        spaceAfter=4,
        leading=14
    )

    code_style = ParagraphStyle(
        'Code',
        parent=styles['Code'],
        fontSize=8,
        fontName='Courier',
        backColor=colors.lightgrey,
        spaceBefore=6,
        spaceAfter=6,
        leftIndent=10,
        rightIndent=10
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=20,
        bulletIndent=10
    )

    elements = []

    # Title
    elements.append(Spacer(1, 1*inch))
    elements.append(Paragraph('Bug Tracking System', title_style))
    elements.append(Paragraph('Implementation Plan', ParagraphStyle('Subtitle', fontSize=16, alignment=TA_CENTER, spaceAfter=20)))
    elements.append(Spacer(1, 0.5*inch))
    elements.append(Paragraph('Semiconductor-focused bug tracking with MCP integration for Claude Code', body_style))
    elements.append(PageBreak())

    # Architecture Overview
    elements.append(Paragraph('Architecture Overview', h1_style))

    arch_text = """The system uses a layered architecture with MD-based agents and skills that Claude reads directly,
    with Python scripts for database operations and batch processing."""
    elements.append(Paragraph(arch_text, body_style))
    elements.append(Spacer(1, 0.2*inch))

    arch_data = [
        ['Layer', 'Components', 'Purpose'],
        ['Interface', 'Claude Code, CLI, Streamlit', 'User interaction'],
        ['Skills (.claude/skills/)', '/bug-triage, /data-import, /bug-report, /bug-explain', 'User-invocable workflows'],
        ['Agents (.claude/agents/)', 'Triage, Classification, Explainer, Routing', 'Internal logic (MD files)'],
        ['MCP Server (mcp/)', '16 tools for CRUD, workflow, queries, explain', 'Claude Code integration'],
        ['API Clients (api/)', 'NVD, GitHub', 'External data sources'],
        ['Database (data/)', 'SQLite with WAL mode', 'Persistent storage'],
    ]
    arch_table = Table(arch_data, colWidths=[1.2*inch, 2.8*inch, 2*inch])
    arch_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.beige]),
    ]))
    elements.append(arch_table)
    elements.append(PageBreak())

    # Project Structure
    elements.append(Paragraph('Project Structure', h1_style))
    elements.append(Paragraph('Following Claude Code standard structure with .claude/ folder', body_style))

    structure = """
    Claude_code/
    +-- main.py                     # CLI Entry Point
    +-- CLAUDE.md                   # Project instructions for Claude
    +-- .mcp.json                   # MCP server configuration (root level)
    |
    +-- .claude/                    # Claude Code configuration folder
    |   +-- settings.json           # Claude Code settings
    |   |
    |   +-- agents/                 # Agent definitions (MD files)
    |   |   +-- triage-agent/
    |   |   |   +-- triage-agent.md
    |   |   +-- classification-agent/
    |   |   |   +-- classification-agent.md
    |   |   +-- explainer-agent/
    |   |   |   +-- explainer-agent.md
    |   |   +-- routing-agent/
    |   |       +-- routing-agent.md
    |   |
    |   +-- skills/                 # Skill definitions
    |   |   +-- bug-triage/
    |   |   |   +-- SKILL.md
    |   |   |   +-- Scripts/bug_triage.py
    |   |   +-- data-import/
    |   |   |   +-- SKILL.md
    |   |   |   +-- Scripts/data_import.py
    |   |   +-- bug-report/
    |   |   |   +-- SKILL.md
    |   |   |   +-- Scripts/bug_report.py
    |   |   +-- bug-explain/
    |   |       +-- SKILL.md
    |   |       +-- Scripts/bug_explain.py
    |   |
    |   +-- agent-memory/           # Agent memory storage
    |   +-- hooks/                  # Hook scripts
    |
    +-- api/                        # External API clients
    |   +-- nvd/client.py           # NVD/CVE API
    |   +-- github/client.py        # GitHub Issues API
    |
    +-- mcp/                        # MCP Server (custom built)
    |   +-- server.py               # 16 tools for Claude Code
    |
    +-- src/bug_tracker/            # Core source code
    |   +-- database/               # SQLite connection, repositories
    |   +-- domain/                 # Entities, enums
    |
    +-- scripts/agents/             # Python agent implementations
    |   +-- triage_agent.py
    |   +-- classification.py
    |   +-- explainer_agent.py
    |
    +-- frontend/app.py             # Streamlit web UI
    +-- data/bug_tracker.db         # SQLite database (WAL mode)
    """
    elements.append(Preformatted(structure, code_style))
    elements.append(PageBreak())

    # Data Sources
    elements.append(Paragraph('Data Sources', h1_style))

    sources_data = [
        ['Source', 'API Endpoint', 'Data Type', 'Auth'],
        ['NVD', 'services.nvd.nist.gov/rest/json/cves/2.0', 'CVE vulnerabilities with CVSS', 'Optional key'],
        ['GitHub', 'api.github.com/repos/{owner}/{repo}/issues', 'Project issues and bugs', 'Optional token'],
    ]
    sources_table = Table(sources_data, colWidths=[1*inch, 2.5*inch, 1.8*inch, 0.8*inch])
    sources_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(sources_table)
    elements.append(Spacer(1, 0.2*inch))

    elements.append(Paragraph('Default GitHub Repositories', h2_style))
    repos_data = [
        ['Repository', 'Focus'],
        ['intel/linux-intel-lts', 'Intel Linux LTS kernel'],
        ['AMDESE/linux', 'AMD Linux development'],
        ['ARM-software/arm-trusted-firmware', 'ARM firmware'],
    ]
    repos_table = Table(repos_data, colWidths=[3*inch, 3*inch])
    repos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.green),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(repos_table)
    elements.append(PageBreak())

    # Classification Rules
    elements.append(Paragraph('Classification Rules', h1_style))
    elements.append(Paragraph('These rules are defined in .claude/agents/classification-agent/ and .claude/agents/triage-agent/', body_style))

    elements.append(Paragraph('Severity (from CVSS)', h2_style))
    sev_data = [
        ['CVSS Score', 'Severity', 'Confidence'],
        ['>= 9.0', 'CRITICAL', '95%'],
        ['>= 7.0', 'HIGH', '90%'],
        ['>= 4.0', 'MEDIUM', '85%'],
        ['< 4.0', 'LOW', '85%'],
    ]
    sev_table = Table(sev_data, colWidths=[2*inch, 2*inch, 2*inch])
    sev_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.red),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(sev_table)
    elements.append(Spacer(1, 0.2*inch))

    elements.append(Paragraph('Chip Family Detection', h2_style))
    chip_data = [
        ['Keywords', 'Chip Family'],
        ['intel, xeon, core i, atom, skylake, pentium', 'Intel'],
        ['amd, ryzen, epyc, radeon, zen', 'AMD'],
        ['arm, cortex, aarch64, neoverse', 'ARM'],
        ['nvidia, geforce, cuda, tesla', 'NVIDIA'],
        ['qualcomm, snapdragon', 'Qualcomm'],
    ]
    chip_table = Table(chip_data, colWidths=[4*inch, 2*inch])
    chip_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.purple),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(chip_table)
    elements.append(Spacer(1, 0.2*inch))

    elements.append(Paragraph('Component Detection', h2_style))
    comp_data = [
        ['Keywords', 'Component'],
        ['cpu, processor, microcode, spectre, meltdown', 'CPU'],
        ['gpu, graphics, display, shader, drm', 'GPU'],
        ['firmware, bios, uefi, bmc, acpi', 'FIRMWARE'],
        ['driver, module, kmod', 'DRIVER'],
        ['kernel, scheduler, syscall', 'KERNEL'],
    ]
    comp_table = Table(comp_data, colWidths=[4*inch, 2*inch])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(comp_table)
    elements.append(PageBreak())

    # Team Routing
    elements.append(Paragraph('Team Routing Rules', h1_style))
    elements.append(Paragraph('Defined in .claude/agents/routing-agent/routing-agent.md', body_style))

    team_data = [
        ['Condition', 'Team', 'Response Time'],
        ['Security + Critical/High', 'security-team', '1-4 hours'],
        ['Component = CPU', 'cpu-team', '24 hours'],
        ['Component = GPU', 'graphics-team', '24 hours'],
        ['Component = FIRMWARE', 'firmware-team', '24 hours'],
        ['Component = DRIVER', 'driver-team', '24 hours'],
        ['Component = KERNEL', 'kernel-team', '24 hours'],
        ['Default', 'general-team', '72 hours'],
    ]
    team_table = Table(team_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
    team_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(team_table)
    elements.append(PageBreak())

    # MCP Tools
    elements.append(Paragraph('MCP Tools', h1_style))
    elements.append(Paragraph('Custom MCP server (mcp/server.py) - 16 tools for Claude Code integration', body_style))

    mcp_data = [
        ['Category', 'Tools'],
        ['CRUD', 'create_bug, get_bug, update_bug, delete_bug'],
        ['Workflow', 'transition_bug, assign_bug, add_comment'],
        ['Queries', 'list_bugs, search_bugs, get_untriaged_bugs, get_security_bugs'],
        ['Analytics', 'get_bug_stats, get_bug_history, get_bug_comments'],
        ['Explanations', 'explain_bug, explain_all_bugs'],
    ]
    mcp_table = Table(mcp_data, colWidths=[1.5*inch, 4.5*inch])
    mcp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(mcp_table)
    elements.append(Spacer(1, 0.3*inch))

    # Commands
    elements.append(Paragraph('CLI Commands', h1_style))

    cmd_data = [
        ['Command', 'Purpose'],
        ['uv run python main.py init', 'Initialize database'],
        ['uv run python main.py import-data nvd --limit=50', 'Import from NVD'],
        ['uv run python main.py import-data github --limit=50', 'Import from GitHub'],
        ['uv run python main.py triage --auto', 'Auto-classify bugs'],
        ['uv run python main.py stats', 'View statistics'],
        ['uv run python main.py report summary', 'Generate report'],
        ['uv run python main.py server', 'Start MCP server'],
        ['uv run streamlit run frontend/app.py', 'Start web UI'],
    ]
    cmd_table = Table(cmd_data, colWidths=[4*inch, 2*inch])
    cmd_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(cmd_table)

    # Build PDF
    doc.build(elements)
    print(f"PDF generated: {output_path}")
    return output_path


if __name__ == "__main__":
    create_pdf()
