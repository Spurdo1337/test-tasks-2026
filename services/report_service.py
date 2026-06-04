"""Service that prepares analytical reports for export."""

from __future__ import annotations

from db.connection import DatabaseConnection
from repositories.report_repository import ReportRepository


class ReportService:
    """Fetch all requested reports from the database."""

    def __init__(
        self,
        db: DatabaseConnection,
        report_repository: ReportRepository | None = None,
    ) -> None:
        # The database wrapper is shared with the rest of the application so the
        # service can reuse the same connection and transaction policy.
        self._db = db
        self._report_repository = report_repository or ReportRepository()

    def build_reports(self) -> dict[str, list[dict]]:
        """Collect all report blocks in a dictionary keyed by section name.

        The important part is that the analytical calculations stay inside
        PostgreSQL. The Python layer only orchestrates the queries and collects
        the returned rows.
        """

        connection = self._db.connect()

        # Each block is produced by a separate SQL query so the database does
        # all aggregation, sorting, filtering, and arithmetic work.
        return {
            "rooms_with_student_count": self._report_repository.get_rooms_with_student_count(connection),
            "rooms_with_smallest_average_age": self._report_repository.get_rooms_with_smallest_average_age(connection),
            "rooms_with_largest_age_difference": self._report_repository.get_rooms_with_largest_age_difference(connection),
            "rooms_with_mixed_gender_students": self._report_repository.get_rooms_with_mixed_gender_students(connection),
        }
