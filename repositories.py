"""Repository layer with plain SQL for inserts and analytical queries."""

from __future__ import annotations

from collections.abc import Sequence

import psycopg

from models import Room, Student


class BaseRepository:
    """Provide a tiny helper for bulk SQL operations."""

    @staticmethod
    def _executemany(
        connection: psycopg.Connection,
        sql: str,
        params: Sequence[Sequence[object]],
    ) -> None:
        """Execute a statement for many rows inside the current transaction."""

        if not params:
            return

        with connection.cursor() as cursor:
            cursor.executemany(sql, params)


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


class ReportRepository:
    """Run reporting queries directly in PostgreSQL."""

    def get_rooms_with_student_count(self, connection: psycopg.Connection) -> list[dict]:
        """Return every room together with the number of students living there."""

        sql = """
            SELECT
                r.id AS room_id,
                r.name AS room_name,
                COUNT(s.id) AS students_count
            FROM rooms AS r
            LEFT JOIN students AS s
                ON s.room_id = r.id
            GROUP BY r.id, r.name
            ORDER BY r.id
        """

        with connection.cursor() as cursor:
            cursor.execute(sql)
            return list(cursor.fetchall())

    def get_rooms_with_smallest_average_age(
        self,
        connection: psycopg.Connection,
        limit: int = 5,
    ) -> list[dict]:
        """Return rooms with the smallest average age of students."""

        sql = """
            SELECT
                r.id AS room_id,
                r.name AS room_name,
                ROUND(AVG(EXTRACT(YEAR FROM AGE(CURRENT_DATE, s.birthday)))::numeric, 2)
                    AS average_age
            FROM rooms AS r
            JOIN students AS s
                ON s.room_id = r.id
            GROUP BY r.id, r.name
            ORDER BY average_age ASC, r.id ASC
            LIMIT %s
        """

        with connection.cursor() as cursor:
            cursor.execute(sql, (limit,))
            return list(cursor.fetchall())

    def get_rooms_with_largest_age_difference(
        self,
        connection: psycopg.Connection,
        limit: int = 5,
    ) -> list[dict]:
        """Return rooms with the largest age spread between students."""

        sql = """
            SELECT
                r.id AS room_id,
                r.name AS room_name,
                (
                    MAX(EXTRACT(YEAR FROM AGE(CURRENT_DATE, s.birthday)))
                    - MIN(EXTRACT(YEAR FROM AGE(CURRENT_DATE, s.birthday)))
                ) AS age_difference
            FROM rooms AS r
            JOIN students AS s
                ON s.room_id = r.id
            GROUP BY r.id, r.name
            ORDER BY age_difference DESC, r.id ASC
            LIMIT %s
        """

        with connection.cursor() as cursor:
            cursor.execute(sql, (limit,))
            return list(cursor.fetchall())

    def get_rooms_with_mixed_gender_students(
        self,
        connection: psycopg.Connection,
    ) -> list[dict]:
        """Return rooms where students of both sexes live."""

        sql = """
            SELECT
                r.id AS room_id,
                r.name AS room_name
            FROM rooms AS r
            JOIN students AS s
                ON s.room_id = r.id
            GROUP BY r.id, r.name
            HAVING COUNT(DISTINCT s.sex) > 1
            ORDER BY r.id
        """

        with connection.cursor() as cursor:
            cursor.execute(sql)
            return list(cursor.fetchall())
