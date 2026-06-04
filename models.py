"""Domain models and domain-level validation errors."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Literal


class DataValidationError(ValueError):
    """Raised when the source data is inconsistent with the database rules."""


class DataFormatError(ValueError):
    """Raised when the source JSON structure does not match expectations."""


Sex = Literal["M", "F"]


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


@dataclass(frozen=True, slots=True)
class Student:
    """Represents a single student from the input data set."""

    id: int
    name: str
    birthday: date
    room_id: int
    sex: Sex

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Student":
        """Build a Student instance from a dictionary loaded from JSON."""

        if not isinstance(data, dict):
            raise DataFormatError("Each student entry must be a JSON object.")

        try:
            student_id = int(data["id"])
            name = str(data["name"]).strip()
            birthday_raw = data["birthday"]
            room_id = int(data["room"])
            sex = str(data["sex"]).strip().upper()
        except KeyError as exc:
            raise DataFormatError(
                f"Missing required student field: {exc.args[0]}"
            ) from exc
        except (TypeError, ValueError) as exc:
            raise DataFormatError("Student fields have invalid types.") from exc

        if not name:
            raise DataFormatError(f"Student {student_id} has an empty name.")

        try:
            # The source JSON stores ISO 8601 timestamps, but only the date part
            # is needed because all analytical queries are based on age.
            birthday = datetime.fromisoformat(str(birthday_raw)).date()
        except ValueError as exc:
            raise DataFormatError(
                f"Student {student_id} has invalid birthday value: {birthday_raw!r}."
            ) from exc

        if sex not in {"M", "F"}:
            raise DataFormatError(
                f"Student {student_id} has invalid sex value: {sex!r}. Expected 'M' or 'F'."
            )

        return cls(
            id=student_id,
            name=name,
            birthday=birthday,
            room_id=room_id,
            sex=sex,  # type: ignore[arg-type]
        )
