# © 2026 The MITRE Corporation. All Rights Reserved.

import hashlib
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from export_dataset import COPYRIGHT, export_database


@contextmanager
def database(path):
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            yield connection


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source.db"
        self.output = self.root / "release"
        with database(self.source) as db:
            db.executescript("""
                CREATE TABLE protocols (id INTEGER PRIMARY KEY, name TEXT, defprotocol TEXT, augmented_from TEXT);
                CREATE TABLE queries (id INTEGER PRIMARY KEY, protocol_id INTEGER, defgoal TEXT, cpsa_analysis TEXT, shapes TEXT);
                CREATE TABLE suggestions (id INTEGER PRIMARY KEY, query_id INTEGER, modify_protocol TEXT, rationale TEXT, reward REAL, score REAL);
                INSERT INTO protocols VALUES (1, 'protocol α', '(defprotocol p basic\n  ...)', NULL);
                INSERT INTO protocols VALUES (2, 'without goal', 'other protocol', NULL);
                INSERT INTO queries VALUES (1, 1, 'goal one', 'analysis\nα', '[{"message_flow": ["send → recv"]}]');
                INSERT INTO queries VALUES (2, 1, 'goal two', '', NULL);
                INSERT INTO suggestions VALUES (1, 1, '[{"role":"init","message_locn":0,"modified_message":"(enc n k)"}]', 'repair α', 1.0, 1.0);
                INSERT INTO suggestions VALUES (2, 1, '[]', NULL, 0.5, -1.0);
                INSERT INTO suggestions VALUES (3, 2, '[]', '', NULL, NULL);
            """)

    def test_all_triples_and_values_survive_export(self):
        before = self.source.read_bytes()
        manifest = export_database(self.source, self.output)
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(manifest["counts"], {"protocols": 2, "queries": 2, "suggestions": 3, "datapoints": 3})
        with database(self.source) as original, database(self.output / "protocol_seeds.db") as snapshot:
            for table in ("protocols", "queries", "suggestions"):
                self.assertEqual(original.execute(f"SELECT * FROM {table} ORDER BY id").fetchall(),
                                 snapshot.execute(f"SELECT * FROM {table} ORDER BY id").fetchall())
        points = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((self.output / "datapoints").glob("*.json"))]
        self.assertEqual(manifest["_copyright"], COPYRIGHT)
        self.assertTrue(all(p["_copyright"] == COPYRIGHT for p in points))
        self.assertEqual([(p["protocol"]["id"], p["goal"]["id"], p["suggestion"]["id"]) for p in points],
                         [(1, 1, 1), (1, 1, 2), (1, 2, 3)])
        self.assertEqual(points[0]["goal"]["shapes"], [{"message_flow": ["send → recv"]}])
        self.assertEqual(points[0]["suggestion"]["modify_protocol"][0]["message_locn"], 0)
        self.assertEqual(points[1]["suggestion"]["reward"], 0.5)
        self.assertEqual(points[1]["suggestion"]["score"], -1)
        self.assertIsNone(points[2]["suggestion"]["score"])
        self.assertIsNone(points[2]["goal"]["shapes"])
        for item in [*manifest["datapoints"], manifest["sqlite"], manifest["schema"]]:
            self.assertEqual(hashlib.sha256((self.output / item["path"]).read_bytes()).hexdigest(), item["sha256"])
        with database(":memory:") as db:
            db.executescript((self.output / "schema.sql").read_text())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM suggestions").fetchone()[0], 0)

    def test_repeated_exports_have_identical_json(self):
        export_database(self.source, self.output)
        before = {p.name: p.read_bytes() for p in (self.output / "datapoints").glob("*.json")}
        export_database(self.source, self.output, replace=True)
        self.assertEqual(before, {p.name: p.read_bytes() for p in (self.output / "datapoints").glob("*.json")})
        with self.assertRaisesRegex(ValueError, "already exists"):
            export_database(self.source, self.output)

    def test_failed_replacement_preserves_existing_release(self):
        export_database(self.source, self.output)
        before = (self.output / "manifest.json").read_bytes()
        with database(self.source) as db:
            db.execute("UPDATE queries SET shapes = 'invalid' WHERE id = 1")
        with self.assertRaisesRegex(ValueError, "Invalid JSON"):
            export_database(self.source, self.output, replace=True)
        self.assertEqual((self.output / "manifest.json").read_bytes(), before)

    def test_orphan_is_rejected_without_partial_output(self):
        with database(self.source) as db:
            db.execute("UPDATE suggestions SET query_id = 999 WHERE id = 1")
        with self.assertRaisesRegex(ValueError, "Orphan"):
            export_database(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_refuses_unrelated_destination_or_source_inside_output(self):
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError, "created by this exporter"):
            export_database(self.source, self.output, replace=True)
        with self.assertRaisesRegex(ValueError, "outside the output"):
            export_database(self.source, self.root, replace=True)

    def test_missing_input_does_not_create_empty_database(self):
        missing = self.root / "missing.db"
        with self.assertRaises(FileNotFoundError):
            export_database(missing, self.output)
        self.assertFalse(missing.exists())

    def test_wal_committed_rows_are_in_snapshot(self):
        with database(self.source) as writer:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("INSERT INTO suggestions VALUES (4, 2, '[]', 'in WAL', 1, 1)")
            writer.commit()
            self.assertTrue(Path(str(self.source) + "-wal").exists())
            manifest = export_database(self.source, self.output)
            self.assertEqual(manifest["counts"]["datapoints"], 4)


if __name__ == "__main__":
    unittest.main()
