"""XML exporter implementation."""

from __future__ import annotations

from xml.etree.ElementTree import Element, SubElement, tostring

from .base_exporter import BaseExporter


class XmlExporter(BaseExporter):
    """Serialize report data to XML."""

    def export(self, data: dict[str, object], format_name: str = "xml") -> str:
        """Serialize the object into a readable XML string."""

        if format_name.lower() != "xml":
            raise ValueError("XmlExporter can only handle the 'xml' format.")

        root = Element("report")

        # Convert each top-level report section into a separate XML node.
        for section_name, section_value in data.items():
            section = SubElement(root, section_name)

            if isinstance(section_value, list):
                for item in section_value:
                    item_node = SubElement(section, "item")
                    if isinstance(item, dict):
                        for key, value in item.items():
                            field = SubElement(item_node, key)
                            field.text = str(value)
                    else:
                        item_node.text = str(item)
            elif isinstance(section_value, dict):
                for key, value in section_value.items():
                    field = SubElement(section, key)
                    field.text = str(value)
            else:
                section.text = str(section_value)

        return tostring(root, encoding="unicode")
