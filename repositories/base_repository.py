"""Shared helpers for repositories that execute SQL statements."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg


class BaseRepository:
    """Provide a tiny helper for bulk SQL operations."""

    @staticmethod
    def _executemany(
        connection: psycopg.Connection,
        sql: str,
        params: Sequence[Sequence[Any]],
    ) -> None:
        """Execute a statement for many rows inside the current transaction."""

        if not params:
            return

        with connection.cursor() as cursor:
            cursor.executemany(sql, params)
