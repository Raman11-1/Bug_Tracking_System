"""Create demonstration PDF for Bug Tracking System."""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER

doc = SimpleDocTemplate('Bug_Tracking_Demonstration.pdf', pagesize=A4,
                        rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=50)

styles = getSampleStyleSheet()
title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=20, alignment=TA_CENTER, spaceAfter=20)
h1_style = ParagraphStyle('H1', parent=styles['Heading1'], fontSize=16, spaceAfter=12, spaceBefore=20)
h2_style = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=14, spaceAfter=10, spaceBefore=15)
body_style = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, spaceAfter=8)
code_style = ParagraphStyle('Code', parent=styles['Code'], fontSize=9, backColor=colors.lightgrey, spaceAfter=8)

story = []

# Title Page
story.append(Spacer(1, 2*inch))
story.append(Paragraph('Bug Tracking System', title_style))
story.append(Paragraph('Complete End-to-End Demonstration', ParagraphStyle('Subtitle', fontSize=14, alignment=TA_CENTER)))
story.append(Spacer(1, 0.5*inch))
story.append(Paragraph('Two Bug Examples with Full Classification Logic', ParagraphStyle('Subtitle2', fontSize=12, alignment=TA_CENTER)))
story.append(Spacer(1, 2*inch))

# Table of contents
toc_data = [
    ['Section', 'Description'],
    ['1. System Architecture', 'Overview of components'],
    ['2. Skills & Agents', 'MD-based instructions'],
    ['3. Bug 1: NVD API', 'CVE-2007-0661 walkthrough'],
    ['4. Bug 2: GitHub API', 'intel/linux-intel-lts#82 walkthrough'],
    ['5. MCP Server', 'Claude Code integration'],
    ['6. Commands Reference', 'All available commands'],
]
toc_table = Table(toc_data, colWidths=[2*inch, 3.5*inch])
toc_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 11),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(toc_table)
story.append(PageBreak())

# Section 1: System Architecture
story.append(Paragraph('1. System Architecture', h1_style))
story.append(Paragraph('The Bug Tracking System consists of multiple components:', body_style))

arch_data = [
    ['Component', 'File Location', 'Purpose'],
    ['Entry Point', 'main.py', 'Routes CLI commands'],
    ['SKILL: Import', '.claude/skills/data-import/', 'Imports bugs from APIs'],
    ['SKILL: Triage', '.claude/skills/bug-triage/', 'Classifies bugs'],
    ['SKILL: Report', '.claude/skills/bug-report/', 'Generates reports'],
    ['SKILL: Explain', '.claude/skills/bug-explain/', 'Explains classifications'],
    ['API: NVD', 'api/nvd/client.py', 'Fetches CVE vulnerabilities'],
    ['API: GitHub', 'api/github/client.py', 'Fetches GitHub issues'],
    ['AGENT: Triage', '.claude/agents/triage-agent/', 'Triage rules & instructions'],
    ['AGENT: Classification', '.claude/agents/classification-agent/', 'Classification rules'],
    ['AGENT: Explainer', '.claude/agents/explainer-agent/', 'Explanation rules'],
    ['AGENT: Routing', '.claude/agents/routing-agent/', 'Team routing rules'],
    ['MCP SERVER', 'mcp/server.py', 'Claude Code integration'],
    ['DATABASE', 'data/bug_tracker.db', 'SQLite storage'],
]
arch_table = Table(arch_data, colWidths=[1.3*inch, 2.5*inch, 2.2*inch])
arch_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
]))
story.append(arch_table)
story.append(PageBreak())

# Section 2: Skills & Agents
story.append(Paragraph('2. Skills & Agents (MD-Based)', h1_style))
story.append(Paragraph('Skills and Agents are defined in Markdown files. Claude reads these directly for interactive use. Python scripts only run for batch processing or database operations.', body_style))

story.append(Paragraph('Skills (User-Invocable)', h2_style))
skills_data = [
    ['Skill', 'Command', 'Purpose'],
    ['/bug-triage', '/bug-triage --auto', 'Triage bugs interactively or automatically'],
    ['/data-import', '/data-import nvd --limit=10', 'Import from NVD or GitHub'],
    ['/bug-report', '/bug-report summary', 'Generate reports and analytics'],
    ['/bug-explain', '/bug-explain --bug-id=<id>', 'Explain why bugs were classified'],
]
skills_table = Table(skills_data, colWidths=[1.5*inch, 2.5*inch, 2*inch])
skills_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.green),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(skills_table)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Agents (Internal Logic)', h2_style))
agents_data = [
    ['Agent', 'MD File', 'Purpose'],
    ['Triage Agent', '.claude/agents/triage-agent/', 'Analyze & assign severity/component/team'],
    ['Classification Agent', '.claude/agents/classification-agent/', 'Pattern matching rules for classification'],
    ['Explainer Agent', '.claude/agents/explainer-agent/', 'Explain classification decisions'],
    ['Routing Agent', '.claude/agents/routing-agent/', 'Route bugs to appropriate teams'],
]
agents_table = Table(agents_data, colWidths=[1.5*inch, 2.5*inch, 2*inch])
agents_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.purple),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(agents_table)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('How It Works', h2_style))
how_data = [
    ['Action', 'Source', 'When Python Runs'],
    ['Read classification rules', 'MD file directly', 'Never'],
    ['Apply severity logic', 'MD file rules', 'Never'],
    ['Query database', 'Python script', 'Always (DB access)'],
    ['Batch process bugs', 'Python script', 'Large operations'],
    ['Save to database', 'Python script', 'Always (DB write)'],
]
how_table = Table(how_data, colWidths=[2*inch, 2*inch, 2*inch])
how_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(how_table)
story.append(PageBreak())

# Section 3: Bug 1 - NVD
story.append(Paragraph('3. Bug 1: CVE-2007-0661 (NVD API)', h1_style))

story.append(Paragraph('Step 1: Import Command', h2_style))
story.append(Paragraph('uv run python main.py import-data nvd --limit=10', code_style))

files_data = [
    ['File', 'Role', 'What It Does'],
    ['main.py', 'Entry Point', 'Parses command, routes to skill'],
    ['.claude/skills/data-import/SKILL.md', 'SKILL (MD)', 'Instructions Claude follows'],
    ['.claude/skills/data-import/Scripts/', 'SKILL (Python)', 'Runs for batch import'],
    ['api/nvd/client.py', 'API CLIENT', 'Connects to NVD, fetches CVEs'],
]
files_table = Table(files_data, colWidths=[2.5*inch, 1*inch, 2.5*inch])
files_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.green),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(files_table)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Step 2: Raw Data from NVD API', h2_style))
story.append(Paragraph('API: https://services.nvd.nist.gov/rest/json/cves/2.0', body_style))

raw_data = [
    ['Field', 'Value'],
    ['CVE ID', 'CVE-2007-0661'],
    ['Description', 'Intel Enterprise Southbridge 2 BMC, Intel Server Boards allow remote attackers to issue IPMI commands'],
    ['CVSS Score', '5.4'],
]
raw_table = Table(raw_data, colWidths=[1.5*inch, 4.5*inch])
raw_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(raw_table)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Step 3: Classification (from classification-agent.md)', h2_style))

class_data = [
    ['Field', 'Rule (from MD)', 'Input', 'Result'],
    ['Severity', 'CVSS 4.0-6.9 = MEDIUM', 'CVSS=5.4', 'MEDIUM (85%)'],
    ['Chip Family', 'Keyword "Intel" = Intel', 'Description', 'INTEL (70%)'],
    ['Component', 'Keyword "firmware/BMC" = FIRMWARE', 'Description', 'FIRMWARE (80%)'],
    ['Category', 'Has CVSS = SECURITY', 'CVSS exists', 'SECURITY (90%)'],
]
class_table = Table(class_data, colWidths=[1*inch, 2*inch, 1.5*inch, 1.5*inch])
class_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.purple),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 8),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(class_table)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Step 4: Explanation (from explainer-agent.md)', h2_style))

result_data = [
    ['Field', 'Value', 'Confidence', 'Reasoning'],
    ['Severity', 'MEDIUM', '85%', 'CVSS 5.4 = moderate risk'],
    ['Chip Family', 'INTEL', '70%', 'Found "Intel" keyword'],
    ['Component', 'FIRMWARE', '80%', 'Found "BMC", "firmware"'],
    ['Category', 'SECURITY', '90%', 'CVE = security issue'],
    ['Team', 'firmware-team', '-', 'Firmware component routing'],
]
result_table = Table(result_data, colWidths=[1*inch, 1*inch, 1*inch, 3*inch])
result_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(result_table)
story.append(PageBreak())

# Section 4: Bug 2 - GitHub
story.append(Paragraph('4. Bug 2: intel/linux-intel-lts#82 (GitHub API)', h1_style))

story.append(Paragraph('Step 1: Import Command', h2_style))
story.append(Paragraph('uv run python main.py import-data github --limit=10', code_style))

files_data2 = [
    ['File', 'Role', 'What It Does'],
    ['main.py', 'Entry Point', 'Parses command, routes to skill'],
    ['.claude/skills/data-import/SKILL.md', 'SKILL (MD)', 'Instructions Claude follows'],
    ['api/github/client.py', 'API CLIENT', 'Connects to GitHub'],
]
files_table2 = Table(files_data2, colWidths=[2.5*inch, 1*inch, 2.5*inch])
files_table2.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.green),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(files_table2)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Step 2: Raw Data from GitHub API', h2_style))
story.append(Paragraph('API: https://api.github.com/repos/intel/linux-intel-lts/issues', body_style))

raw_data2 = [
    ['Field', 'Value'],
    ['Issue #', '82'],
    ['Title', '[BUG] NULL pointer dereference in xe_display_flush_cleanup_work (Alder Lake + Arc A370M)'],
    ['Body', 'CPU/iGPU: Intel Core i7-1260P (Alder Lake-P), dGPU: Intel Arc A370M'],
    ['State', 'open'],
]
raw_table2 = Table(raw_data2, colWidths=[1*inch, 5*inch])
raw_table2.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(raw_table2)
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph('Step 3: Classification & Explanation', h2_style))

result_data2 = [
    ['Field', 'Value', 'Confidence', 'Reasoning'],
    ['Severity', 'HIGH', '80%', 'NULL pointer = crash'],
    ['Chip Family', 'INTEL', '90%', 'Multiple Intel keywords'],
    ['Component', 'GPU', '75%', 'xe driver, Arc A370M'],
    ['Category', 'STABILITY', '85%', 'System crash'],
    ['Team', 'graphics-team', '-', 'GPU routing'],
]
result_table2 = Table(result_data2, colWidths=[1*inch, 1*inch, 1*inch, 3*inch])
result_table2.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(result_table2)
story.append(PageBreak())

# Section 5: MCP Server
story.append(Paragraph('5. MCP Server Integration', h1_style))
story.append(Paragraph('Start Command: uv run python main.py server', code_style))
story.append(Paragraph('Config: .mcp.json in project root', body_style))

mcp_data = [
    ['MCP Tool', 'Description', 'Example'],
    ['create_bug', 'Create new bug', 'Create Intel bug'],
    ['get_bug', 'Get bug by ID', 'Get details'],
    ['update_bug', 'Update fields', 'Change severity'],
    ['list_bugs', 'List with filters', 'List critical'],
    ['search_bugs', 'Full-text search', 'Search "crash"'],
    ['transition_bug', 'Change status', 'Mark resolved'],
    ['assign_bug', 'Assign to team', 'Assign cpu-team'],
    ['get_bug_stats', 'Statistics', 'Count by severity'],
]
mcp_table = Table(mcp_data, colWidths=[1.5*inch, 2*inch, 2.5*inch])
mcp_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(mcp_table)
story.append(PageBreak())

# Section 6: Commands
story.append(Paragraph('6. Commands Reference', h1_style))

cmd_data = [
    ['Command', 'Purpose'],
    ['uv run python main.py init', 'Initialize database'],
    ['uv run python main.py import-data nvd --limit=50', 'Import CVEs from NVD'],
    ['uv run python main.py import-data github --limit=50', 'Import from GitHub'],
    ['uv run python main.py triage --auto', 'Auto-classify bugs'],
    ['uv run python main.py stats', 'View statistics'],
    ['uv run python main.py report summary', 'Generate report'],
    ['uv run python main.py server', 'Start MCP server'],
    ['uv run streamlit run frontend/app.py', 'Start web frontend'],
]
cmd_table = Table(cmd_data, colWidths=[4*inch, 2*inch])
cmd_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(cmd_table)

story.append(Spacer(1, 0.3*inch))
story.append(Paragraph('Data Sources', h2_style))
sources_data = [
    ['Source', 'API', 'Data Type'],
    ['NVD', 'services.nvd.nist.gov', 'CVE vulnerabilities with CVSS'],
    ['GitHub', 'api.github.com', 'Issues from Intel/AMD/ARM repos'],
]
sources_table = Table(sources_data, colWidths=[1.5*inch, 2.5*inch, 2*inch])
sources_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, -1), 9),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
]))
story.append(sources_table)

doc.build(story)
print('PDF created: Bug_Tracking_Demonstration.pdf')
