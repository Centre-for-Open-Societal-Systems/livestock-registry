import os
import subprocess
import sys
import unittest

import yaml

from test_chart_contracts import CHART, render, values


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
    "REGISTRY_FARMER_REFERENCE_CONSENT_PURPOSE": "registry_intake",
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


def enabled_values():
    data = values()
    data["global"].update({
        "postgresqlHost": "postgres", "registryDB": "registry", "registryDBPort": 5432,
        "registryDBUser": "registry-user", "registryDBSecret": "registry-secret",
        "registryDBUserPasswordKey": "password", "baseDomain": "example.invalid",
    })
    data["registry"].setdefault("global", {})["aweApproverUserPassword"] = "test-only-value"
    data["registry"]["dbSeed"]["loadSampleData"] = True
    data["registry"]["dbSeed"]["image"] = {"repository": "seed", "tag": "fixture"}
    data["registry"]["staffApi"].update({"envVars": FARMER_ENV, "extraVolumes": VOLUMES,
                                          "extraVolumeMounts": MOUNTS,
                                          "envVarsFrom": {"REGISTRY_FARMER_REFERENCE_EXTRA": {
                                              "secretKeyRef": {"name": "farmer-lookup", "key": "extra"}},
                                              "OTHER_COMPONENT_SECRET": {
                                                  "secretKeyRef": {"name": "ignored", "key": "ignored"}}}})
    data["sampleApproverPassword"] = {"enabled": True, "users": ["sample-user"]}
    return data


class SampleDataLoader(unittest.TestCase):
    template = ("sample-data-loader.yaml",)

    def documents(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return [doc for doc in yaml.safe_load_all(result.stdout) if doc]

    def test_disabled_render_has_no_loader(self):
        data = values()
        self.assertFalse(data["registry"]["dbSeed"]["loadSampleData"])
        self.assertEqual(self.documents(render(self.template, data)), [])

    def test_job_is_ordered_and_reuses_staff_api_settings_and_mounts(self):
        job, = self.documents(render(self.template, enabled_values()))
        self.assertEqual(job["metadata"]["annotations"]["helm.sh/hook-weight"], "20")
        self.assertEqual(job["spec"]["template"]["spec"]["containers"][0]["image"], "seed:fixture")
        container = job["spec"]["template"]["spec"]["containers"][0]
        env = {entry["name"]: entry for entry in container["env"]}
        self.assertTrue(set(FARMER_ENV) - {"OTHER_COMPONENT_SETTING"} <= set(env))
        self.assertNotIn("OTHER_COMPONENT_SETTING", env)
        self.assertEqual(env["REGISTRY_FARMER_REFERENCE_EXTRA"]["valueFrom"],
                         {"secretKeyRef": {"name": "farmer-lookup", "key": "extra"}})
        self.assertNotIn("OTHER_COMPONENT_SECRET", env)
        self.assertEqual(env["INTAKE_SEED_PASSWORD"]["valueFrom"]["secretKeyRef"],
                         {"name": "owned-sample-approver-password", "key": "password"})
        self.assertNotIn("test-only-value", str(container))
        self.assertEqual(container["volumeMounts"], MOUNTS)
        self.assertEqual(job["spec"]["template"]["spec"]["volumes"], VOLUMES)

    def test_missing_farmer_settings_or_mounts_fail_render(self):
        for field in ("envVars", "extraVolumes", "extraVolumeMounts"):
            with self.subTest(field=field):
                data = enabled_values()
                data["registry"]["staffApi"][field] = {} if field == "envVars" else []
                result = render(self.template, data)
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
