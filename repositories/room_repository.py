"""Repository with SQL statements for the rooms table."""

from __future__ import annotations

from collections.abc import Sequence

import psycopg

from models.room import Room

from .base_repository import BaseRepository


class RoomRepository(BaseRepository):
    """Persist room objects using plain SQL statements."""

    UPSERT_SQL = """
        INSERT INTO rooms (id, name)
        VALUES (%s, %s)
        ON CONFLICT (id) DO UPDATE
        SET name = EXCLUDED.name
    """

    def bulk_upsert(self, connection: psycopg.Connection, rooms: Sequence[Room]) -> int:
        """Insert or update many rooms in a single transaction."""

        params = [(room.id, room.name) for room in rooms]
        self._executemany(connection, self.UPSERT_SQL, params)
        return len(params)
