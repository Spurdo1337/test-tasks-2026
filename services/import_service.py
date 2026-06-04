"""High-level service for loading rooms and students into PostgreSQL."""

from __future__ import annotations

from pathlib import Path

from db.connection import DatabaseConnection
from loaders.room_loader import RoomLoader
from loaders.student_loader import StudentLoader
from models.exceptions import DataValidationError
from repositories.room_repository import RoomRepository
from repositories.student_repository import StudentRepository


class ImportService:
    """Coordinate file loading, validation, and database persistence."""

    def __init__(
        self,
        db: DatabaseConnection,
        room_loader: RoomLoader | None = None,
        student_loader: StudentLoader | None = None,
        room_repository: RoomRepository | None = None,
        student_repository: StudentRepository | None = None,
    ) -> None:
        self._db = db
        self._room_loader = room_loader or RoomLoader()
        self._student_loader = student_loader or StudentLoader()
        self._room_repository = room_repository or RoomRepository()
        self._student_repository = student_repository or StudentRepository()

    def import_data(self, rooms_path: str | Path, students_path: str | Path) -> dict[str, int]:
        """Load source files, validate relations, and save everything to PostgreSQL."""

        rooms = self._room_loader.load(rooms_path)
        students = self._student_loader.load(students_path)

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
