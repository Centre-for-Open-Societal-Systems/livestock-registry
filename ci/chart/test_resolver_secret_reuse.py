"""The dev deploy must not carry the removed approver resolver setting over from the live release.

The deploy feeds the live release's saved values back in. A release deployed before the setting was removed
saved it as a plain value or as a Secret reference; ci/deploy/drop_legacy_values.py takes both out. These tests
fail if an entry renders again or if the deploy renders or upgrades before that step. The same step lets the
chart's value of the worker's connection setting through.
"""
import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "helm" / "openg2p-livestock-registry"
DEPLOY = ROOT / "ci" / "deploy" / "deploy-livestock-dev.sh"
DROP = ROOT / "ci" / "deploy" / "drop_legacy_values.py"
HELM = os.environ.get("HELM", "helm")
KEY = "APPROVER_RESOLVER_SECRET"
PLAIN = {"envVars": {KEY: "saved-literal", "KEPT": "yes"}}
REFERENCE = {"envVarsFrom": {KEY: {"secretKeyRef": {"name": "old-secret", "key": "old-key"}}}}


def saved(settings):
    """What `helm get values --all` holds for a release with these settings on both workloads."""
    return {"registry": {"staffApi": copy.deepcopy(settings), "dbSeed": copy.deepcopy(settings)}}


def entries(values, drop, key=KEY):
    """The entries of `key` that the chart renders on these saved values, with or without the deploy's drop step."""
    with tempfile.TemporaryDirectory() as directory:
        file = Path(directory) / "current-values.yaml"
        file.write_text(yaml.safe_dump(values), encoding="utf-8")
        if drop:
            subprocess.run([sys.executable, str(DROP), str(file)], check=True, capture_output=True)
        result = subprocess.run([HELM, "template", "livestock-registry", str(CHART), "--namespace", "livestock",
                                 "-f", str(file)], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    found = []
    for document in yaml.safe_load_all(result.stdout):
        if not document or document["kind"] not in ("Deployment", "Job"):
            continue
        pod = document["spec"]["template"]["spec"]
        for container in pod.get("initContainers", []) + pod["containers"]:
            found += [entry for entry in container.get("env", []) if entry["name"] == key]
    return found


class ResolverSecretReuse(unittest.TestCase):
    def test_a_saved_setting_would_render_without_the_drop(self):
        for name, settings in (("plain value", PLAIN), ("reference", REFERENCE)):
            with self.subTest(name):
                self.assertTrue(entries(saved(settings), drop=False))

    def test_no_entry_renders_after_the_drop(self):
        for name, settings in (("plain value", PLAIN), ("reference", REFERENCE), ("both", {**PLAIN, **REFERENCE})):
            with self.subTest(name):
                self.assertEqual(entries(saved(settings), drop=True), [])

    def test_the_drop_keeps_every_other_value_and_accepts_an_empty_file(self):
        for before, after in ((saved(PLAIN), saved({"envVars": {"KEPT": "yes"}})), (None, None)):
            with tempfile.TemporaryDirectory() as directory:
                file = Path(directory) / "values.yaml"
                file.write_text(yaml.safe_dump(before) if before else "", encoding="utf-8")
                done = subprocess.run([sys.executable, str(DROP), str(file)], check=True, capture_output=True, text=True)
                self.assertEqual(yaml.safe_load(file.read_text(encoding="utf-8")), after)
                self.assertNotIn("saved-literal", done.stdout + done.stderr)

    def test_the_workers_connection_setting_comes_from_the_chart(self):
        name = "REGISTRY_CELERY_WORKERS_DB_POOL_RECYCLE"
        before = {"registry": {"celeryWorker": {"envVars": {name: "1800", "REGISTRY_CELERY_WORKERS_DB_POOL_SIZE": "7"}}}}
        # Rendered twice: on the worker and on its init container.
        self.assertEqual([entry["value"] for entry in entries(before, drop=False, key=name)], ["1800", "1800"])
        self.assertEqual([entry["value"] for entry in entries(before, drop=True, key=name)], ["0", "0"])
        # Every other saved setting stays.
        self.assertEqual([entry["value"] for entry in entries(before, drop=True, key="REGISTRY_CELERY_WORKERS_DB_POOL_SIZE")],
                         ["7", "7"])

    def test_the_deploy_drops_after_reading_and_before_every_render_and_upgrade(self):
        text = "\n".join(line for line in DEPLOY.read_text(encoding="utf-8").splitlines()
                         if not line.lstrip().startswith("#"))
        step = text.index('python3 ci/deploy/drop_legacy_values.py "$WORK/current-values.yaml"')
        self.assertLess(text.index("helm get values"), step)
        for command in ("helm template ", "helm upgrade "):
            self.assertLess(step, text.index(command))


if __name__ == "__main__":
    unittest.main()
