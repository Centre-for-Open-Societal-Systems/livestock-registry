"""The Superset dashboards the chart ships (scripts/build_dashboards.py) against the reporting views they read."""
import importlib.util
import re
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / "helm/openg2p-livestock-registry"
SPEC = importlib.util.spec_from_file_location("build_dashboards", ROOT / "scripts/build_dashboards.py")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def shipped():
    with zipfile.ZipFile(CHART / "files/lsr-dashboards.zip") as bundle:
        return {name: yaml.safe_load(bundle.read(name)) for name in bundle.namelist()}


def view_columns(view):
    """The output names of a view's final SELECT, in order."""
    sql = (ROOT / "docker/db-seed/reporting_views.sql").read_text(encoding="utf-8")
    sql = re.sub(r"--.*", "", sql)
    body = sql.split(f"CREATE MATERIALIZED VIEW {view} AS", 1)[1].split(";", 1)[0]
    select = re.split(r"^SELECT$", body, flags=re.M)[-1]
    select = re.split(r"^FROM ", select, flags=re.M)[0]
    items, depth, item = [], 0, ""
    for char in select:
        depth += (char == "(") - (char == ")")
        if char == "," and not depth:
            items.append(item)
            item = ""
        else:
            item += char
    return [re.split(r"[\s.]+", text.strip())[-1] for text in [*items, item]]


def test_the_shipped_bundle_is_the_built_one():
    assert shipped() == BUILDER.build(), "run python scripts/build_dashboards.py"


def test_the_datasets_have_the_columns_of_the_views():
    for view, columns in BUILDER.COLUMNS.items():
        assert [name for name, _ in columns] == view_columns(view), view


def test_every_chart_groups_by_columns_of_its_view():
    for charts in BUILDER.build_charts().values():
        for chart in charts:
            params = chart["params"]
            used = [*params.get("groupby", []), *([params["x_axis"]] if "x_axis" in params else [])]
            assert set(used) <= {name for name, _ in BUILDER.COLUMNS[chart["dataset"]]}, chart["name"]


def test_the_chart_ships_the_bundle_under_the_name_the_platform_job_mounts():
    template = (CHART / "templates/dashboard-bundle-configmap.yaml").read_text(encoding="utf-8")
    assert "name: {{ .Release.Name }}-dashboard-bundle" in template
    assert 'dashboards.zip: {{ .Files.Get "files/lsr-dashboards.zip" | b64enc | quote }}' in template
    assert 'helm.sh/hook-weight: "49"' in template
