"""Loader for student entities."""

from __future__ import annotations

from pathlib import Path

from models.student import Student

from .base_loader import JsonLoader


class StudentLoader(JsonLoader):
    """Load students from a JSON file and convert them into domain objects."""

    @staticmethod
    def load(file_path: str | Path) -> list[Student]:
        """Parse a JSON array and convert each item into a Student instance."""

        raw_students = JsonLoader._read_json_array(file_path)
        return [Student.from_dict(item) for item in raw_students]
