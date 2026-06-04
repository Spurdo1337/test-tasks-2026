"""Shared functionality for JSON loaders."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from models.exceptions import DataFormatError


class JsonLoader:
    """Provide helper methods for reading and validating JSON files."""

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
