"""The pipeline of develop_agristack: what it publishes, and the one server and job that can deploy it."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PIPELINE = (ROOT / "ci/pipelines/agristack.groovy").read_text(encoding="utf-8")
SERVER = "clusters:\n- cluster:\n    server: https://10.0.1.170:6443\n"


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(0o755)


class PipelineTests(unittest.TestCase):
    def test_only_a_push_to_the_branch_gets_this_pipeline(self):
        jenkinsfile = (ROOT / "Jenkinsfile").read_text(encoding="utf-8")
        self.assertIn("env.CHANGE_ID ? 'dev' : (", jenkinsfile)
        self.assertIn("develop_agristack: 'agristack'", jenkinsfile)
        for name in ("dev", "staging", "main", "operator", "prod"):
            text = (ROOT / "ci/pipelines" / (name + ".groovy")).read_text(encoding="utf-8")
            self.assertNotIn("agristack", text.lower(), name)

    def test_nothing_is_published_before_the_checks_and_deploy_is_last(self):
        order = [PIPELINE.index("stage('%s')" % name) for name in (
            "Test", "Checks green", "Publish images", "Package chart", "Publish chart", "Deploy")]
        self.assertEqual(order, sorted(order))
        self.assertEqual(PIPELINE.count("stage('"), len(order))
        self.assertNotIn("catchError", PIPELINE)
        self.assertNotIn("docker push", PIPELINE.split("stage('Publish images')", 1)[0])

    def test_only_the_job_of_its_own_folder_deploys_and_with_one_credential(self):
        before, deploy = PIPELINE.split("stage('Deploy')", 1)
        self.assertIn("def deploys = env.JOB_NAME == 'Open Agri Stack/livestock-registry/develop_agristack'\n", before)
        self.assertNotIn("kubeconfig", before.lower())
        self.assertIn("environment name: 'DEPLOYS', value: 'true'", deploy)
        self.assertIn("beforeAgent true", deploy)
        self.assertEqual(deploy.count("credentialsId:"), 1)
        self.assertIn("file(credentialsId: 'agristack-kubeconfig'", deploy)
        self.assertIn("deploy-agristack.sh livestock-registry agristack livestock.yaml", deploy)

    def test_the_chart_names_its_own_environment(self):
        script = (ROOT / "ci/deploy/package-chart.sh").read_text(encoding="utf-8")
        branch = script.split('if [ "$BRANCH_NAME" = develop_agristack ]; then', 1)[1].split("fi", 1)[0]
        self.assertIn("namespace=agristack", branch)
        self.assertIn("overlay=environments/agristack/values/livestock.yaml", branch)


@unittest.skipUnless(os.name == "posix", "the deploy script needs a POSIX shell")
class DeployScriptTests(unittest.TestCase):
    """deploy-agristack.sh with stand-in git, curl and docker."""

    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.work))
        self.calls = self.work / "calls"
        (self.work / "bin").mkdir()
        (self.work / "built-chart").mkdir()
        write(self.work / "bin/git", "#!/bin/sh\nprintf '%040d\\trefs/heads/main\\n' 1\n")
        write(self.work / "bin/curl", "#!/bin/sh\nwhile [ \"$1\" != -o ]; do shift; done\necho {} > \"$2\"\n")
        write(self.work / "bin/docker", "#!/bin/sh\necho \"$*\" >> \"$CALLS\"\n"
              "case \" $* \" in *' upgrade '*) exit \"$UPGRADE\" ;; esac\n")

    def deploy(self, config=SERVER, charts=1, upgrade=0):
        (self.work / "config").write_text(config, encoding="utf-8")
        for old in (self.work / "built-chart").iterdir():
            old.unlink()
        for number in range(charts):
            (self.work / "built-chart" / ("chart-%d.tgz" % number)).write_bytes(b"chart")
        if self.calls.exists():
            self.calls.unlink()
        env = dict(os.environ, PATH="%s:%s" % (self.work / "bin", os.environ["PATH"]), CALLS=str(self.calls),
                   KUBECONFIG=str(self.work / "config"), UPGRADE=str(upgrade))
        result = subprocess.run(["bash", str(ROOT / "ci/deploy/deploy-agristack.sh"), "livestock-registry", "agristack",
                                 "livestock.yaml"], cwd=str(self.work), env=env, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        return result.returncode, self.calls.read_text(encoding="utf-8") if self.calls.exists() else ""

    def test_any_other_server_and_any_other_number_of_charts_is_refused(self):
        other = SERVER.replace("10.0.1.170", "10.0.1.171")
        for case in ({"config": other}, {"config": SERVER + other}, {"config": ""}, {"charts": 0}, {"charts": 2}):
            code, calls = self.deploy(**case)
            self.assertNotEqual(code, 0, case)
            self.assertEqual(calls, "", case)

    def test_the_chart_of_the_build_is_installed_and_waited_for(self):
        code, calls = self.deploy()
        self.assertEqual(code, 0)
        self.assertIn("upgrade --install livestock-registry built-chart/chart-0.tgz -n agristack -f ", calls)
        self.assertIn("--wait --timeout 20m", calls)

    def test_a_failed_upgrade_fails_the_build_and_shows_the_release(self):
        code, calls = self.deploy(upgrade=1)
        self.assertNotEqual(code, 0)
        self.assertIn("status livestock-registry -n agristack", calls)


if __name__ == "__main__":
    unittest.main()
