"""Database connection wrapper built on top of psycopg."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from config import Settings


class DatabaseConnection:
    """Manage a single PostgreSQL connection for application services."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._connection: psycopg.Connection | None = None

    def connect(self) -> psycopg.Connection:
        """Create a connection on demand and reuse it afterwards."""

        # The connection is created lazily because the application may start
        # before the PostgreSQL container becomes available.
        if self._connection is None or self._connection.closed:
            self._connection = psycopg.connect(
                dbname=self._settings.db_name,
                user=self._settings.db_user,
                password=self._settings.db_password,
                host=self._settings.db_host,
                port=self._settings.db_port,
                row_factory=dict_row,
            )
        return self._connection

    @contextmanager
    def cursor(self) -> Iterator[psycopg.Cursor]:
        """Yield a cursor and make sure it gets closed afterwards."""

        connection = self.connect()
        cursor = connection.cursor()
        try:
            yield cursor
            # Commit after successful cursor use so simple queries are persisted.
            connection.commit()
        except Exception:
            # Roll back to keep the database consistent after any failure.
            connection.rollback()
            raise
        finally:
            cursor.close()

    @contextmanager
    def transaction(self) -> Iterator[psycopg.Connection]:
        """Provide an explicit transaction boundary for multi-step operations."""

        connection = self.connect()
        with connection.transaction():
            yield connection

    def close(self) -> None:
        """Close the underlying database connection if it exists."""

        if self._connection is not None and not self._connection.closed:
            self._connection.close()
            self._connection = None
