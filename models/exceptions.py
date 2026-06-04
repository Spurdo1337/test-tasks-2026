"""Domain-level exceptions used while parsing and validating input data."""

from __future__ import annotations


class DataValidationError(ValueError):
    """Raised when the source JSON contains invalid or inconsistent data."""


class DataFormatError(ValueError):
    """Raised when the JSON document structure does not match expectations."""
