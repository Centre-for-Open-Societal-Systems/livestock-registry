"""The data fix that takes the Audit Log screen out of a database an earlier release seeded."""
import os
import unittest
from pathlib import Path
from uuid import uuid4

import pytest

sqlalchemy = pytest.importorskip("sqlalchemy")

SQL = (Path(__file__).resolve().parents[1] / "src/openg2p_registry_livestock_extension/meta_data/data-fixes"
       / "retire_audit_log.sql").read_text(encoding="utf-8")
URL = os.environ.get("FARMER_TEST_DATABASE_URL", "")
AUDIT = "6a3699f0-4b17-5d0d-b8b3-4822bfdab7aa"
# table -> (key column, the Audit Log's row, a row that must stay)
METADATA = {
    "g2p_register_ui_tab_sections": ("tab_section_id", "0083d17f-86f0-5b7b-a14b-b98c8d58035f", "other-binding"),
    "g2p_register_ui_tabs": ("tab_id", "livestock_import_batch_tab", "other_tab"),
    "g2p_register_sections": ("section_id", "livestock_audit_log_details_section_01", "other_section"),
    "g2p_register_schemas": ("register_id", AUDIT, "other-register"),
    "g2p_register_definitions": ("register_id", AUDIT, "other-register"),
}


@unittest.skipUnless(URL.startswith("postgresql"), "Requires disposable PostgreSQL")
class RetireAuditLogTests(unittest.TestCase):
    def setUp(self):
        url, schema = URL.replace("+asyncpg", "+psycopg2"), "retire_audit_test_" + uuid4().hex
        control = sqlalchemy.create_engine(url, isolation_level="AUTOCOMMIT")
        with control.connect() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        self.db = sqlalchemy.create_engine(url, isolation_level="AUTOCOMMIT",
                                           connect_args={"options": f"-csearch_path={schema}"})

        def drop():
            self.db.dispose()
            with control.connect() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA "{schema}" CASCADE')
            control.dispose()

        self.addCleanup(drop)
        with self.db.connect() as connection:
            for table, (column, _, _) in METADATA.items():
                connection.exec_driver_sql(f"CREATE TABLE {table} ({column} VARCHAR PRIMARY KEY)")
            connection.exec_driver_sql("CREATE TABLE g2p_register_audit_logs (changes TEXT)")

    def rows(self):
        with self.db.connect() as connection:
            return {table: sorted(connection.exec_driver_sql(f"SELECT {column} FROM {table}").scalars())
                    for table, (column, _, _) in METADATA.items()}

    def run_fix(self):
        with self.db.connect() as connection:
            connection.exec_driver_sql(SQL)

    def test_an_existing_database_loses_only_the_audit_log_screen_and_can_run_it_again(self):
        with self.db.connect() as connection:
            for table, (column, audit, other) in METADATA.items():
                connection.exec_driver_sql(f"INSERT INTO {table} VALUES ('{audit}'), ('{other}')")
            connection.exec_driver_sql("INSERT INTO g2p_register_audit_logs VALUES ('kept')")
        for _ in range(2):
            self.run_fix()
            self.assertEqual(self.rows(), {table: [other] for table, (_, _, other) in METADATA.items()})
        with self.db.connect() as connection:
            self.assertEqual(list(connection.exec_driver_sql(
                "SELECT changes FROM g2p_register_audit_logs").scalars()), ["kept"])

    def test_a_fresh_install_has_nothing_to_delete(self):
        self.run_fix()
        self.assertEqual(self.rows(), {table: [] for table in METADATA})
