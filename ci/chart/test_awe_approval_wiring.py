"""AWE must be wired in every process that handles partner-ingested work."""
import os
from pathlib import Path
import subprocess
import unittest

import yaml

CHART = Path(__file__).resolve().parents[2] / "helm" / "openg2p-livestock-registry"
HELM = os.environ.get("HELM", "helm")
RELEASE = "registry-check"


def render():
    result = subprocess.run(
        [HELM, "template", RELEASE, str(CHART), "--namespace", "checks",
         "--set-string", "global.baseDomain=example.test"],
        capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    return [doc for doc in yaml.safe_load_all(result.stdout) if doc]


def app_env(documents, suffix):
    deployment, = [doc for doc in documents if doc.get("kind") == "Deployment"
                   and doc["metadata"]["name"].endswith(suffix)]
    container, = [container for container in deployment["spec"]["template"]["spec"]["containers"]
                  if container.get("name") == suffix.removeprefix("-")]
    return {entry["name"]: entry for entry in container.get("env", [])}


class AweApprovalWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = render()
        cls.partner = app_env(cls.documents, "-partner-api")
        cls.worker = app_env(cls.documents, "-celery-worker")
        cls.staff = app_env(cls.documents, "-staff-portal-api")

    def test_partner_and_worker_get_awe_settings_with_their_process_prefixes(self):
        for suffix in ("ENABLED", "BASE_URL", "HTTP_TIMEOUT_SECONDS", "DEFAULT_CALLBACK_URL",
                       "CALLBACK_SECRET_ID", "WEBHOOK_TIMESTAMP_TOLERANCE_SECONDS"):
            with self.subTest(setting=suffix):
                staff_name = "REGISTRY_STAFF_PORTAL_API_AWE_" + suffix
                for process, prefix in ((self.partner, "REGISTRY_PARTNER_API_AWE_"),
                                        (self.worker, "REGISTRY_CELERY_WORKERS_AWE_")):
                    name = prefix + suffix
                    self.assertIn(name, process)
                    self.assertEqual(process[name].get("value"), self.staff[staff_name].get("value"))
                    self.assertNotIn("REGISTRY_CORE_AWE_" + suffix, process)

    def test_partner_and_worker_read_callback_hmac_only_from_the_shared_secret(self):
        expected = {"name": RELEASE + "-awe-callback-hmac", "key": "hmac-secret"}
        for process, name in ((self.partner, "REGISTRY_PARTNER_API_AWE_CALLBACK_HMAC_SECRET"),
                              (self.worker, "REGISTRY_CELERY_WORKERS_AWE_CALLBACK_HMAC_SECRET")):
            entry = process[name]
            self.assertEqual(entry["valueFrom"]["secretKeyRef"], expected)

    def test_worker_uses_the_registry_staff_portal_client_credentials(self):
        self.assertEqual(self.worker["REGISTRY_CELERY_WORKERS_AWE_TOKEN_URL"]["value"],
                         "https://keycloak.example.test/realms/staff/protocol/openid-connect/token")
        self.assertEqual(self.worker["REGISTRY_CELERY_WORKERS_AWE_CLIENT_ID"]["value"],
                         RELEASE + "-staff-portal")
        secret = self.worker["REGISTRY_CELERY_WORKERS_AWE_CLIENT_SECRET"]
        self.assertEqual(secret["valueFrom"]["secretKeyRef"],
                         {"name": RELEASE + "-staff-portal", "key": "client_secret"})

    def test_core_settings_are_not_set_on_process_scoped_workloads(self):
        for process in (self.partner, self.worker):
            self.assertFalse(any(name.startswith("REGISTRY_CORE_AWE_") for name in process))
            self.assertNotIn("REGISTRY_CORE_VALIDATE_ATTRIBUTE_VALUES", process)

    def test_other_registry_core_settings_use_the_staff_process_prefix(self):
        expected = {
            "REGISTRY_STAFF_PORTAL_API_REGISTRANT_AUTH_REDIS_URL": "redis://" + RELEASE + "-redis-master:6379/0",
            "REGISTRY_STAFF_PORTAL_API_REGISTRANT_AUTH_SESSION_STORE_BACKEND": "redis",
        }
        for name, value in expected.items():
            self.assertEqual(self.staff[name].get("value"), value)

    def test_validation_settings_use_each_process_prefix(self):
        self.assertEqual(self.partner["REGISTRY_PARTNER_API_VALIDATE_ATTRIBUTE_VALUES"].get("value"), "true")
        self.assertEqual(self.worker["REGISTRY_CELERY_WORKERS_VALIDATE_ATTRIBUTE_VALUES"].get("value"), "true")
        self.assertEqual(self.staff["REGISTRY_STAFF_PORTAL_API_VALIDATE_ATTRIBUTE_VALUES"].get("value"), "true")


if __name__ == "__main__":
    unittest.main()
