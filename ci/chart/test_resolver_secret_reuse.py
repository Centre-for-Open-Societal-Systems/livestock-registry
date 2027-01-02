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

    def test_the_helper_images_come_from_the_chart(self):
        chart_values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
        old_aws = "amazon/aws-cli:2.36.43"
        old_kubectl = "alpine/k8s:1.31.1"
        old_python = "python:3.11.14-slim"
        old_init = "- name: wait-for-redis\n  image: docker.io/library/redis:7.4-alpine\n"
        before = {
            "ecrPullSecret": {
                "enabled": True,
                "registry": "379220350808.dkr.ecr.ap-south-1.amazonaws.com",
                "awsCliImage": old_aws,
                "kubectlImage": old_kubectl,
            },
            "sampleApproverPassword": {
                "enabled": True,
                "users": ["check-user"],
                "image": old_python,
            },
            "registry": {
                "global": {"aweApproverUserPassword": "check-only-value"},
                "celeryBeat": {"initContainers": old_init},
                "celeryWorker": {"envVars": {"REGISTRY_CELERY_WORKERS_DB_POOL_SIZE": "7"}},
            },
        }
        expected_images = {
            chart_values["ecrPullSecret"]["awsCliImage"],
            chart_values["ecrPullSecret"]["kubectlImage"],
            chart_values["sampleApproverPassword"]["image"],
            "docker.io/library/redis:7.4-alpine@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe",
        }
        def rendered_images(drop):
            with tempfile.TemporaryDirectory() as directory:
                file = Path(directory) / "current-values.yaml"
                file.write_text(yaml.safe_dump(before), encoding="utf-8")
                if drop:
                    subprocess.run([sys.executable, str(DROP), str(file)], check=True, capture_output=True)
                result = subprocess.run([HELM, "template", "livestock-registry", str(CHART), "--namespace", "livestock",
                                         "-f", str(file)], capture_output=True, text=True, encoding="utf-8")
            if result.returncode:
                raise AssertionError(result.stderr)
            found = set()
            for document in yaml.safe_load_all(result.stdout):
                if not document or document["kind"] not in ("Deployment", "Job", "CronJob"):
                    continue
                spec = document["spec"]["jobTemplate"]["spec"] if document["kind"] == "CronJob" else document["spec"]
                pod = spec["template"]["spec"]
                for container in pod.get("initContainers", []) + pod["containers"]:
                    found.add(container["image"])
            return found

        old_rendered = rendered_images(drop=False)
        for old_img in (old_aws, old_kubectl, old_python, "docker.io/library/redis:7.4-alpine"):
            self.assertIn(old_img, old_rendered)
        new_rendered = rendered_images(drop=True)
        for expected in expected_images:
            self.assertIn(expected, new_rendered)
        for old_img in (old_aws, old_kubectl, old_python, "docker.io/library/redis:7.4-alpine"):
            self.assertNotIn(old_img, new_rendered)
        # Other saved settings stay intact.
        self.assertEqual([entry["value"] for entry in entries(before, drop=True, key="REGISTRY_CELERY_WORKERS_DB_POOL_SIZE")],
                         ["7", "7"])

    def test_the_helper_security_contexts_come_from_the_chart(self):
        saved_values = {
            "ecrPullSecret": {
                "enabled": True, "registry": "379220350808.dkr.ecr.ap-south-1.amazonaws.com",
                "podSecurityContext": {"runAsNonRoot": True, "runAsUser": 1000, "runAsGroup": 1000},
                "securityContext": {"allowPrivilegeEscalation": True, "readOnlyRootFilesystem": False},
            },
            "sampleApproverPassword": {
                "enabled": True, "users": ["check-user"],
                "podSecurityContext": {"runAsNonRoot": True, "runAsUser": 1000, "runAsGroup": 1000},
                "securityContext": {"allowPrivilegeEscalation": True, "readOnlyRootFilesystem": False},
            },
            "registry": {"global": {"aweApproverUserPassword": "check-only-value"}},
        }
        def rendered_pods(drop):
            with tempfile.TemporaryDirectory() as directory:
                file = Path(directory) / "current-values.yaml"
                file.write_text(yaml.safe_dump(saved_values), encoding="utf-8")
                if drop:
                    subprocess.run([sys.executable, str(DROP), str(file)], check=True, capture_output=True)
                result = subprocess.run([HELM, "template", "livestock-registry", str(CHART), "--namespace", "livestock",
                                         "-f", str(file), "--show-only", "templates/ecr-pull-secret.yaml",
                                         "--show-only", "templates/sample-approver-password.yaml"],
                                        capture_output=True, text=True, encoding="utf-8")
            if result.returncode:
                raise AssertionError(result.stderr)
            return [d["spec"]["jobTemplate"]["spec"]["template"]["spec"] if d["kind"] == "CronJob" else d["spec"]["template"]["spec"]
                    for d in yaml.safe_load_all(result.stdout) if d and d["kind"] in ("Job", "CronJob")]
        for pod in rendered_pods(drop=False):
            self.assertEqual(pod["securityContext"]["runAsUser"], 1000)
        for pod in rendered_pods(drop=True):
            self.assertEqual(pod["securityContext"]["runAsUser"], 65532)
            for c in (pod.get("initContainers") or []) + pod["containers"]:
                self.assertIs(c["securityContext"]["allowPrivilegeEscalation"], False)
                self.assertIs(c["securityContext"]["readOnlyRootFilesystem"], True)

    def test_the_deploy_drops_after_reading_and_before_every_render_and_upgrade(self):
        text = "\n".join(line for line in DEPLOY.read_text(encoding="utf-8").splitlines()
                         if not line.lstrip().startswith("#"))
        step = text.index('python3 ci/deploy/drop_legacy_values.py "$WORK/current-values.yaml"')
        self.assertLess(text.index("helm get values"), step)
        for command in ("helm template ", "helm upgrade "):
            self.assertLess(step, text.index(command))


if __name__ == "__main__":
    unittest.main()
