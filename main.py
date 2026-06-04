"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg

from cli import build_parser, validate_paths
from config import load_settings
from db.connection import DatabaseConnection
from exporters.json_exporter import JsonExporter
from exporters.xml_exporter import XmlExporter
from models.exceptions import DataFormatError, DataValidationError
from services.import_service import ImportService
from services.report_service import ReportService

OUTPUT_FILES = {
    "rooms_with_student_count": "rooms_student_count",
    "rooms_with_smallest_average_age": "rooms_smallest_avg_age",
    "rooms_with_largest_age_difference": "rooms_largest_age_diff",
    "rooms_with_mixed_gender_students": "rooms_mixed_sex",
}


def select_exporter(format_name: str):
    """Return the exporter instance that matches the requested output format."""

    if format_name.lower() == "json":
        return JsonExporter()
    if format_name.lower() == "xml":
        return XmlExporter()
    raise ValueError(f"Unsupported export format: {format_name}")


def default_output_dir() -> Path:
    """Return the directory where generated files will be stored."""

    return Path("output_data")


def clear_output_directory(output_dir: Path) -> None:
    """Remove old generated files so every run produces a fresh result set."""

    output_dir.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.json", "*.xml"):
        for file_path in output_dir.glob(pattern):
            if file_path.is_file():
                file_path.unlink()


def write_output(text: str, output_path: Path) -> None:
    """Write serialized text to the selected destination file."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Run the full application workflow."""

    parser = build_parser()
    args = parser.parse_args(argv)

    students_path, rooms_path = validate_paths(args.students, args.rooms)

    settings = load_settings()
    db = DatabaseConnection(settings)
    exporter = select_exporter(args.format)
    output_dir = default_output_dir()

    try:
        # Step 1: load the source files into PostgreSQL.
        import_service = ImportService(db)
        import_service.import_data(
            rooms_path=rooms_path,
            students_path=students_path,
        )

        # Step 2: build the analytical report blocks directly from SQL queries.
        report_service = ReportService(db)
        report_blocks = report_service.build_reports()

        # Step 3: make sure the output directory contains only the current run.
        clear_output_directory(output_dir)

        # Step 4: serialize each query result into its own file.
        for section_name, section_data in report_blocks.items():
            file_stem = OUTPUT_FILES[section_name]
            output_path = output_dir / f"{file_stem}.{args.format.lower()}"
            write_output(exporter.export(section_data, args.format), output_path)

        return 0
    except (FileNotFoundError, DataFormatError, DataValidationError) as exc:
        # These are expected user-facing problems, so we print a clear message
        # and return a non-zero exit code.
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except psycopg.Error as exc:
        # PostgreSQL errors should also be reported cleanly because they usually
        # indicate a connection issue or a schema/data mismatch.
        print(f"Database error: {exc}", file=sys.stderr)
        return 2
    finally:
        # The connection is closed even when an error happens in the middle of
        # the workflow.
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
