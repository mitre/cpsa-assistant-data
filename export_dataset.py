#!/usr/bin/env python3
# © 2026 The MITRE Corporation. All Rights Reserved.

"""Export CPSA data points and a consistent SQLite snapshot using only stdlib."""

from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile


ROOT = Path(__file__).resolve().parent
GENERATOR = "data-for-release/export_dataset.py"
FORMAT_VERSION = 1
COPYRIGHT = "© 2026 The MITRE Corporation. All Rights Reserved."
REQUIRED_COLUMNS = {
    "protocols": {"id", "name", "defprotocol"},
    "queries": {"id", "protocol_id", "defgoal", "cpsa_analysis", "shapes"},
    "suggestions": {"id", "query_id", "modify_protocol", "reward", "score"},
}


def write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_database(connection: sqlite3.Connection) -> None:
    for table, required in REQUIRED_COLUMNS.items():
        columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        missing = required - columns
        if missing:
            raise ValueError(f"Table {table!r} is missing columns: {', '.join(sorted(missing))}")
    integrity = [row[0] for row in connection.execute("PRAGMA integrity_check")]
    if integrity != ["ok"]:
        raise ValueError(f"SQLite integrity check failed: {integrity}")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Database contains foreign-key violations.")
    # Also check databases whose schema does not declare foreign-key constraints.
    for table, parent, foreign_key in (
        ("queries", "protocols", "protocol_id"),
        ("suggestions", "queries", "query_id"),
    ):
        orphan = connection.execute(
            f"SELECT child.id FROM {table} child LEFT JOIN {parent} parent "
            f"ON child.{foreign_key} = parent.id WHERE parent.id IS NULL LIMIT 1"
        ).fetchone()
        if orphan:
            raise ValueError(f"Orphan row in {table}: id={orphan[0]}")


def decode_list(row: dict, field: str, table: str) -> dict:
    """Expose JSON arrays as arrays; original serialized text stays in SQLite."""
    result = dict(row)
    if result[field] is None:
        return result
    try:
        result[field] = json.loads(result[field])
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid JSON in {table}.{field} for id={row['id']}") from error
    if not isinstance(result[field], list):
        raise ValueError(f"Expected an array in {table}.{field} for id={row['id']}")
    return result


def create_release(source: Path, release: Path) -> dict:
    release.mkdir()
    snapshot = release / "protocol_seeds.db"
    # The backup API captures committed data, including WAL contents, without
    # editing the source or copying a possibly inconsistent live database file.
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
        with closing(sqlite3.connect(snapshot)) as copy:
            original.backup(copy)

    with closing(sqlite3.connect(snapshot)) as connection:
        connection.row_factory = sqlite3.Row
        check_database(connection)
        protocols = {
            row["id"]: dict(row)
            for row in connection.execute("SELECT * FROM protocols ORDER BY id")
        }
        goals = {
            row["id"]: decode_list(dict(row), "shapes", "queries")
            for row in connection.execute("SELECT * FROM queries ORDER BY id")
        }
        point_directory = release / "datapoints"
        point_directory.mkdir()
        files = []
        for row in connection.execute("SELECT * FROM suggestions ORDER BY id"):
            suggestion = decode_list(dict(row), "modify_protocol", "suggestions")
            goal = goals[suggestion["query_id"]]
            protocol = protocols[goal["protocol_id"]]
            point_id = f"p{protocol['id']}-g{goal['id']}-s{suggestion['id']}"
            filename = f"datapoints/{point_id}.json"
            write_json(release / filename, {
                "_copyright": COPYRIGHT,
                "format_version": FORMAT_VERSION,
                "datapoint_id": point_id,
                "protocol": protocol,
                "goal": goal,
                "suggestion": suggestion,
            })
            files.append({"path": filename, "sha256": sha256(release / filename)})

        schema = f"-- {COPYRIGHT}\n\n" + "\n\n".join(
            row[0].rstrip(";") + ";"
            for row in connection.execute(
                "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL "
                "AND name NOT LIKE 'sqlite_%' ORDER BY type, name"
            )
        ) + "\n"
        (release / "schema.sql").write_text(schema, encoding="utf-8")
        counts = {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                  for table in REQUIRED_COLUMNS}

    manifest = {
        "_copyright": COPYRIGHT,
        "format_version": FORMAT_VERSION,
        "generator": GENERATOR,
        "source_filename": source.name,
        "counts": {**counts, "datapoints": len(files)},
        "sqlite": {"path": snapshot.name, "sha256": sha256(snapshot)},
        "schema": {"path": "schema.sql", "sha256": sha256(release / "schema.sql")},
        "datapoints": files,
    }
    write_json(release / "manifest.json", manifest)
    return manifest


def export_database(database: Path, output: Path, *, replace: bool = False) -> dict:
    source = database.expanduser().resolve(strict=True)
    if not source.is_file():
        raise ValueError("Input database must be a file.")
    output = output.expanduser().absolute()
    if output.is_symlink():
        raise ValueError("Output directory must not be a symbolic link.")
    output = output.resolve()
    if source.is_relative_to(output):
        raise ValueError("Input database must be outside the output directory.")
    if output.exists():
        if not replace:
            raise ValueError(f"Output already exists: {output}. Use --replace to regenerate it.")
        try:
            previous = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ValueError("--replace requires an output directory created by this exporter.") from error
        if previous.get("generator") != GENERATOR:
            raise ValueError("Refusing to replace a directory created by another tool.")

    output.parent.mkdir(parents=True, exist_ok=True)
    # Nothing in an existing release is touched until the new export succeeds.
    with tempfile.TemporaryDirectory(prefix=f".{output.name}-export-", dir=output.parent) as staging:
        staging = Path(staging)
        prepared = staging / "release"
        manifest = create_release(source, prepared)
        previous_path = staging / "previous"
        if output.exists():
            output.rename(previous_path)
        try:
            prepared.rename(output)
        except OSError:
            if previous_path.exists():
                previous_path.rename(output)
            raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="Input CPSA SQLite database (read-only).")
    parser.add_argument("--output", type=Path, default=ROOT / "datasets" / "seeds",
                        help="Dedicated generated release directory; default: datasets/seeds beside this script.")
    parser.add_argument("--replace", action="store_true",
                        help="Replace an entire previously generated release directory after a successful export.")
    args = parser.parse_args()
    try:
        manifest = export_database(args.db, args.output, replace=args.replace)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Export failed: {error}\n")
    print(f"Exported {manifest['counts']['datapoints']} data points to {args.output.expanduser().resolve()}")
    print(f"Counts: {manifest['counts']}")
    print("Included SQLite snapshot, schema.sql, and manifest.json. No metrics or analyses were recomputed.")


if __name__ == "__main__":
    main()
