"""JSON exporter implementation."""

from __future__ import annotations

import json

from .base_exporter import BaseExporter


class JsonExporter(BaseExporter):
    """Serialize report data to JSON."""

    def export(self, data: dict[str, object], format_name: str = "json") -> str:
        """Serialize the object using pretty-printed JSON."""

        if format_name.lower() != "json":
            raise ValueError("JsonExporter can only handle the 'json' format.")
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)
