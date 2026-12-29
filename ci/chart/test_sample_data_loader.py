import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

from test_chart_contracts import CHART, HELM


FARMER_ENV = {
    "REGISTRY_FARMER_REFERENCE_DCI_URL": "https://partner.example.invalid/dci/registry/sync/search",
    "REGISTRY_FARMER_REFERENCE_SENDER_ID": "livestock",
    "REGISTRY_FARMER_REFERENCE_SOURCE_ID": "farmer-registry",
    "REGISTRY_FARMER_REFERENCE_SIGNING_KEY_FILE": "/keys/private-key.pem",
    "REGISTRY_FARMER_REFERENCE_SIGNING_KID": "livestock-lookup",
    "REGISTRY_FARMER_REFERENCE_SOURCE_PUBLIC_KEY_FILE": "/source/source-public-key.pem",
    "REGISTRY_FARMER_REFERENCE_SOURCE_KID": "farmer-registry-key",
    "REGISTRY_FARMER_REFERENCE_CONSENT_AUDIENCE": "farmer-registry",
    "REGISTRY_FARMER_REFERENCE_CONSENT_CONTROLLER": "farmer-registry",
    "REGISTRY_FARMER_REFERENCE_CONSENT_SCOPES": "farmer_reference",
    "OTHER_COMPONENT_SETTING": "must-not-be-copied",
}
VOLUMES = [
    {"name": "farmer-reference", "configMap": {"name": "farmer-reference"}},
    {"name": "farmer-source-key", "secret": {"secretName": "farmer-source-key"}},
    {"name": "farmer-reference-key", "secret": {"secretName": "farmer-reference-key"}},
]
MOUNTS = [
    {"name": "farmer-reference", "mountPath": "/source", "readOnly": True},
    {"name": "farmer-source-key", "mountPath": "/source-key", "readOnly": True},
    {"name": "farmer-reference-key", "mountPath": "/keys", "readOnly": True},
]


def environment_values():
    """Only the environment overlay; chart defaults supply global and platform settings."""
    return {"registry": {
        "dbSeed": {"loadSampleData": True},
        "staffApi": {"envVars": FARMER_ENV,
                     "envVarsFrom": {"REGISTRY_FARMER_REFERENCE_CONSENT_PURPOSE": {
                         "secretKeyRef": {"name": "farmer-lookup", "key": "purpose"}},
                         "REGISTRY_FARMER_REFERENCE_EXTRA": {
                             "secretKeyRef": {"name": "farmer-lookup", "key": "extra"}},
                         "OTHER_COMPONENT_SECRET": {
                             "secretKeyRef": {"name": "ignored", "key": "ignored"}}},
                     "extraVolumes": VOLUMES, "extraVolumeMounts": MOUNTS},
    }}


def render(values=None, *flags):
    with tempfile.TemporaryDirectory() as directory:
        overlay = Path(directory) / "environment.yaml"
        overlay.write_text(yaml.safe_dump(values or {}), encoding="utf-8")
        return subprocess.run([HELM, "template", "livestock", str(CHART), "--namespace", "agristack",
                               "-f", str(overlay), *flags], capture_output=True, text=True, encoding="utf-8")


class SampleDataLoader(unittest.TestCase):
    def documents(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return [doc for doc in yaml.safe_load_all(result.stdout) if doc]

    def load_job(self, documents):
        job, = [doc for doc in documents if doc.get("kind") == "Job"
                and doc.get("metadata", {}).get("name") == "livestock-sample-data-loader"]
        return job, job["spec"]["template"]["spec"]["containers"][0]

    def test_disabled_render_has_no_loader(self):
        docs = self.documents(render({"registry": {"staffApi": environment_values()["registry"]["staffApi"]}}))
        self.assertFalse(any(doc.get("metadata", {}).get("name") == "livestock-sample-data-loader" for doc in docs))

    def test_real_chart_defaults_plus_environment_values_render_loader(self):
        docs = self.documents(render(environment_values(), "--set-string", "global.aweApproverUserPassword=render-only"))
        job, container = self.load_job(docs)
        env = {entry["name"]: entry for entry in container["env"]}
        self.assertEqual(job["metadata"]["annotations"]["helm.sh/hook-weight"], "60")
        self.assertEqual(job["spec"]["activeDeadlineSeconds"], 900)
        self.assertTrue(set(FARMER_ENV) - {"OTHER_COMPONENT_SETTING"} <= set(env))
        self.assertNotIn("OTHER_COMPONENT_SETTING", env)
        self.assertEqual(env["REGISTRY_FARMER_REFERENCE_CONSENT_PURPOSE"]["valueFrom"],
                         {"secretKeyRef": {"name": "farmer-lookup", "key": "purpose"}})
        self.assertEqual(env["REGISTRY_FARMER_REFERENCE_EXTRA"]["valueFrom"],
                         {"secretKeyRef": {"name": "farmer-lookup", "key": "extra"}})
        self.assertNotIn("OTHER_COMPONENT_SECRET", env)
        self.assertEqual(env["INTAKE_SEED_SUBMIT_USER"]["value"], "alex.carter")
        self.assertEqual(env["INTAKE_SEED_APPROVER_1"]["value"], "alex.carter")
        self.assertEqual(env["INTAKE_SEED_APPROVER_2"]["value"], "nina.patel")
        self.assertEqual(env["INTAKE_SEED_VERIFY_TLS"]["value"], "false")
        self.assertEqual(env["INTAKE_SEED_PASSWORD"]["valueFrom"]["secretKeyRef"]["name"],
                         "livestock-sample-data-loader-password")
        self.assertNotIn("render-only", str(container))
        own_password, = [doc for doc in docs if doc.get("kind") == "Secret"
                         and doc["metadata"]["name"] == "livestock-sample-data-loader-password"]
        self.assertEqual(own_password["metadata"]["annotations"]["helm.sh/hook-weight"], "59")
        self.assertLess(int(own_password["metadata"]["annotations"]["helm.sh/hook-weight"]),
                        int(job["metadata"]["annotations"]["helm.sh/hook-weight"]))
        self.assertEqual(container["volumeMounts"], MOUNTS)
        self.assertEqual(job["spec"]["template"]["spec"]["volumes"], VOLUMES)

    def test_hook_order_is_after_roles_and_sample_approver_password_hooks(self):
        values = environment_values()
        values["staffAccess"] = {"enabled": True, "existingSecret": "staff-access",
                                  "policyKeys": ["intake-policy"]}
        values["sampleApproverPassword"] = {"enabled": True, "users": ["sample-submit", "sample-approver-two"]}
        docs = self.documents(render(values, "--set-string", "global.aweApproverUserPassword=render-only"))
        weights = {doc["metadata"]["name"]: int(doc["metadata"]["annotations"]["helm.sh/hook-weight"])
                   for doc in docs if doc.get("kind") == "Job" and "helm.sh/hook-weight" in doc["metadata"].get("annotations", {})}
        secret, = [doc for doc in docs if doc.get("kind") == "Secret"
                   and doc["metadata"]["name"] == "livestock-sample-approver-password"]
        _, container = self.load_job(docs)
        self.assertEqual(secret["metadata"]["annotations"]["helm.sh/hook-weight"], "45")
        loader_weight = weights["livestock-sample-data-loader"]
        self.assertLess(weights["livestock-db-seed"], loader_weight)
        self.assertLess(weights["livestock-staff-access"], 45)
        self.assertEqual(weights["livestock-sample-approver-password"], 50)
        self.assertLess(weights["livestock-sample-approver-password"], loader_weight)
        self.assertEqual(loader_weight, 60)
        env = {entry["name"]: entry for entry in container["env"]}
        self.assertEqual(env["INTAKE_SEED_PASSWORD"]["valueFrom"]["secretKeyRef"]["name"],
                         "livestock-sample-approver-password")
        self.assertNotIn("livestock-sample-data-loader-password", {doc["metadata"]["name"] for doc in docs})

    def test_seed_users_follow_db_seed_intake_settings(self):
        values = environment_values()
        values["registry"]["dbSeed"]["intakeSeed"] = {
            "submitUser": "submit-from-seed", "approver1": "first-from-seed", "approver2": "second-from-seed"}
        docs = self.documents(render(values, "--set-string", "global.aweApproverUserPassword=render-only"))
        _, container = self.load_job(docs)
        env = {entry["name"]: entry for entry in container["env"]}
        self.assertEqual(env["INTAKE_SEED_SUBMIT_USER"]["value"], "submit-from-seed")
        self.assertEqual(env["INTAKE_SEED_APPROVER_1"]["value"], "first-from-seed")
        self.assertEqual(env["INTAKE_SEED_APPROVER_2"]["value"], "second-from-seed")

    def test_missing_approver_password_fails_with_setting_name(self):
        result = render(environment_values())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("global.aweApproverUserPassword is not set", result.stderr)

    def test_missing_farmer_setting_in_both_sources_or_mounts_fails_render(self):
        for field in ("envVars", "extraVolumes", "extraVolumeMounts"):
            with self.subTest(field=field):
                values = environment_values()
                values["registry"]["staffApi"][field] = {} if field == "envVars" else []
                result = render(values, "--set-string", "global.aweApproverUserPassword=render-only")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("registry.dbSeed.loadSampleData is true", result.stderr)

    def test_platform_seed_loader_skips_when_farmer_settings_are_absent(self):
        script = CHART.parents[1] / "docker" / "db-seed" / "load_sample_data.py"
        environment = dict(os.environ)
        environment.pop("REGISTRY_FARMER_REFERENCE_DCI_URL", None)
        result = subprocess.run([sys.executable, str(script)], env=environment, capture_output=True,
                                text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SKIPPED, nothing loaded", result.stdout)


if __name__ == "__main__":
    unittest.main()
