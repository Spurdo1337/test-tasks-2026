"""Command line interface for importing data and generating reports."""

from __future__ import annotations

import argparse
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    """Create the command line parser with the required input parameters."""

    parser = argparse.ArgumentParser(
        description=(
            "Load rooms and students into PostgreSQL, then build analytical "
            "reports and export them as JSON or XML."
        )
    )
    parser.add_argument(
        "--students",
        default="input_data/students.json",
        help=(
            "Path to the students JSON file. "
            "Defaults to input_data/students.json."
        ),
    )
    parser.add_argument(
        "--rooms",
        default="input_data/rooms.json",
        help=(
            "Path to the rooms JSON file. "
            "Defaults to input_data/rooms.json."
        ),
    )
    parser.add_argument(
        "--format",
        default="json",
        choices=("json", "xml"),
        help=(
            "Output format for the generated files. "
            "Defaults to json."
        ),
    )
    return parser


def validate_paths(students_path: str, rooms_path: str) -> tuple[Path, Path]:
    """Normalize file paths and fail early when input files are missing."""

    students = Path(students_path)
    rooms = Path(rooms_path)

    # The application should fail as early as possible when the CLI receives
    # a wrong path, because a missing source file makes the rest of the pipeline
    # useless.
    if not students.exists():
        raise FileNotFoundError(f"Students file does not exist: {students}")
    if not rooms.exists():
        raise FileNotFoundError(f"Rooms file does not exist: {rooms}")

    return students, rooms
