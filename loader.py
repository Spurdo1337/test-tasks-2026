"""Single loader that reads both input files and converts them to models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from models import DataFormatError, Room, Student


class DataLoader:
    """Read rooms and students from JSON files and build domain objects."""

    @staticmethod
    def _read_json_array(file_path: str | Path) -> list[Any]:
        """Read a JSON file and ensure that the top-level value is a list."""

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Input file does not exist: {path}")

        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise DataFormatError(f"Invalid JSON in file {path}: {exc}") from exc

        if not isinstance(content, list):
            raise DataFormatError(
                f"Expected a JSON array at the top level in file {path}."
            )

        return content

    def load_rooms(self, file_path: str | Path) -> list[Room]:
        """Load rooms from a JSON file."""

        raw_rooms = self._read_json_array(file_path)
        return [Room.from_dict(item) for item in raw_rooms]

    def load_students(self, file_path: str | Path) -> list[Student]:
        """Load students from a JSON file."""

        raw_students = self._read_json_array(file_path)
        return [Student.from_dict(item) for item in raw_students]

    def load(self, rooms_path: str | Path, students_path: str | Path) -> tuple[list[Room], list[Student]]:
        """Load both input files in one place and return ready-to-use objects."""

        rooms = self.load_rooms(rooms_path)
        students = self.load_students(students_path)
        return rooms, students
