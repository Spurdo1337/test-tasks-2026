"""Serialization helpers for generated report blocks."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from xml.etree.ElementTree import Element, SubElement, tostring


class BaseExporter(ABC):
    """Define a minimal interface for all exporter implementations."""

    @abstractmethod
    def export(self, data: object, format_name: str) -> str:
        """Serialize a Python object into a textual representation."""


class JsonExporter(BaseExporter):
    """Serialize report data to JSON."""

    def export(self, data: object, format_name: str = "json") -> str:
        """Serialize the object using pretty-printed JSON."""

        if format_name.lower() != "json":
            raise ValueError("JsonExporter can only handle the 'json' format.")
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)


class XmlExporter(BaseExporter):
    """Serialize report data to XML."""

    def export(self, data: object, format_name: str = "xml") -> str:
        """Serialize the object into a readable XML string."""

        if format_name.lower() != "xml":
            raise ValueError("XmlExporter can only handle the 'xml' format.")

        root = Element("report")

        # Convert each top-level report section into a separate XML node.
        if isinstance(data, dict):
            items = data.items()
        else:
            items = [("value", data)]

        for section_name, section_value in items:
            section = SubElement(root, str(section_name))

            if isinstance(section_value, list):
                for item in section_value:
                    item_node = SubElement(section, "item")
                    if isinstance(item, dict):
                        for key, value in item.items():
                            field = SubElement(item_node, str(key))
                            field.text = str(value)
                    else:
                        item_node.text = str(item)
            elif isinstance(section_value, dict):
                for key, value in section_value.items():
                    field = SubElement(section, str(key))
                    field.text = str(value)
            else:
                section.text = str(section_value)

        return tostring(root, encoding="unicode")
