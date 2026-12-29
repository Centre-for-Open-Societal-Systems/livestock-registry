#!/usr/bin/env python3
"""Build the Livestock Registry's Superset dashboard bundle.

    python scripts/build_dashboards.py

writes helm/openg2p-livestock-registry/files/lsr-dashboards.zip. The chart ships it in a ConfigMap, and the platform
chart's dashboards Job imports it into the namespace's Superset on every install and upgrade (registry.dashboards),
under per-release names. A developer tool: it never runs in a deployment. Adapted from OpenG2P's Livestock Registry
1.0.2, whose dashboards read other views.

- The charts read the reporting views (docker/db-seed/reporting_views.sql), never the register tables. When a view's
  columns change, change COLUMNS and rebuild; test/test_dashboards.py compares them.
- Asset UUIDs and ZIP timestamps are fixed, so a rebuild without changes gives the same content, and an import updates
  the dashboards instead of duplicating them.
- Only chart types that both Superset 4.0.1 (deployed) and 6.x have.
"""

from __future__ import annotations

import uuid
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "helm/openg2p-livestock-registry/files/lsr-dashboards.zip"

# Do not change: the asset UUIDs derive from it, and a new one would duplicate every dashboard on the next import.
NS = uuid.UUID("0b6f7c52-6f0e-4d55-9a3c-7d1f1e2a9c48")
BUNDLE = "lsr_dashboards"
DB_NAME = "LSR"
SCHEMA = "public"
TIMESTAMP = "2026-12-29T00:00:00+00:00"
ZIP_TIME = (2026, 12, 29, 0, 0, 0)

ANIMAL = "lr_rpt_animal"
HOLDING = "lr_rpt_holding"
PLACES = [(name, "text") for name in ("region_name", "zone_name", "woreda_name", "kebele_name",
                                      "region_code", "zone_code", "woreda_code", "kebele_code")]
COLUMNS = {
    HOLDING: [("holding_id", "text"), ("record_status", "text"), ("state", "text"), ("registration_date", "date"),
              ("keeper_key", "text"), ("keeper_gender", "text"), *PLACES,
              ("animal_lines", "bigint"), ("heads", "bigint"), ("species_count", "bigint")],
    ANIMAL: [("animal_id", "text"), ("holding_id", "text"), ("record_status", "text"),
             ("holding_record_status", "text"), ("holding_state", "text"), ("registration_date", "date"),
             ("keeper_key", "text"), ("species", "text"), ("species_name", "text"), ("breed", "text"),
             ("breed_name", "text"), ("sex", "text"), ("health_status", "text"), ("vaccination_status", "text"),
             ("heads", "bigint"), *PLACES],
}


def uid(*parts) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def slug(name: str) -> str:
    """Filename-safe; the importer skips files starting with '_'."""
    return "".join(ch if ch.isalnum() else "_" for ch in name).strip("_")


# ----------------------------------------------------------------- metrics


def sql_metric(expr, label):
    return {"expressionType": "SQL", "sqlExpression": expr, "label": label, "hasCustomLabel": True}


# The views keep every record; the dashboards count active ones. One animal line can hold several heads (poultry,
# beehives), so animals are summed, not counted.
ACTIVE_ANIMAL = "record_status = 'ACTIVE' AND holding_record_status = 'ACTIVE'"
ACTIVE_HOLDING = "record_status = 'ACTIVE'"
ANIMALS = sql_metric(f"SUM(heads) FILTER (WHERE {ACTIVE_ANIMAL})", "Animals")
HOLDINGS = sql_metric(f"COUNT(*) FILTER (WHERE {ACTIVE_HOLDING})", "Holdings")
KEEPERS = sql_metric(f"COUNT(DISTINCT keeper_key) FILTER (WHERE {ACTIVE_HOLDING})", "Keepers")
HOLDING_ANIMALS = sql_metric(f"SUM(heads) FILTER (WHERE {ACTIVE_HOLDING})", "Animals")
AVERAGE_HERD = sql_metric(f"AVG(heads) FILTER (WHERE {ACTIVE_HOLDING})", "Animals per holding")

# ------------------------------------------------------------------ charts


def big(name, dataset, metric, subheader=""):
    return {"name": name, "dataset": dataset, "viz_type": "big_number_total",
            "params": {"metric": metric, "subheader": subheader, "y_axis_format": "SMART_NUMBER"}}


def bar(name, dataset, x, metrics, series=None, row_limit=100, sort_desc=True):
    return {"name": name, "dataset": dataset, "viz_type": "echarts_timeseries_bar",
            "params": {"x_axis": x, "metrics": metrics, "groupby": series or [], "row_limit": row_limit,
                       "orientation": "vertical", "x_axis_sort_asc": not sort_desc, "sort_series_type": "sum",
                       "y_axis_format": "SMART_NUMBER", "rich_tooltip": True}}


def pie(name, dataset, groupby, metric, row_limit=25):
    return {"name": name, "dataset": dataset, "viz_type": "pie",
            "params": {"groupby": groupby, "metric": metric, "row_limit": row_limit, "donut": True,
                       "show_labels": True, "label_type": "key_percent", "number_format": "SMART_NUMBER"}}


def table(name, dataset, groupby, metrics, row_limit=200):
    return {"name": name, "dataset": dataset, "viz_type": "table",
            "params": {"query_mode": "aggregate", "groupby": groupby, "metrics": metrics, "row_limit": row_limit,
                       "include_search": True, "order_desc": True, "server_pagination": False}}


def by_month(name, dataset, metrics):
    chart = bar(name, dataset, "registration_date", metrics, sort_desc=False)
    chart["params"]["time_grain_sqla"] = "P1M"
    return chart


def build_charts():
    """Every chart, by dashboard."""
    return {
        "Livestock Overview": [
            big("Animals", ANIMAL, ANIMALS),
            big("Holdings", HOLDING, HOLDINGS),
            big("Keepers", HOLDING, KEEPERS),
            big("Average herd", HOLDING, AVERAGE_HERD, "animals per holding"),
            pie("Animals by species", ANIMAL, ["species_name"], ANIMALS),
            bar("Animals by species and sex", ANIMAL, "species_name", [ANIMALS], series=["sex"]),
            bar("Animals by region and species", ANIMAL, "region_name", [ANIMALS], series=["species_name"]),
            bar("Animals by breed", ANIMAL, "breed_name", [ANIMALS], row_limit=25),
            by_month("Holdings registered by month", HOLDING, [HOLDINGS]),
            pie("Holdings by approval state", HOLDING, ["state"], HOLDINGS),
            table("Holdings by region", HOLDING, ["region_name"], [HOLDINGS, KEEPERS, HOLDING_ANIMALS, AVERAGE_HERD]),
        ],
        "Animal Health": [
            pie("Animals by health status", ANIMAL, ["health_status"], ANIMALS),
            pie("Animals by vaccination status", ANIMAL, ["vaccination_status"], ANIMALS),
            bar("Health status by species", ANIMAL, "species_name", [ANIMALS], series=["health_status"]),
            bar("Vaccination status by species", ANIMAL, "species_name", [ANIMALS], series=["vaccination_status"]),
            table("Vaccination status by region", ANIMAL, ["region_name", "species_name", "vaccination_status"],
                  [ANIMALS]),
        ],
    }


# Native filters: (column, label). A filter lists the values of the dataset most of the dashboard's charts read.
FILTERS = [("region_name", "Region"), ("species_name", "Species")]

# ----------------------------------------------------------- YAML emitters


def column_entry(name, dtype):
    t = (dtype or "").upper()
    if "INT" in t:
        gen, is_dttm = "BIGINT", False
    elif any(k in t for k in ("DOUBLE", "NUMERIC", "REAL")):
        gen, is_dttm = "DOUBLE PRECISION", False
    elif "BOOL" in t:
        gen, is_dttm = "BOOLEAN", False
    elif "TIMESTAMP" in t or "DATE" in t:
        gen, is_dttm = "TIMESTAMP WITHOUT TIME ZONE", True
    else:
        gen, is_dttm = "VARCHAR", False
    return {"column_name": name, "verbose_name": None, "is_dttm": is_dttm, "is_active": True, "type": gen,
            "advanced_data_type": None, "groupby": True, "filterable": True, "expression": None,
            "description": None, "python_date_format": None, "extra": None}


def dataset_yaml(name, db_uuid, columns):
    return {"table_name": name, "main_dttm_col": None, "description": f"Livestock Registry reporting view {name}",
            "default_endpoint": None, "offset": 0, "cache_timeout": None, "schema": SCHEMA, "sql": None,
            "params": None, "template_params": None, "filter_select_enabled": True, "fetch_values_predicate": None,
            "extra": None, "normalize_columns": False, "always_filter_main_dttm": False,
            "uuid": uid("dataset", name),
            "metrics": [{"metric_name": "count", "verbose_name": "COUNT(*)", "metric_type": "count",
                         "expression": "COUNT(*)", "description": None, "d3format": None, "currency": None,
                         "extra": None, "warning_text": None}],
            "columns": columns, "version": "1.0.0", "database_uuid": db_uuid}


def chart_yaml(c, dataset_uuids):
    params = dict(c["params"])
    params.update({"datasource": f"{dataset_uuids[c['dataset']]}__table", "viz_type": c["viz_type"]})
    return {"slice_name": c["name"], "description": c.get("description"), "certified_by": None,
            "certification_details": None, "viz_type": c["viz_type"],
            # A mapping, not a JSON string: the YAML import format wants it structured.
            "params": params, "query_context": None, "cache_timeout": None, "uuid": uid("chart", c["name"]),
            "version": "1.0.0", "dataset_uuid": dataset_uuids[c["dataset"]]}


def dashboard_yaml(title, charts, filters):
    """Charts laid out on the 12-column grid (big numbers 3 wide, the rest 6), with native filters."""
    pos = {"DASHBOARD_VERSION_KEY": "v2",
           "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
           "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": [], "parents": ["ROOT_ID"]}}
    row, used, index = [], 0, 0

    def flush():
        nonlocal row, used, index
        if not row:
            return
        rid = f"ROW-{index}"
        pos[rid] = {"type": "ROW", "id": rid, "children": [c[0] for c in row], "parents": ["ROOT_ID", "GRID_ID"],
                    "meta": {"background": "BACKGROUND_TRANSPARENT"}}
        pos["GRID_ID"]["children"].append(rid)
        for cid, meta in row:
            meta["parents"] = ["ROOT_ID", "GRID_ID", rid]
            pos[cid] = meta
        row, used, index = [], 0, index + 1

    for i, c in enumerate(charts):
        width = 3 if c["viz_type"] == "big_number_total" else 6
        height = 30 if c["viz_type"] == "big_number_total" else 50
        if c["viz_type"] == "table":
            width = 12
        if used + width > 12:
            flush()
        cid = f"CHART-{i}"
        row.append((cid, {"type": "CHART", "id": cid, "children": [],
                          "meta": {"chartId": 0, "width": width, "height": height,
                                   "uuid": uid("chart", c["name"]), "sliceName": c["name"]}}))
        used += width
    flush()

    native = [{"id": f"NATIVE_FILTER-{uid('filter', title, col)[:8]}", "name": label, "filterType": "filter_select",
               "targets": [{"datasetUuid": ds, "column": {"name": col}}],
               "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}},
               "cascadeParentIds": [], "scope": {"rootPath": ["ROOT_ID"], "excluded": []}, "type": "NATIVE_FILTER",
               "description": "", "chartsInScope": [], "tabsInScope": [],
               "controlValues": {"multiSelect": True, "enableEmptyFilter": False, "searchAllOptions": False,
                                 "inverseSelection": False}}
              for col, label, ds in filters]
    return {"dashboard_title": title, "description": None, "css": "", "slug": None, "uuid": uid("dashboard", title),
            "position": pos,
            "metadata": {"color_scheme": None, "refresh_frequency": 0, "expanded_slices": {},
                         "timed_refresh_immune_slices": [], "cross_filters_enabled": True,
                         "native_filter_configuration": native},
            "version": "1.0.0"}


def build():
    """The bundle's files: {path in the ZIP: document}."""
    db_uuid = uid("database", DB_NAME)
    datasets = {view: uid("dataset", view) for view in COLUMNS}
    files = {
        f"{BUNDLE}/metadata.yaml": {"version": "1.0.0", "type": "Dashboard", "timestamp": TIMESTAMP},
        # The dashboards Job replaces the connection with the release's own.
        f"{BUNDLE}/databases/{DB_NAME}.yaml": {
            "database_name": DB_NAME, "cache_timeout": None,
            "sqlalchemy_uri": "postgresql+psycopg2://postgres:XXXXX@commons-postgresql:5432/livestock_registry",
            "expose_in_sqllab": True, "allow_run_async": False, "allow_ctas": False, "allow_cvas": False,
            "allow_dml": False, "allow_file_upload": False, "extra": {"allows_virtual_table_explore": True},
            "uuid": db_uuid, "version": "1.0.0"},
    }
    for view, columns in COLUMNS.items():
        files[f"{BUNDLE}/datasets/{DB_NAME}/{view}.yaml"] = dataset_yaml(
            view, db_uuid, [column_entry(name, dtype) for name, dtype in columns])
    for title, charts in build_charts().items():
        for chart in charts:
            path = f"{BUNDLE}/charts/{slug(chart['name'])}.yaml"
            if path in files:
                raise SystemExit(f"duplicate chart name: {chart['name']!r} (names seed the UUIDs)")
            files[path] = chart_yaml(chart, datasets)
        used = [chart["dataset"] for chart in charts]
        main_dataset = datasets[max(used, key=used.count)]
        files[f"{BUNDLE}/dashboards/{slug(title)}.yaml"] = dashboard_yaml(
            title, charts, [(column, label, main_dataset) for column, label in FILTERS])
    return files


def write(files, out: Path):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path, doc in files.items():
            info = zipfile.ZipInfo(path, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    write(build(), OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
