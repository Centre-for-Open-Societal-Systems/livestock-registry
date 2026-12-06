"""The schema compatibility script runs one SQL command per execute call.

asyncpg prepares every statement it is given, and a prepared statement holds
one SQL command only. The startup migration failed with "cannot insert multiple
commands into a prepared statement" once the script had a second DO block, so
the later blocks (the optional Farmer reference uid) never ran.
"""

import asyncio
import importlib
import os
import unittest
from uuid import uuid4

PACKAGE = os.environ.get("REGISTRY_EXTENSION_MODULE", "openg2p_registry_livestock_extension")
compat = importlib.import_module(PACKAGE + ".schema_compat")


class _Connection:
    def __init__(self, executed):
        self.executed = executed

    async def execute(self, clause):
        self.executed.append(str(clause))


class _Begin:
    def __init__(self, executed):
        self.executed = executed

    async def __aenter__(self):
        return _Connection(self.executed)

    async def __aexit__(self, *exc):
        return False


class _Engine:
    def __init__(self):
        self.executed = []

    def begin(self):
        return _Begin(self.executed)


def _single_command(statement):
    return compat.split_statements(statement) == [statement]


def test_split_keeps_dollar_quoted_bodies_whole():
    sql = (
        "-- leading comment; with a semicolon\n"
        "DO $a$ BEGIN PERFORM 1; PERFORM 'x;y'; END; $a$;\n"
        "/* block; comment */\n"
        "DO $$ BEGIN RAISE NOTICE 'it''s; fine'; END $$;\n"
        "ALTER TABLE \"odd;name\" ADD COLUMN IF NOT EXISTS c int;\n"
        "-- trailing comment only\n"
    )
    statements = compat.split_statements(sql)
    assert len(statements) == 3
    assert statements[0].endswith("END; $a$")
    assert statements[1].startswith("/* block; comment */")
    assert statements[1].endswith("END $$")
    assert statements[2] == 'ALTER TABLE "odd;name" ADD COLUMN IF NOT EXISTS c int'


def test_every_compat_block_is_executed_on_its_own():
    statements = compat.compat_statements()
    assert len(statements) >= 2
    assert all(_single_command(statement) for statement in statements)
    joined = "\n".join(statements)
    assert "outgoing_topics" in joined
    assert "ALTER COLUMN uid DROP NOT NULL" in joined

    engine = _Engine()
    asyncio.run(compat.migrate_existing_schema(engine))
    assert engine.executed == statements


@unittest.skipUnless(os.environ.get("FARMER_TEST_DATABASE_URL"), "Requires owned disposable PostgreSQL")
class CompatOnPostgresTests(unittest.IsolatedAsyncioTestCase):
    async def test_runs_twice_and_makes_uid_optional(self):
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        url = os.environ["FARMER_TEST_DATABASE_URL"]
        schema = "oan_compat_test_" + uuid4().hex
        admin = create_async_engine(url)
        async with admin.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
        try:
            async with engine.begin() as conn:
                await conn.execute(text(
                    "CREATE TABLE g2p_farmer_references (reference_id varchar PRIMARY KEY, uid varchar NOT NULL UNIQUE)"))
            await compat.migrate_existing_schema(engine)
            await compat.migrate_existing_schema(engine)
            async with engine.connect() as conn:
                nullable = (await conn.execute(text(
                    "SELECT is_nullable FROM information_schema.columns WHERE table_schema = :s "
                    "AND table_name = 'g2p_farmer_references' AND column_name = 'uid'"), {"s": schema})).scalar_one()
            assert nullable == "YES"
        finally:
            await engine.dispose()
            async with admin.begin() as conn:
                await conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            await admin.dispose()
