"""Bug Tracker - Main entry point."""

import asyncio
import typer
from rich.console import Console

app = typer.Typer(help="Semiconductor Bug Tracking System")
console = Console()


@app.command()
def init():
    """Initialize the database."""
    async def _init():
        from src.bug_tracker.database import get_database
        await get_database()
        console.print("[green]Database initialized at data/bug_tracker.db[/green]")

    asyncio.run(_init())


@app.command()
def server():
    """Start the MCP server."""
    console.print("[cyan]Starting MCP server...[/cyan]")
    from mcp import server
    asyncio.run(server.main())


@app.command()
def import_data(
    source: str = typer.Argument(..., help="Data source: nvd, github, all"),
    limit: int = typer.Option(100, help="Maximum bugs to import"),
    dry_run: bool = typer.Option(False, help="Preview without importing")
):
    """Import bugs from external sources."""
    import sys
    sys.path.insert(0, ".")
    sys.path.insert(0, ".claude/skills/data-import/Scripts")
    from data_import import run_import
    asyncio.run(run_import(source=source, limit=limit, dry_run=dry_run))


@app.command()
def triage(
    auto: bool = typer.Option(False, help="Auto-triage mode"),
    batch: int = typer.Option(10, help="Number of bugs to process")
):
    """Triage untriaged bugs."""
    import sys
    sys.path.insert(0, ".")
    sys.path.insert(0, ".claude/skills/bug-triage/Scripts")
    from bug_triage import run_triage
    asyncio.run(run_triage(auto=auto, batch=batch))


@app.command()
def report(
    report_type: str = typer.Argument("summary", help="Report type: summary, security, component, chip")
):
    """Generate bug reports."""
    import sys
    sys.path.insert(0, ".")
    sys.path.insert(0, ".claude/skills/bug-report/Scripts")
    from bug_report import run_report
    asyncio.run(run_report(report_type=report_type))


@app.command()
def stats():
    """Show quick bug statistics."""
    async def _stats():
        from src.bug_tracker.database import get_database
        from src.bug_tracker.database.repositories import BugRepository

        db = await get_database()
        repo = BugRepository(db)

        by_status = await repo.count_by_status()
        by_severity = await repo.count_by_severity()
        total = sum(by_status.values())

        console.print(f"\n[bold]Bug Statistics[/bold]")
        console.print(f"Total bugs: {total}")
        console.print(f"By status: {by_status}")
        console.print(f"By severity: {by_severity}")

    asyncio.run(_stats())


if __name__ == "__main__":
    app()

