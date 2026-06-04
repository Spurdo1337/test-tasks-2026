"""Repository with SQL statements for the students table."""

from __future__ import annotations

from collections.abc import Sequence

import psycopg

from models.student import Student

from .base_repository import BaseRepository


class StudentRepository(BaseRepository):
    """Persist student objects using plain SQL statements."""

    UPSERT_SQL = """
        INSERT INTO students (id, name, birthday, room_id, sex)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (id) DO UPDATE
        SET name = EXCLUDED.name,
            birthday = EXCLUDED.birthday,
            room_id = EXCLUDED.room_id,
            sex = EXCLUDED.sex
    """

    def bulk_upsert(self, connection: psycopg.Connection, students: Sequence[Student]) -> int:
        """Insert or update many students in a single transaction."""

        params = [
            (student.id, student.name, student.birthday, student.room_id, student.sex)
            for student in students
        ]
        self._executemany(connection, self.UPSERT_SQL, params)
        return len(params)
