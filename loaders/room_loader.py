"""Loader for room entities."""

from __future__ import annotations

from pathlib import Path

from models.room import Room

from .base_loader import JsonLoader


class RoomLoader(JsonLoader):
    """Load rooms from a JSON file and convert them into domain objects."""

    @staticmethod
    def load(file_path: str | Path) -> list[Room]:
        """Parse a JSON array and convert each item into a Room instance."""

        raw_rooms = JsonLoader._read_json_array(file_path)
        return [Room.from_dict(item) for item in raw_rooms]
