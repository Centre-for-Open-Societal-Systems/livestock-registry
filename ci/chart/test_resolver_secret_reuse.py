"""Old resolver values must not return through New Dev release reuse."""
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
DROPS = ROOT / "ci" / "deploy" / "legacy-value-drops.sh"
HELM = os.environ.get("HELM", "helm")
KEY = "APPROVER_RESOLVER_SECRET"
SAVED = {
    "registry": {
        "staffApi": {
            "envVars": {KEY: "saved-literal"},
            "envVarsFrom": {KEY: {"secretKeyRef": {"name": "old-secret", "key": "old-key"}}},
        },
        "dbSeed": {
            "envVars": {KEY: "saved-literal"},
            "envVarsFrom": {KEY: {"secretKeyRef": {"name": "old-secret", "key": "old-key"}}},
        },
    }
}


def render_forms(extra):
    with tempfile.TemporaryDirectory() as directory:
        saved = Path(directory) / "saved-values.yaml"
        saved.write_text(yaml.safe_dump(SAVED), encoding="utf-8")
        result = subprocess.run(
            [HELM, "template", "livestock-registry", str(CHART), "--namespace", "livestock",
             "-f", str(saved), *extra], capture_output=True, text=True, encoding="utf-8"
        )
    if result.returncode:
        raise AssertionError(result.stderr)
    forms = []
    for document in yaml.safe_load_all(result.stdout):
        if not document or document.get("kind") not in ("Deployment", "Job"):
            continue
        pod = document["spec"]["template"]["spec"]
        for container in pod.get("initContainers", []) + pod.get("containers", []):
            for entry in container.get("env", []):
                if entry["name"] == KEY:
                    ref = entry.get("valueFrom", {}).get("secretKeyRef")
                    forms.append("literal" if "value" in entry else
                                 f"{ref['name']}/{ref['key']}" if ref else "unknown")
    return forms


def drop_flags():
    flags = re.findall(r"--set (\S+=null)", DROPS.read_text(encoding="utf-8"))
    return [part for flag in flags for part in ("--set", flag)]


class ResolverSecretReuse(unittest.TestCase):
    def test_old_plain_value_and_reference_are_removed_by_drops(self):
        self.assertEqual(render_forms(drop_flags()), [])

    def test_old_plain_value_and_reference_render_without_drops(self):
        forms = render_forms([])
        self.assertIn("literal", forms)
        self.assertIn("old-secret/old-key", forms)

    def test_every_helm_command_of_the_deploy_applies_the_drops(self):
        commands = re.findall(r"^\s*(?:if ! )?helm (?:template|upgrade) .*?(?<!\\)\n",
                              DEPLOY.read_text(encoding="utf-8"), flags=re.M | re.S)
        self.assertEqual(len(commands), 2)
        for command in commands:
            self.assertIn('"${LEGACY_VALUE_DROPS[@]}"', command)


if __name__ == "__main__":
    unittest.main()
