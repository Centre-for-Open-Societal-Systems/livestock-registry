"""Existing-database additions through the registered extension migration hook.

native_schema_compat.sql holds several statements. The asyncpg driver sends a
statement as a prepared statement, and a prepared statement takes one SQL
command only ("cannot insert multiple commands into a prepared statement"), so
the file is split into its statements and each one is executed on its own, in
file order, inside one transaction.
"""

import re
from pathlib import Path

from sqlalchemy import text

_DOLLAR_TAG = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$")


def split_statements(sql: str) -> list[str]:
    """The top-level statements of a SQL script, without their final semicolon.

    A semicolon ends a statement only outside quotes, dollar-quoted bodies
    (DO $tag$ ... $tag$) and comments. Statements that hold nothing but
    comments or whitespace are dropped.
    """
    statements, start, i, n = [], 0, 0, len(sql)
    while i < n:
        char = sql[i]
        if sql.startswith("--", i):
            end = sql.find("\n", i)
            i = n if end < 0 else end + 1
        elif sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif char in ("'", '"'):
            i += 1
            while i < n:
                if sql[i] == char:
                    if i + 1 < n and sql[i + 1] == char:
                        i += 2
                        continue
                    break
                i += 1
            i += 1
        elif char == "$" and (tag := _DOLLAR_TAG.match(sql, i)):
            end = sql.find(tag.group(0), tag.end())
            i = n if end < 0 else end + len(tag.group(0))
        elif char == ";":
            statements.append(sql[start:i])
            start = i = i + 1
        else:
            i += 1
    statements.append(sql[start:])
    return [s.strip() for s in statements if _has_code(s)]


def _has_code(statement: str) -> bool:
    without_comments = re.sub(r"--[^\n]*|/\*.*?\*/", "", statement, flags=re.S)
    return bool(without_comments.strip())


def compat_statements() -> list[str]:
    script = Path(__file__).with_name("native_schema_compat.sql").read_text(encoding="utf-8")
    return split_statements(script)


async def migrate_existing_schema(engine):
    statements = compat_statements()
    async with engine.begin() as connection:
        for statement in statements:
            await connection.execute(text(statement))
