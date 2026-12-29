"""Keep removed resolver values from returning through New Dev release reuse."""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "helm" / "openg2p-livestock-registry"
DEPLOY = ROOT / "ci" / "deploy" / "deploy-livestock-dev.sh"
HELM = os.environ.get("HELM", "helm")
KEY = "APPROVER_RESOLVER_SECRET"
SAVED = {
    "registry": {
        "staffApi": {
            "envVars": {KEY: "old-value"},
            "envVarsFrom": {KEY: {"secretKeyRef": {"name": "old-secret", "key": "old-key"}}},
        },
        "dbSeed": {
            "envVars": {KEY: "old-value"},
            "envVarsFrom": {KEY: {"secretKeyRef": {"name": "old-secret", "key": "old-key"}}},
        },
    }
}


def render_saved_values():
    with tempfile.TemporaryDirectory() as directory:
        saved = Path(directory) / "saved-values.yaml"
        saved.write_text(yaml.safe_dump(SAVED), encoding="utf-8")
        deploy = DEPLOY.read_text(encoding="utf-8")
        flags_block = re.search(r"LEGACY_RESOLVER_VALUE_DROPS=\((.*?)\n\)", deploy, re.S)
        if not flags_block:
            raise AssertionError("New Dev resolver cleanup flags are missing")
        flags = re.findall(r"--set (\S+=null)", flags_block.group(1))
        args = [part for flag in flags for part in ("--set", flag)]
        result = subprocess.run(
            [HELM, "template", "livestock-registry", str(CHART), "--namespace", "livestock",
             "-f", str(saved), *args], capture_output=True, text=True, encoding="utf-8"
        )
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout


class LegacyResolverValueCleanup(unittest.TestCase):
    def test_old_plain_values_and_secret_references_do_not_render(self):
        self.assertNotIn(KEY, render_saved_values())

    def test_both_new_dev_helm_commands_apply_all_four_value_drops(self):
        deploy = DEPLOY.read_text(encoding="utf-8")
        expected = {
            f"registry.{component}.{source}.{KEY}=null"
            for component in ("staffApi", "dbSeed")
            for source in ("envVars", "envVarsFrom")
        }
        flags = set(re.findall(r"--set (\S+=null)", deploy))
        self.assertEqual(flags, expected)
        commands = re.findall(r"^\s*(?:if ! )?helm (?:template|upgrade) .*?(?<!\\)\\\n.*?\$\{LEGACY_RESOLVER_VALUE_DROPS\[@\]\}", deploy, flags=re.M | re.S)
        self.assertEqual(len(commands), 2)


if __name__ == "__main__":
    unittest.main()
