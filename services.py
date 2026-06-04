"""High-level services for importing data and building reports."""

from __future__ import annotations

from pathlib import Path

from db.connection import DatabaseConnection
from loader import DataLoader
from models import DataValidationError
from repositories import ReportRepository, RoomRepository, StudentRepository


class ImportService:
    """Coordinate file loading, validation, and database persistence."""

    def __init__(
        self,
        db: DatabaseConnection,
        data_loader: DataLoader | None = None,
        room_repository: RoomRepository | None = None,
        student_repository: StudentRepository | None = None,
    ) -> None:
        self._db = db
        self._data_loader = data_loader or DataLoader()
        self._room_repository = room_repository or RoomRepository()
        self._student_repository = student_repository or StudentRepository()

    def import_data(self, rooms_path: str | Path, students_path: str | Path) -> dict[str, int]:
        """Load source files, validate relations, and save everything to PostgreSQL."""

        rooms, students = self._data_loader.load(rooms_path, students_path)

        # Build a quick lookup set to validate that every student references an existing room.
        room_ids = {room.id for room in rooms}
        missing_room_ids = sorted({student.room_id for student in students} - room_ids)
        if missing_room_ids:
            raise DataValidationError(
                "Students reference rooms that are missing from the rooms file: "
                + ", ".join(map(str, missing_room_ids))
            )

        # Run both inserts inside one database transaction to keep the import atomic.
        with self._db.transaction() as connection:
            rooms_saved = self._room_repository.bulk_upsert(connection, rooms)
            students_saved = self._student_repository.bulk_upsert(connection, students)

        return {
            "rooms_loaded": rooms_saved,
            "students_loaded": students_saved,
        }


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
