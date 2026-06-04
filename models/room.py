"""Room domain model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .exceptions import DataFormatError


@dataclass(frozen=True, slots=True)
class Room:
    """Represents a single room from the input data set."""

    id: int
    name: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Room":
        """Build a Room instance from a dictionary loaded from JSON."""

        if not isinstance(data, dict):
            raise DataFormatError("Each room entry must be a JSON object.")

        try:
            room_id = int(data["id"])
            name = str(data["name"]).strip()
        except KeyError as exc:
            raise DataFormatError(f"Missing required room field: {exc.args[0]}") from exc
        except (TypeError, ValueError) as exc:
            raise DataFormatError("Room fields have invalid types.") from exc

        if not name:
            raise DataFormatError(f"Room {room_id} has an empty name.")

        return cls(id=room_id, name=name)
