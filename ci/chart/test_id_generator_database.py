"""The ID generator's DB_NAME, DB_USER, password Secret and ID types as the chart renders them.

A changed DB_NAME points the ID generator at another database, so its sequences start again and can issue IDs
twice. The deploy guard refuses such a change; this test fails it at review. The chart renders
<release>_idgenerator unless an environment file sets registry.idgenerator.global.idGeneratorDB.

A register that mints IDs asks for the type named after it in lowercase. Without that type every approved
record stays without an ID.
"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "helm" / "openg2p-livestock-registry"
DEFINITIONS = (ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "meta_data"
               / "register-metadata" / "g2p_register_definitions.sql")
HELM = os.environ.get("HELM", "helm")
RELEASE = "livestock-registry"
NAME = RELEASE.replace("-", "_")


def rendered(*values):
    command = [HELM, "template", RELEASE, str(CHART), "--namespace", "oan-check"]
    with tempfile.TemporaryDirectory() as directory:
        for index, data in enumerate(values):
            path = Path(directory) / f"values-{index}.yaml"
            path.write_text(yaml.safe_dump(data), encoding="utf-8")
            command += ["-f", str(path)]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    return [document for document in yaml.safe_load_all(result.stdout) if document]


def id_generator_deployment(*values):
    [deployment] = [document for document in rendered(*values)
                    if document["kind"] == "Deployment"
                    and document["metadata"]["name"] == RELEASE + "-id-generator"]
    return deployment


def id_generator_env(*values):
    deployment = id_generator_deployment(*values)
    [container] = deployment["spec"]["template"]["spec"]["containers"]
    return {entry["name"]: entry for entry in container["env"] if entry["name"].startswith("DB_")}


class IdGeneratorDatabase(unittest.TestCase):
    def test_default_render_is_the_release_named_database_and_a_secret_reference(self):
        env = id_generator_env()
        self.assertEqual(env["DB_NAME"], {"name": "DB_NAME", "value": NAME + "_idgenerator"})
        self.assertEqual(env["DB_USER"], {"name": "DB_USER", "value": NAME + "_idgenerator_user"})
        self.assertEqual(env["DB_PASSWORD"]["valueFrom"]["secretKeyRef"],
                         {"name": RELEASE + "-idgenerator", "key": RELEASE + "-idgenerator-db-user"})

    def test_every_register_that_mints_ids_has_its_id_type(self):
        # register_id, mnemonic, subject, description, master register, rank, functional_id_generation_required
        minting = {mnemonic.lower() for mnemonic in re.findall(
            r"^\('[^']*','([^']*)','[^']*','[^']*',(?:'[^']*'|NULL),\d+,TRUE,",
            DEFINITIONS.read_text(encoding="utf-8"), re.MULTILINE)}
        self.assertEqual(minting, {"livestock"})
        [id_types] = [settings["id_types"] for settings in (
            next((value for value in loaded.values() if isinstance(value, dict) and "id_types" in value), loaded)
            for document in rendered() if document["kind"] == "ConfigMap"
            for text in (document.get("data") or {}).values() if "id_types:" in text
            for loaded in [yaml.safe_load(text)])]
        self.assertLessEqual(minting, set(id_types))
        self.assertEqual(id_types["livestock"]["id_length"], 12)

    def test_a_changed_id_type_restarts_the_generator(self):
        def checksum(*values):
            return id_generator_deployment(*values)["spec"]["template"]["metadata"]["annotations"]["checksum/id-types"]

        more = {"registry": {"idgenerator": {"idGenerator": {"appConfig": {"idTypes": {"example": {"idLength": 9}}}}}}}
        self.assertRegex(checksum(), "^[0-9a-f]{64}$")
        self.assertEqual(checksum(), checksum())
        self.assertNotEqual(checksum(), checksum(more))


if __name__ == "__main__":
    unittest.main()
