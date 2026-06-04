"""Repository that contains all analytical SQL queries for the task."""

from __future__ import annotations

import psycopg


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
