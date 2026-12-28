"""Change request cards and headers display localized section mnemonics."""

import asyncio
import json
import os
from pathlib import Path

import pytest

from seed_rows import META, rows, translations


HEADER_IDS = {
    "livestock_record_header": "ls_record_header",
    "livestock_farmer_record_header": "ls_farmer_record_header",
}
LABELS = {
    "en": "Record status",
    "am": "የመዝገብ ሁኔታ",
    "om": "Haala galmee",
    "ti": "ኩነት መዝገብ",
}


def test_record_header_labels_match_the_english_seed():
    section_keys = {
        row["section_id"]: row["section_mnemonic"]
        for row in rows("g2p_register_sections")
        if row["section_id"] in HEADER_IDS
    }
    assert section_keys == HEADER_IDS

    domain_file = Path(__file__).resolve().parents[2] / "translation/domain.json"
    domain = json.loads(domain_file.read_text(encoding="utf-8"))
    english = translations()
    for key in section_keys.values():
        assert domain[key] == english[key] == LABELS["en"]


def test_language_seed_localizes_headers_on_install_and_reseed():
    url = os.environ.get("FARMER_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires disposable PostgreSQL from the metadata rehearsal")

    import asyncpg

    seed = (META / "registry-configurations/registry_languages.sql").read_text(encoding="utf-8")
    seed = seed.replace('"public"."registry_languages"', "pg_temp.registry_languages")

    async def verify():
        connection = await asyncpg.connect(url.replace("postgresql+asyncpg://", "postgresql://"))
        try:
            await connection.execute("""
                CREATE TEMP TABLE registry_languages (
                    language_id text PRIMARY KEY, language_code text UNIQUE NOT NULL,
                    language_label text NOT NULL, language_flag_base64 text,
                    is_default boolean NOT NULL, core_translation json, domain_translation json
                )
            """)
            await connection.execute(seed)
            await assert_labels(connection)

            await connection.execute("""
                UPDATE registry_languages
                SET domain_translation = '{"livestock": "Existing localized title"}'
                WHERE language_code = 'am'
            """)
            await connection.execute(seed)
            await assert_labels(connection)
            assert await connection.fetchval("""
                SELECT domain_translation ->> 'livestock'
                FROM registry_languages WHERE language_code = 'am'
            """) == "Existing localized title"
        finally:
            await connection.close()

    async def assert_labels(connection):
        seeded = await connection.fetch("SELECT language_code, domain_translation FROM registry_languages")
        labels = {row["language_code"]: json.loads(row["domain_translation"]) for row in seeded}
        assert set(labels) == set(LABELS)
        for locale, label in LABELS.items():
            for key in HEADER_IDS.values():
                assert labels[locale][key] == label, (locale, key)

    asyncio.run(verify())
