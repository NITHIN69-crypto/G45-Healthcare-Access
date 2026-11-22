"""SQLite schema, migration, transaction and repository safety checks."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from backend.app.database.connection import connect, database_connection, initialize_database
from backend.app.database.repositories.research import ResearchRepository


EXPECTED_TABLES = {
    "datasets", "dataset_sources", "processing_jobs", "experiments", "preprocessing_runs",
    "model_versions", "cluster_profiles", "cluster_prevalence", "evaluation_metrics",
    "validation_runs", "district_statistics", "intervention_profiles", "reports", "audit_events",
}


class SQLiteDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="g45-sqlite-test-")
        self.path = Path(self.temp.name) / "isolated.sqlite3"
        self.assertEqual(len(initialize_database(self.path)), 1)

    def tearDown(self):
        self.temp.cleanup()

    def test_migration_creates_all_14_entities_and_is_idempotent(self):
        self.assertEqual(initialize_database(self.path), [])
        with database_connection(self.path) as connection:
            actual = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertTrue(EXPECTED_TABLES.issubset(actual))
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
            indexes = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='index'")}
            self.assertIn("ix_district_statistics_code", indexes)
            self.assertIn("ix_processing_job_dataset_created", indexes)

    def test_foreign_keys_and_unique_constraints_are_enforced(self):
        with database_connection(self.path) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO dataset_sources(dataset_id,source_key,source_name,survey_period,source_description) VALUES(?,?,?,?,?)", (999, "source", "source", "2025", "test"))
            connection.execute("INSERT INTO datasets(name,version,survey_name,survey_year,geography,record_count,eligible_count,status,quality_summary) VALUES(?,?,?,?,?,?,?,?,?)", ("test", "1", "survey", "2025", "region", 1, 1, "reviewed", "{}"))
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO datasets(name,version,survey_name,survey_year,geography,record_count,eligible_count,status,quality_summary) VALUES(?,?,?,?,?,?,?,?,?)", ("test", "1", "survey", "2025", "region", 1, 1, "reviewed", "{}"))

    def test_explicit_transaction_rolls_back_on_error(self):
        with self.assertRaises(RuntimeError):
            with database_connection(self.path) as connection:
                connection.execute("INSERT INTO datasets(name,version,survey_name,survey_year,geography,record_count,eligible_count,status,quality_summary) VALUES(?,?,?,?,?,?,?,?,?)", ("rollback", "1", "survey", "2025", "region", 1, 1, "reviewed", "{}"))
                raise RuntimeError("force rollback")
        with database_connection(self.path) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM datasets").fetchone()[0], 0)

    def test_repository_uses_values_as_parameters(self):
        with database_connection(self.path) as connection:
            connection.execute("INSERT INTO datasets(name,version,survey_name,survey_year,geography,record_count,eligible_count,status,quality_summary) VALUES(?,?,?,?,?,?,?,?,?)", ("safe", "1", "survey", "2025", "region", 1, 1, "reviewed", "{}"))
            self.assertIsNone(ResearchRepository(connection).district("' OR 1=1 --"))

    def test_parameterized_create_update_and_read(self):
        with database_connection(self.path) as connection:
            cursor = connection.execute("INSERT INTO datasets(name,version,survey_name,survey_year,geography,record_count,eligible_count,status,quality_summary) VALUES(?,?,?,?,?,?,?,?,?)", ("crud", "1", "survey", "2025", "region", 1, 1, "reviewed", "{}"))
            connection.execute("UPDATE datasets SET record_count = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?", (2, cursor.lastrowid))
            self.assertEqual(ResearchRepository(connection).dataset_list()[0].record_count, 2)


if __name__ == "__main__":
    unittest.main()
