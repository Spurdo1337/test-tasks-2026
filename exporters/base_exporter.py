"""Base exporter that delegates to a concrete serialization format."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseExporter(ABC):
    """Define a minimal interface for all exporters."""

    @abstractmethod
    def export(self, data: dict[str, object], format_name: str) -> str:
        """Serialize a Python object into a text representation."""
