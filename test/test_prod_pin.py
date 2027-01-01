"""Prod deploys only a staging-channel rc that UAT ran, with ATI's pinned values, and moves only between reviewed versions."""
import copy
import io
import json
import os
import tarfile
import tempfile
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci" / "deploy"))
import oan_chart  # noqa: E402

PIN = json.loads((ROOT / "ci/deploy/oan-chart-prod.json").read_text(encoding="utf-8"))["registry"]
KUBECONFIG = """apiVersion: v1
kind: Config
clusters:
- name: ati
  cluster:
    server: %s
"""


def metadata(version, chart="openg2p-livestock-registry"):
    return json.dumps({"name": "livestock-registry", "chart": chart, "version": version, "status": "deployed"})


class CommittedProdPinTests(unittest.TestCase):
    def test_committed_pin_is_a_staging_rc_with_atis_values(self):
        pin = oan_chart.prod_profile()
        self.assertRegex(pin["repository"], r"/repository/(staging|main)/$")
        self.assertRegex(pin["version"], r"^\d+\.\d+\.\d+-(staging|rc)\.\d+$")
        self.assertEqual([url.rsplit("/environments/", 1)[1] for url, _ in oan_chart.prod_values_files(pin)],
                         ["ati/values/domain.yaml", "ati/values/hosts/livestock.yaml", "ati/values/livestock.yaml"])
        self.assertTrue(oan_chart.is_deployable(pin, "prod"))
        self.assertFalse(oan_chart.is_deployable(pin, "staging"))

    def test_values_and_hosts_check_come_from_one_oan_helm_commit(self):
        commit = PIN["values"]["commit"]
        urls = [url for url, _ in oan_chart.prod_values_files(PIN)] + [oan_chart.prod_hosts_check(PIN)[0]]
        self.assertEqual({re.search(r"oan-helm/([0-9a-f]{40})/", url).group(1) for url in urls}, {commit})

    def test_dev_pin_is_not_the_prod_pin(self):
        dev = json.loads((ROOT / "ci/deploy/oan-chart.json").read_text(encoding="utf-8"))["registry"]
        self.assertFalse(oan_chart.is_deployable(dev, "prod"))
        with self.assertRaises(ValueError):
            oan_chart.validate_prod(dev)


class ProdPinRulesTests(unittest.TestCase):
    def setUp(self):
        self.pin = copy.deepcopy(PIN)

    def rejected(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            oan_chart.validate_prod(self.pin)

    def test_develop_channel_is_rejected(self):
        self.pin["repository"] = re.sub(r"/repository/(staging|main)/$", "/repository/", self.pin["repository"])
        self.rejected("staging or main channel")

    def test_main_channel_holds_only_release_candidates(self):
        self.pin["repository"] = re.sub(r"/repository/(staging|main)/$", "/repository/main/", self.pin["repository"])
        self.pin.update(version="1.0.9-rc.3", upgradeFrom=[])
        self.assertIs(oan_chart.validate_prod(self.pin), self.pin)
        self.pin["version"] = "1.0.9-staging.3"
        self.rejected("only the release candidates")

    def test_develop_build_is_rejected(self):
        self.pin["version"] = "1.0.0-develop.14"
        self.rejected("staging rc")

    def test_both_staging_channel_lines_are_accepted(self):
        # ATI was installed with the earlier 1.0.0-rc.<n> line; staging now publishes 1.0.0-staging.<n>.
        for version, previous in (("1.0.0-rc.484", []), ("1.0.0-staging.10", ["1.0.0-rc.484"])):
            self.pin.update(version=version, upgradeFrom=previous)
            self.assertIs(oan_chart.validate_prod(self.pin), self.pin)

    def test_develop_build_in_upgrade_from_is_rejected(self):
        self.pin["upgradeFrom"] = ["0.0.0-develop.468"]
        self.rejected("upgradeFrom")

    def test_moving_commit_is_rejected(self):
        self.pin["repository"] = re.sub(r"[0-9a-f]{40}", "main", self.pin["repository"])
        self.rejected("immutable")

    def test_values_outside_ati_are_rejected(self):
        self.pin["values"]["files"][2]["path"] = "environments/staging/values/livestock.yaml"
        self.rejected("environments/ati")

    def test_unpinned_values_are_rejected(self):
        self.pin["values"]["files"][0]["sha256"] = ""
        self.rejected("sha256")

    def test_upgrade_from_itself_is_rejected(self):
        self.pin["upgradeFrom"] = [self.pin["version"]]
        self.rejected("upgradeFrom")

    def test_other_release_is_rejected(self):
        self.pin["namespace"] = "farmer"
        self.rejected("namespace live")


class RequireCurrentTests(unittest.TestCase):
    def setUp(self):
        self.pin = copy.deepcopy(PIN)
        # The next move: ATI runs 1.0.0-rc.484, the newest UAT rc is 1.0.0-staging.10.
        self.pin.update(version="1.0.0-staging.10", upgradeFrom=["1.0.0-rc.484"])

    def test_committed_pin_redeploys_what_ati_runs(self):
        self.assertIn("redeploy", oan_chart.require_current(PIN, metadata(PIN["version"])))

    def test_redeploy_of_the_pinned_chart(self):
        self.assertIn("redeploy", oan_chart.require_current(self.pin, metadata("1.0.0-staging.10")))

    def test_upgrade_from_a_listed_version_across_the_version_lines(self):
        self.assertIn("upgrade", oan_chart.require_current(self.pin, metadata("1.0.0-rc.484")))

    def test_unlisted_version_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.8"))

    def test_downgrade_is_blocked(self):
        self.pin.update(version="1.0.0-rc.484", upgradeFrom=[])
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.10"))

    def test_missing_release_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "no prod release"):
            oan_chart.require_current(self.pin, "")

    def test_other_chart_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "runs chart"):
            oan_chart.require_current(self.pin, metadata("1.0.0-staging.10", chart="openg2p-farmer-registry"))


class ClusterTests(unittest.TestCase):
    def test_prod_kubeconfig(self):
        text = KUBECONFIG % PIN["cluster"]["apiServers"][0]
        self.assertIn("prod only", oan_chart.check_cluster(PIN, text, "prod-livestock-kubeconfig"))

    def test_other_credential_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "credential"):
            oan_chart.check_cluster(PIN, KUBECONFIG % PIN["cluster"]["apiServers"][0], "staging-rke2-kubeconfig")

    def test_staging_server_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "server"):
            oan_chart.check_cluster(PIN, KUBECONFIG % "https://10.0.1.212:6443", "prod-livestock-kubeconfig")


class ProdPipelineTests(unittest.TestCase):
    def test_operator_pipeline_quotes_are_balanced(self):
        # Jenkins compiles operator.groovy only when someone runs it: an apostrophe inside a single-quoted string (such
        # as "repository's") ends the string, and every operator action then fails to start.
        lines = (ROOT / "ci/pipelines/operator.groovy").read_text(encoding="utf-8").splitlines()
        odd = [n for n, line in enumerate(lines, 1)
               if not line.lstrip().startswith("//") and len(re.findall(r"(?<!\\)'", line)) % 2]
        self.assertEqual(odd, [], "lines with an unbalanced single quote in ci/pipelines/operator.groovy")

    def test_prod_actions_run_only_on_main_and_deploy_needs_a_backup(self):
        operator = (ROOT / "ci/pipelines/operator.groovy").read_text(encoding="utf-8")
        # main runs the prod actions and the dashboard promotions (which only read staging), nothing that builds.
        self.assertIn("env.BRANCH_NAME == 'main' ? ['dashboard-api-promote-main', 'dashboard-ui-promote-main', "
                      "'prod-dry-run', 'prod-deploy']", operator)
        self.assertIn("prod-deploy needs PROD_BACKUP_REF", operator)
        self.assertIn("submitter: 'admin'", operator)

    def test_deploy_script_checks_before_it_upgrades(self):
        script = (ROOT / "ci/deploy/deploy-prod.sh").read_text(encoding="utf-8")
        order = ["check-cluster prod", "require-deployable prod", "verify prod", "values-files prod",
                 "require-current prod", "hosts-check prod", "--dry-run=server", "--atomic --wait"]
        positions = [script.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("PROD_BACKUP_REF", script)
        self.assertNotIn("--reuse-values", script)
        self.assertNotIn("--reset-values", script)


def built_archive(directory, version="1.0.27-rc.5", name="openg2p-livestock-registry", ready="true", platform=None):
    platform = platform or PIN["platformVersion"]
    chart = "\n".join([
        "apiVersion: v2", "name: %s" % name, "version: %s" % version, "appVersion: %s" % platform,
        "dependencies:", "- alias: registry", "  name: openg2p-registry",
        "  repository: https://openg2p.github.io/openg2p-helm", "  version: %s" % platform,
        "annotations:", "  oan.org/promotion-ready: \"%s\"" % ready,
        "  oan.org/source-commit: %s" % ("a" * 40), "  oan.org/promoted-from: 1.0.27-staging.50", ""])
    sub = "apiVersion: v2\nname: openg2p-registry\nversion: %s\n" % platform
    path = Path(directory) / ("%s-%s.tgz" % (name, version))
    with tarfile.open(path, "w:gz") as tar:
        for member, text in ((name + "/Chart.yaml", chart), (name + "/charts/openg2p-registry/Chart.yaml", sub)):
            data = text.encode()
            info = tarfile.TarInfo(member)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


class BuiltChartTests(unittest.TestCase):
    """A merge to main deploys its own release candidate with the rest of the committed pin."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_built_chart_replaces_only_the_chart(self):
        archive = built_archive(self.tmp.name)
        pin = oan_chart.built_pin(copy.deepcopy(PIN), str(archive))
        self.assertEqual(pin["version"], "1.0.27-rc.5")
        self.assertEqual(pin["sourceCommit"], "a" * 40)
        self.assertEqual(pin["values"], PIN["values"])
        self.assertEqual(pin["cluster"], PIN["cluster"])
        self.assertIn(PIN["version"], pin["upgradeFrom"])
        oan_chart.verify(str(archive), pin)

    def test_profile_reads_the_built_chart_from_the_environment(self):
        archive = built_archive(self.tmp.name)
        os.environ[oan_chart.BUILT_CHART] = str(archive)
        self.addCleanup(os.environ.pop, oan_chart.BUILT_CHART)
        self.assertEqual(oan_chart.prod_profile()["version"], "1.0.27-rc.5")

    def test_only_a_release_candidate(self):
        with self.assertRaisesRegex(ValueError, "only its release candidate"):
            oan_chart.built_pin(copy.deepcopy(PIN), str(built_archive(self.tmp.name, version="1.0.27-staging.50")))

    def test_other_chart_and_unready_chart_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "built chart is not"):
            oan_chart.built_pin(copy.deepcopy(PIN), str(built_archive(self.tmp.name, name="openg2p-farmer-registry")))
        with self.assertRaisesRegex(ValueError, "not promotion ready"):
            oan_chart.built_pin(copy.deepcopy(PIN), str(built_archive(self.tmp.name, ready="false")))

    def test_replaces_the_pin_or_an_older_release_candidate_never_a_newer_one(self):
        pin = oan_chart.built_pin(copy.deepcopy(PIN), str(built_archive(self.tmp.name)))
        self.assertIn("upgrade", oan_chart.require_current(pin, metadata(PIN["version"])))
        self.assertIn("older", oan_chart.require_current(pin, metadata("1.0.27-rc.4")))
        self.assertIn("redeploy", oan_chart.require_current(pin, metadata("1.0.27-rc.5")))
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(pin, metadata("1.0.27-rc.6"))
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(pin, metadata("1.0.27-staging.1"))

    def test_the_committed_pin_alone_accepts_no_release_candidate_it_does_not_list(self):
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(copy.deepcopy(PIN), metadata("1.0.0-rc.1"))


class GoingBackTests(unittest.TestCase):
    """After a merge into main deployed a release candidate the pin does not list, the operator can go back to the pin."""
    def test_going_back_from_a_newer_release_candidate_needs_its_name(self):
        pin = copy.deepcopy(PIN)
        with self.assertRaisesRegex(ValueError, "PROD_LEAVE_VERSION"):
            oan_chart.require_current(pin, metadata("9.9.9-rc.999"))
        self.assertIn("go back", oan_chart.require_current(pin, metadata("9.9.9-rc.999"), leave="9.9.9-rc.999"))

    def test_the_named_version_must_be_the_one_prod_runs(self):
        with self.assertRaisesRegex(ValueError, "but prod runs"):
            oan_chart.require_current(copy.deepcopy(PIN), metadata("9.9.9-rc.999"), leave="9.9.9-rc.998")
        with self.assertRaisesRegex(ValueError, "must be a staging rc"):
            oan_chart.require_current(copy.deepcopy(PIN), metadata("0.0.0-develop.1"), leave="0.0.0-develop.1")

    def test_a_main_build_ignores_it(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pin = oan_chart.built_pin(copy.deepcopy(PIN), str(built_archive(tmp.name, version="1.0.27-rc.5")))
        with self.assertRaisesRegex(ValueError, "neither the pinned"):
            oan_chart.require_current(pin, metadata("1.0.27-rc.6"), leave="1.0.27-rc.6")

    def test_operator_passes_it_and_main_build_drops_it(self):
        operator = (ROOT / "ci/pipelines/operator.groovy").read_text(encoding="utf-8")
        self.assertIn("string(name: 'PROD_LEAVE_VERSION'", operator)
        self.assertIn("env.PROD_LEAVE_VERSION = params.PROD_LEAVE_VERSION", operator)
        script = (ROOT / "ci/deploy/deploy-prod.sh").read_text(encoding="utf-8")
        self.assertLess(script.index('export OAN_BUILT_CHART="${built[0]}"'), script.index("unset PROD_LEAVE_VERSION"))


class MainDeploysProdTests(unittest.TestCase):
    def test_main_publishes_then_dry_runs_then_deploys_its_release_candidate(self):
        main = (ROOT / "ci/pipelines/main.groovy").read_text(encoding="utf-8")
        order = ["stage('Checks green')", "stage('Promote release candidate')", "stash name: 'built-chart'",
                 "stage('Publish release candidate')", "stage('Deploy prod')", "agent { label 'ati-prod-deploy' }",
                 "unstash 'built-chart'", 'BUILT_CHART_DIR="$PWD/built-chart" DRY_RUN=1 bash ci/deploy/deploy-prod.sh',
                 'BUILT_CHART_DIR="$PWD/built-chart" DRY_RUN=0 bash ci/deploy/deploy-prod.sh']
        positions = [main.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("credentialsId: 'prod-livestock-kubeconfig'", main)
        self.assertNotIn("input ", main)

    def test_deploy_script_skips_the_backup_only_for_a_main_build(self):
        script = (ROOT / "ci/deploy/deploy-prod.sh").read_text(encoding="utf-8")
        self.assertIn('export OAN_BUILT_CHART="${built[0]}"', script)
        self.assertIn('elif [ "${DRY_RUN:-0}" != 1 ] && [ -z "${PROD_BACKUP_REF:-}" ]; then', script)
        self.assertLess(script.index("export OAN_BUILT_CHART"), script.index("check-cluster prod"))


if __name__ == "__main__":
    unittest.main()
