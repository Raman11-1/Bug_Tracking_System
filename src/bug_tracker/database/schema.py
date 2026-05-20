"""Database schema definitions for bug tracking."""

SCHEMA_SQL = """
-- Bugs table: Core bug/defect tracking
CREATE TABLE IF NOT EXISTS bugs (
    id TEXT PRIMARY KEY,
    external_id TEXT,
    source TEXT NOT NULL DEFAULT 'manual',
    title TEXT NOT NULL,
    description TEXT,

    -- Semiconductor-specific fields
    chip_family TEXT,
    chip_model TEXT,
    microarchitecture TEXT,
    component TEXT DEFAULT 'other',
    affected_versions TEXT,

    -- Classification
    severity TEXT NOT NULL DEFAULT 'medium',
    priority TEXT NOT NULL DEFAULT 'p2',
    category TEXT DEFAULT 'other',
    cwe_id TEXT,
    cvss_score REAL,

    -- Workflow
    status TEXT NOT NULL DEFAULT 'new',
    resolution TEXT,
    assignee TEXT,
    team TEXT,

    -- Relationships
    parent_bug_id TEXT REFERENCES bugs(id),
    duplicate_of_id TEXT REFERENCES bugs(id),

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    triaged_at TIMESTAMP,
    resolved_at TIMESTAMP,
    closed_at TIMESTAMP,

    -- Metadata (JSON)
    tags TEXT,
    metadata TEXT
);

-- Comments table: Discussion and notes on bugs
CREATE TABLE IF NOT EXISTS comments (
    id TEXT PRIMARY KEY,
    bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    content TEXT NOT NULL,
    comment_type TEXT DEFAULT 'comment',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- History table: Audit trail for all bug changes
CREATE TABLE IF NOT EXISTS history (
    id TEXT PRIMARY KEY,
    bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_by TEXT NOT NULL,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    change_reason TEXT
);

-- Bug relationships: Links between bugs
CREATE TABLE IF NOT EXISTS bug_relationships (
    id TEXT PRIMARY KEY,
    source_bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    target_bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_bug_id, target_bug_id, relationship_type)
);

-- Attachments: File references
CREATE TABLE IF NOT EXISTS attachments (
    id TEXT PRIMARY KEY,
    bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    mime_type TEXT,
    size_bytes INTEGER,
    uploaded_by TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Triage results: Agent triage outputs
CREATE TABLE IF NOT EXISTS triage_results (
    id TEXT PRIMARY KEY,
    bug_id TEXT NOT NULL REFERENCES bugs(id) ON DELETE CASCADE,
    suggested_severity TEXT,
    suggested_priority TEXT,
    suggested_component TEXT,
    suggested_chip_family TEXT,
    suggested_category TEXT,
    suggested_team TEXT,
    confidence_score REAL,
    reasoning TEXT,
    auto_applied INTEGER DEFAULT 0,
    triaged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_bugs_status ON bugs(status);
CREATE INDEX IF NOT EXISTS idx_bugs_severity ON bugs(severity);
CREATE INDEX IF NOT EXISTS idx_bugs_priority ON bugs(priority);
CREATE INDEX IF NOT EXISTS idx_bugs_source ON bugs(source);
CREATE INDEX IF NOT EXISTS idx_bugs_chip_family ON bugs(chip_family);
CREATE INDEX IF NOT EXISTS idx_bugs_component ON bugs(component);
CREATE INDEX IF NOT EXISTS idx_bugs_assignee ON bugs(assignee);
CREATE INDEX IF NOT EXISTS idx_bugs_created_at ON bugs(created_at);
CREATE INDEX IF NOT EXISTS idx_bugs_external_id ON bugs(external_id);

CREATE INDEX IF NOT EXISTS idx_comments_bug_id ON comments(bug_id);
CREATE INDEX IF NOT EXISTS idx_history_bug_id ON history(bug_id);
CREATE INDEX IF NOT EXISTS idx_relationships_source ON bug_relationships(source_bug_id);
CREATE INDEX IF NOT EXISTS idx_relationships_target ON bug_relationships(target_bug_id);
CREATE INDEX IF NOT EXISTS idx_triage_bug_id ON triage_results(bug_id);
"""


async def create_tables(db) -> None:
    """Create all database tables."""
    await db.executescript(SCHEMA_SQL)
    await db.commit()
