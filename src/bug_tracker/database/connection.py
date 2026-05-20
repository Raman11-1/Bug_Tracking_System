"""Database connection management."""

import aiosqlite
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager
import json

from .schema import create_tables


class Database:
    """Async SQLite database wrapper."""

    def __init__(self, db_path: str = "data/bug_tracker.db"):
        self.db_path = Path(db_path)
        self._connection: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        """Establish database connection."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(
            self.db_path,
            timeout=60.0,
            isolation_level=None  # Autocommit mode
        )
        self._connection.row_factory = aiosqlite.Row
        await self._connection.execute("PRAGMA journal_mode = WAL")
        await self._connection.execute("PRAGMA busy_timeout = 60000")
        await self._connection.execute("PRAGMA synchronous = NORMAL")
        await self._connection.execute("PRAGMA foreign_keys = ON")
        await create_tables(self._connection)

    async def disconnect(self) -> None:
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None

    @property
    def connection(self) -> aiosqlite.Connection:
        """Get active connection."""
        if not self._connection:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self._connection

    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a single query."""
        return await self.connection.execute(query, params)

    async def executemany(self, query: str, params_list: list[tuple]) -> aiosqlite.Cursor:
        """Execute query with multiple parameter sets."""
        return await self.connection.executemany(query, params_list)

    async def executescript(self, script: str) -> None:
        """Execute multiple SQL statements."""
        await self.connection.executescript(script)

    async def commit(self) -> None:
        """Commit current transaction."""
        await self.connection.commit()

    async def rollback(self) -> None:
        """Rollback current transaction."""
        await self.connection.rollback()

    async def fetchone(self, query: str, params: tuple = ()) -> Optional[dict]:
        """Execute query and fetch one result."""
        cursor = await self.execute(query, params)
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        """Execute query and fetch all results."""
        cursor = await self.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def insert(self, table: str, data: dict) -> str:
        """Insert a row and return the ID."""
        columns = ", ".join(data.keys())
        placeholders = ", ".join("?" * len(data))
        values = []
        for v in data.values():
            if isinstance(v, (list, dict)):
                values.append(json.dumps(v))
            else:
                values.append(v)

        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        await self.execute(query, tuple(values))
        return data.get("id", "")

    async def update(self, table: str, id: str, data: dict) -> bool:
        """Update a row by ID."""
        if not data:
            return False

        set_clause = ", ".join(f"{k} = ?" for k in data.keys())
        values = []
        for v in data.values():
            if isinstance(v, (list, dict)):
                values.append(json.dumps(v))
            else:
                values.append(v)
        values.append(id)

        query = f"UPDATE {table} SET {set_clause} WHERE id = ?"
        cursor = await self.execute(query, tuple(values))
        return cursor.rowcount > 0

    async def delete(self, table: str, id: str) -> bool:
        """Delete a row by ID."""
        query = f"DELETE FROM {table} WHERE id = ?"
        cursor = await self.execute(query, (id,))
        return cursor.rowcount > 0

    async def count(self, table: str, where: str = "", params: tuple = ()) -> int:
        """Count rows in a table."""
        query = f"SELECT COUNT(*) as count FROM {table}"
        if where:
            query += f" WHERE {where}"
        result = await self.fetchone(query, params)
        return result["count"] if result else 0


@asynccontextmanager
async def get_db_connection(db_path: str = "data/bug_tracker.db"):
    """Context manager for database connections - creates fresh connection each time."""
    db = Database(db_path)
    await db.connect()
    try:
        yield db
    finally:
        await db.disconnect()


# Legacy support - but creates new connection each time
async def get_database(db_path: str = "data/bug_tracker.db") -> Database:
    """Get a new database connection."""
    db = Database(db_path)
    await db.connect()
    return db


async def close_database() -> None:
    """No-op for compatibility."""
    pass
