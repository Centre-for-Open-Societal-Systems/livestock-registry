#!/usr/bin/env python3
"""Remove settings the chart no longer has, or now sets itself, from a release's saved values.

The New Dev deploy feeds the live release's values (`helm get values --all`) back in, so a setting of an
earlier chart would stay on the release for ever. Passing `null` to helm is not enough: the chart has no
default for the key, the null stays in the merged values and the platform template renders an empty entry.
The same feedback keeps an old value of a setting whose value the chart has changed since: dropping the saved
one lets the chart's value through.
Prints key names only, never a value.
"""
from pathlib import Path
import sys

try:
    import yaml
except ModuleNotFoundError:
    # The deploy node has no site packages: the same copy ci/deploy/oan_chart.py falls back to.
    sys.path.append(str(Path(__file__).with_name("vendor")))
    import yaml

LEGACY = [("registry", workload, source, "APPROVER_RESOLVER_SECRET")
          for workload in ("staffApi", "dbSeed") for source in ("envVars", "envVarsFrom")]
# Settings the chart sets itself; releases saved earlier values before the chart changed them.
FROM_CHART = [
    ("registry", "celeryWorker", "envVars", "REGISTRY_CELERY_WORKERS_DB_POOL_RECYCLE"),
    ("ecrPullSecret", "awsCliImage"),
    ("ecrPullSecret", "kubectlImage"),
    ("sampleApproverPassword", "image"),
    ("registry", "celeryBeat", "initContainers"),
    ("ecrPullSecret", "podSecurityContext"),
    ("ecrPullSecret", "securityContext"),
    ("sampleApproverPassword", "podSecurityContext"),
    ("sampleApproverPassword", "securityContext"),
]


def drop(values):
    """Delete the legacy and chart-owned keys from the values in place; return the paths removed."""
    removed = []
    for path in LEGACY + FROM_CHART:
        node = values
        for key in path[:-1]:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, dict) and path[-1] in node:
            del node[path[-1]]
            removed.append(".".join(path))
    return removed


if __name__ == "__main__":
    file = Path(sys.argv[1])
    values = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    removed = drop(values)
    if removed:
        file.write_text(yaml.safe_dump(values, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print("Dropped from the saved values: " + ", ".join(removed))
