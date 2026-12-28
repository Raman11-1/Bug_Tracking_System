"""MCP Server for Bug Tracking System."""

import asyncio
import json
from datetime import datetime
from typing import Optional

from mcp.server import Server
from mcp.types import Tool, TextContent
from mcp.server.stdio import stdio_server

import sys
from pathlib import Path

# Add project paths for skill imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / ".claude" / "skills" / "bug-explain" / "Scripts"))

from src.bug_tracker.database.connection import get_database
from src.bug_tracker.database.repositories import (
    BugRepository, CommentRepository, HistoryRepository, TriageResultRepository
)
from src.bug_tracker.domain.entities import Bug, Comment
from src.bug_tracker.domain.enums import (
    Status, Severity, Priority, BugCategory, Component, Resolution, DataSource, ChipFamily
)


server = Server("bug-tracker")


async def get_repos():
    """Get repository instances."""
    db = await get_database()
    return {
        "bugs": BugRepository(db),
        "comments": CommentRepository(db),
        "history": HistoryRepository(db),
        "triage": TriageResultRepository(db)
    }


@server.list_tools()
async def list_tools():
    """List available MCP tools."""
    return [
        Tool(
            name="create_bug",
            description="Create a new bug in the tracking system",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Bug title"},
                    "description": {"type": "string", "description": "Bug description"},
                    "severity": {"type": "string", "enum": ["critical", "high", "medium", "low", "info"]},
                    "component": {"type": "string", "enum": ["cpu", "gpu", "firmware", "driver", "bios", "microcode", "kernel", "memory", "io", "other"]},
                    "chip_family": {"type": "string", "enum": ["Intel", "AMD", "ARM", "Qualcomm", "NVIDIA", "Apple", "Other"]},
                    "category": {"type": "string", "enum": ["security", "performance", "stability", "compatibility", "power", "functionality", "other"]},
                    "assignee": {"type": "string", "description": "Assignee username"},
                },
                "required": ["title"]
            }
        ),
        Tool(
            name="get_bug",
            description="Get bug details by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string", "description": "Bug ID"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="update_bug",
            description="Update bug fields",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string", "description": "Bug ID"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "severity": {"type": "string"},
                    "priority": {"type": "string"},
                    "component": {"type": "string"},
                    "assignee": {"type": "string"},
                    "team": {"type": "string"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="delete_bug",
            description="Delete a bug",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string", "description": "Bug ID"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="transition_bug",
            description="Change bug status",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string"},
                    "new_status": {"type": "string", "enum": ["new", "triaged", "in_progress", "resolved", "closed", "reopened"]},
                    "resolution": {"type": "string", "enum": ["fixed", "wontfix", "duplicate", "invalid", "works_as_designed", "cannot_reproduce"]},
                    "reason": {"type": "string"}
                },
                "required": ["bug_id", "new_status"]
            }
        ),
        Tool(
            name="assign_bug",
            description="Assign bug to a user or team",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string"},
                    "assignee": {"type": "string"},
                    "team": {"type": "string"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="add_comment",
            description="Add a comment to a bug",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string"},
                    "content": {"type": "string"},
                    "author": {"type": "string"}
                },
                "required": ["bug_id", "content", "author"]
            }
        ),
        Tool(
            name="list_bugs",
            description="List bugs with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {"type": "string"},
                    "severity": {"type": "string"},
                    "component": {"type": "string"},
                    "chip_family": {"type": "string"},
                    "assignee": {"type": "string"},
                    "limit": {"type": "integer", "default": 50},
                    "offset": {"type": "integer", "default": 0}
                }
            }
        ),
        Tool(
            name="search_bugs",
            description="Search bugs by text query",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "limit": {"type": "integer", "default": 50}
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_bug_stats",
            description="Get bug statistics",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="get_untriaged_bugs",
            description="Get bugs that need triage",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 50}
                }
            }
        ),
        Tool(
            name="get_security_bugs",
            description="Get security-related bugs",
            inputSchema={
                "type": "object",
                "properties": {
                    "min_cvss": {"type": "number", "default": 0.0}
                }
            }
        ),
        Tool(
            name="get_bug_history",
            description="Get change history for a bug",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="get_bug_comments",
            description="Get comments for a bug",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="explain_bug",
            description="Get detailed explanation of how a bug was classified (severity, chip family, component, category) with evidence and reasoning",
            inputSchema={
                "type": "object",
                "properties": {
                    "bug_id": {"type": "string", "description": "Bug ID to explain"}
                },
                "required": ["bug_id"]
            }
        ),
        Tool(
            name="explain_all_bugs",
            description="Get explanations for all bugs in the database",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 20, "description": "Maximum bugs to explain"}
                }
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    """Handle tool calls."""
    repos = await get_repos()

    if name == "create_bug":
        bug = Bug(
            title=arguments["title"],
            description=arguments.get("description", ""),
            severity=Severity(arguments.get("severity", "medium")),
            component=Component(arguments.get("component", "other")),
            chip_family=ChipFamily(arguments["chip_family"]) if arguments.get("chip_family") else None,
            category=BugCategory(arguments.get("category", "other")),
            assignee=arguments.get("assignee"),
            source=DataSource.MANUAL
        )
        bug_id = await repos["bugs"].create(bug)
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "bug_id": bug_id,
            "message": f"Bug created: {bug.title}"
        }))]

    elif name == "get_bug":
        bug = await repos["bugs"].get_by_id(arguments["bug_id"])
        if bug:
            return [TextContent(type="text", text=json.dumps({
                "success": True,
                "bug": {
                    "id": bug.id,
                    "title": bug.title,
                    "description": bug.description,
                    "status": bug.status.value,
                    "severity": bug.severity.value,
                    "priority": bug.priority.value,
                    "component": bug.component.value,
                    "chip_family": bug.chip_family.value if bug.chip_family else None,
                    "category": bug.category.value,
                    "assignee": bug.assignee,
                    "team": bug.team,
                    "cvss_score": bug.cvss_score,
                    "cwe_id": bug.cwe_id,
                    "created_at": bug.created_at.isoformat() if bug.created_at else None,
                    "tags": bug.tags
                }
            }))]
        return [TextContent(type="text", text=json.dumps({
            "success": False,
            "error": "Bug not found"
        }))]

    elif name == "update_bug":
        bug_id = arguments.pop("bug_id")
        updates = {k: v for k, v in arguments.items() if v is not None}
        success = await repos["bugs"].update(bug_id, updates)
        return [TextContent(type="text", text=json.dumps({
            "success": success,
            "message": "Bug updated" if success else "Update failed"
        }))]

    elif name == "delete_bug":
        success = await repos["bugs"].delete(arguments["bug_id"])
        return [TextContent(type="text", text=json.dumps({
            "success": success,
            "message": "Bug deleted" if success else "Delete failed"
        }))]

    elif name == "transition_bug":
        updates = {
            "status": arguments["new_status"],
            "updated_at": datetime.utcnow().isoformat()
        }
        if arguments.get("resolution"):
            updates["resolution"] = arguments["resolution"]
        if arguments["new_status"] == "resolved":
            updates["resolved_at"] = datetime.utcnow().isoformat()
        elif arguments["new_status"] == "closed":
            updates["closed_at"] = datetime.utcnow().isoformat()

        success = await repos["bugs"].update(arguments["bug_id"], updates)
        return [TextContent(type="text", text=json.dumps({
            "success": success,
            "message": f"Bug transitioned to {arguments['new_status']}"
        }))]

    elif name == "assign_bug":
        updates = {}
        if arguments.get("assignee"):
            updates["assignee"] = arguments["assignee"]
        if arguments.get("team"):
            updates["team"] = arguments["team"]

        success = await repos["bugs"].update(arguments["bug_id"], updates)
        return [TextContent(type="text", text=json.dumps({
            "success": success,
            "message": "Bug assigned"
        }))]

    elif name == "add_comment":
        comment = Comment(
            bug_id=arguments["bug_id"],
            content=arguments["content"],
            author=arguments["author"]
        )
        comment_id = await repos["comments"].create(comment)
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "comment_id": comment_id
        }))]

    elif name == "list_bugs":
        bugs = await repos["bugs"].list_bugs(
            status=arguments.get("status"),
            severity=arguments.get("severity"),
            component=arguments.get("component"),
            chip_family=arguments.get("chip_family"),
            assignee=arguments.get("assignee"),
            limit=arguments.get("limit", 50),
            offset=arguments.get("offset", 0)
        )
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "count": len(bugs),
            "bugs": [{
                "id": b.id,
                "title": b.title,
                "status": b.status.value,
                "severity": b.severity.value,
                "component": b.component.value,
                "assignee": b.assignee
            } for b in bugs]
        }))]

    elif name == "search_bugs":
        bugs = await repos["bugs"].search(
            arguments["query"],
            limit=arguments.get("limit", 50)
        )
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "count": len(bugs),
            "bugs": [{
                "id": b.id,
                "title": b.title,
                "status": b.status.value,
                "severity": b.severity.value
            } for b in bugs]
        }))]

    elif name == "get_bug_stats":
        by_status = await repos["bugs"].count_by_status()
        by_severity = await repos["bugs"].count_by_severity()
        total = sum(by_status.values())
        open_count = by_status.get("new", 0) + by_status.get("triaged", 0) + by_status.get("in_progress", 0)

        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "stats": {
                "total": total,
                "open": open_count,
                "closed": by_status.get("closed", 0),
                "by_status": by_status,
                "by_severity": by_severity
            }
        }))]

    elif name == "get_untriaged_bugs":
        bugs = await repos["bugs"].get_untriaged(limit=arguments.get("limit", 50))
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "count": len(bugs),
            "bugs": [{
                "id": b.id,
                "title": b.title,
                "severity": b.severity.value,
                "created_at": b.created_at.isoformat() if b.created_at else None
            } for b in bugs]
        }))]

    elif name == "get_security_bugs":
        bugs = await repos["bugs"].get_security_bugs(
            min_cvss=arguments.get("min_cvss", 0.0)
        )
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "count": len(bugs),
            "bugs": [{
                "id": b.id,
                "title": b.title,
                "severity": b.severity.value,
                "cvss_score": b.cvss_score,
                "cwe_id": b.cwe_id
            } for b in bugs]
        }))]

    elif name == "get_bug_history":
        history = await repos["history"].get_by_bug_id(arguments["bug_id"])
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "history": [{
                "field": h.field_name,
                "old_value": h.old_value,
                "new_value": h.new_value,
                "changed_by": h.changed_by,
                "changed_at": h.changed_at.isoformat(),
                "change_reason": h.change_reason
            } for h in history]
        }))]

    elif name == "get_bug_comments":
        comments = await repos["comments"].get_by_bug_id(arguments["bug_id"])
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "comments": [{
                "id": c.id,
                "author": c.author,
                "content": c.content,
                "created_at": c.created_at.isoformat()
            } for c in comments]
        }))]

    elif name == "explain_bug":
        from bug_explain import BugExplainSkill
        skill = BugExplainSkill()
        explanation = await skill.explain_bug_by_id(arguments["bug_id"])
        return [TextContent(type="text", text=json.dumps({
            "success": "error" not in explanation,
            "explanation": explanation
        }))]

    elif name == "explain_all_bugs":
        from bug_explain import BugExplainSkill
        skill = BugExplainSkill()
        limit = arguments.get("limit", 20)
        explanations = await skill.explain_all_bugs()
        return [TextContent(type="text", text=json.dumps({
            "success": True,
            "count": len(explanations[:limit]),
            "explanations": explanations[:limit]
        }))]

    return [TextContent(type="text", text=json.dumps({
        "success": False,
        "error": f"Unknown tool: {name}"
    }))]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
