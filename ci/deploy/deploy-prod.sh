#!/usr/bin/env bash
# Deploy to prod: ATI's oan-cluster, release livestock-registry in namespace live. Two callers:
# - a merge to main (ci/pipelines/main.groovy): BUILT_CHART_DIR holds the release candidate that build packaged, and it
#   replaces the chart of the pin (OAN_BUILT_CHART in ci/deploy/oan_chart.py); everything else comes from the pin;
# - the operator actions prod-dry-run and prod-deploy on main (ci/pipelines/prod.groovy): the pinned chart
#   (ci/deploy/oan-chart-prod.json), to redeploy it or go back to it.
# By hand, from a host ATI allows:
#
#   KUBECONFIG=<prod kubeconfig> DRY_RUN=1 ci/deploy/deploy-prod.sh                       # server dry run, nothing applied
#   KUBECONFIG=<prod kubeconfig> PROD_BACKUP_REF=<backup id> ci/deploy/deploy-prod.sh      # upgrade to the pin
#   KUBECONFIG=<prod kubeconfig> BUILT_CHART_DIR=built-chart ci/deploy/deploy-prod.sh      # upgrade to a main build
#
# The chart is a staging rc that UAT ran, checked against its sha256. Values, in order: oan-helm's environments/ati at
# the pinned commit (the domain, the release's web addresses, its own values), each checked against its sha256; the
# same layers as oan-helm environments/ati/install/livestock.sh. The release must already exist (the first install is
# livestock.sh) and runs either the pinned chart or one named in the pin's upgradeFrom.
#
# An upgrade of the pinned chart needs PROD_BACKUP_REF: the reference of the livestock database dumps taken for this
# deploy (docs/prod-rollback.md). A main build deploys without one, as Farmer's does (decided 2027-01-01). Startup
# migrations and the db-seed hook change the database in place, and neither --atomic nor helm rollback undoes that. --atomic restores the previous revision's objects and images when the upgrade fails.
#
# The dashboards (docs/operations/dashboard-production.md): the dashboard API image layer from
# ci/deploy/dashboard-api-prod.json comes last (nothing while it is not promoted: the chart's own image, as before),
# checked in the render before the upgrade and on the pods after it (ci/dashboard/verify-prod.sh api). Then the
# dashboard UI release, ci/deploy/deploy-prod-dashboard-ui.sh (nothing while ci/deploy/dashboard-ui-prod.json is not
# promoted). Both pins are checked before anything changes.
set -euo pipefail
: "${KUBECONFIG:?bind the prod kubeconfig (Jenkins credential prod-livestock-kubeconfig)}"
ns=live release=livestock-registry chart_name=openg2p-livestock-registry
HELM_IMAGE=${HELM_IMAGE:-alpine/helm:3.19.0}
KUBECTL_IMAGE=${KUBECTL_IMAGE:-registry.k8s.io/kubectl:v1.31.4}
work=$(mktemp -d "$PWD/.prod-deploy.XXXXXX")
trap 'rm -rf "$work"' EXIT

# The controller has neither helm nor kubectl: both run from pinned images, with the kubeconfig read-only.
helm() {
  docker run --rm --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e KUBECONFIG=/kubeconfig \
    -v "$KUBECONFIG:/kubeconfig:ro" -v "$PWD:$PWD" -w "$PWD" "$HELM_IMAGE" "$@"
}
kubectl() {
  docker run --rm --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e KUBECONFIG=/kubeconfig \
    -v "$KUBECONFIG:/kubeconfig:ro" "$KUBECTL_IMAGE" "$@"
}
fetch() {  # fetch <url> <sha256> <path>
  curl -fsSL --retry 3 -o "$3" "$1"
  [ "$(sha256sum "$3" | cut -d' ' -f1)" = "$2" ] || { echo "STOP: $1 does not match its pinned sha256" >&2; exit 1; }
}
chart() { python3 ci/deploy/oan_chart.py "$@"; }

if [ -n "${BUILT_CHART_DIR:-}" ]; then
  built=("$BUILT_CHART_DIR"/"$chart_name"-*.tgz)
  [ "${#built[@]}" = 1 ] && [ -f "${built[0]}" ] \
    || { echo "STOP: $BUILT_CHART_DIR must hold exactly one $chart_name archive" >&2; exit 1; }
  export OAN_BUILT_CHART="${built[0]}"
  unset PROD_LEAVE_VERSION   # a main build only moves forward
elif [ "${DRY_RUN:-0}" != 1 ] && [ -z "${PROD_BACKUP_REF:-}" ]; then
  echo "STOP: set PROD_BACKUP_REF to the livestock database backup taken for this deploy (docs/prod-rollback.md)" >&2
  exit 1
fi

echo "== cluster"
chart check-cluster prod "$KUBECONFIG" --credential "${KUBECONFIG_CREDENTIAL:-prod-livestock-kubeconfig}" | sed 's/^/   /'

echo "== chart"
chart require-deployable prod prod
version=$(chart version prod)
archive="$work/$chart_name-$version.tgz"
if [ -n "${OAN_BUILT_CHART:-}" ]; then
  cp "$OAN_BUILT_CHART" "$archive"
  echo "   $version, packaged by this main build"
else
  read -r _ digest < <(python3 -c "import json; p=json.load(open('ci/deploy/oan-chart-prod.json'))['registry']; print(p['version'], p['sha256'])")
  fetch "$(chart url prod)" "$digest" "$archive"
fi
chart verify prod "$archive" | sed 's/^/   /'

echo "== values"
flags=()
n=0
while read -r url sha; do
  n=$((n + 1))
  file="$work/$n-$(basename "$url")"
  fetch "$url" "$sha" "$file"
  flags+=(-f "$file")
  echo "   $url"
done < <(chart values-files prod)
# Last, so no layer above can change it: the dashboard API image promoted from its repository's main.
python3 ci/deploy/dashboard_prod.py api check | sed 's/^/   /'
python3 ci/deploy/dashboard_prod.py ui check | sed 's/^/   /'   # before the registry changes: a bad UI pin stops here
if [ "$(python3 ci/deploy/dashboard_prod.py api promoted)" = true ]; then
  python3 ci/deploy/dashboard_prod.py api values "$work/dashboard-api.yaml"
  flags+=(-f "$work/dashboard-api.yaml")
  echo "   ci/deploy/dashboard-api-prod.json"
fi

echo "== running release"
helm get metadata "$release" -n "$ns" -o json > "$work/metadata.json" 2>/dev/null || : > "$work/metadata.json"
chart require-current prod "$work/metadata.json" | sed 's/^/   /'
helm history "$release" -n "$ns" --max 3

echo "== prerequisites (oan-helm environments/ati/install/livestock.sh)"
missing=""
for s in registry-db-admin commons-keycloak master-data-db-user awe-db-user commons-services-staff-portal \
         audit-manager consent-manager commons-minio ecr-creds livestock-farmer-lookup-signing-ed25519; do
  kubectl -n "$ns" get secret "$s" -o name > /dev/null 2>&1 || missing="$missing $s"
done
[ -z "$missing" ] || { echo "STOP: missing Secrets in $ns:$missing" >&2; exit 1; }
kubectl -n "$ns" get service commons-services-awe -o name > /dev/null \
  || { echo "STOP: missing Service $ns/commons-services-awe (the db-seed hook waits for it)" >&2; exit 1; }
ready=$(kubectl -n db-proxy get deploy db-router -o jsonpath='{.status.readyReplicas}' 2>/dev/null || true)
[ "${ready:-0}" -ge 1 ] || { echo "STOP: the database router db-proxy/db-router is not ready" >&2; exit 1; }
echo "   Secrets and Service present; db-router ready ($ready)"

echo "== hosts"
read -r check_url check_sha < <(chart hosts-check prod)
# hosts-check.sh reads values/domain.yaml of its parent folder, as in oan-helm environments/ati.
mkdir -p "$work/install" "$work/values"
fetch "$check_url" "$check_sha" "$work/install/hosts-check.sh"
cp "$work/1-domain.yaml" "$work/values/domain.yaml"
helm template "$release" "$archive" -n "$ns" "${flags[@]}" > "$work/render.yaml"
sh "$work/install/hosts-check.sh" < "$work/render.yaml"

echo "== dashboard API (render)"
python3 ci/deploy/dashboard_prod.py api check-render "$work/render.yaml"

if [ "${DRY_RUN:-0}" = 1 ]; then
  echo "== dry run (nothing applied)"
  helm upgrade "$release" "$archive" -n "$ns" "${flags[@]}" --dry-run=server --hide-secret \
    | awk '/^kind: /{k=$2} /^  name: /{if(k){print k, $2; k=""}}' | sort | uniq -c | sort -k2
  # The dashboard UI release, as prod-deploy would deliver it after the registry (nothing while not promoted).
  DRY_RUN=1 bash ci/deploy/deploy-prod-dashboard-ui.sh
  exit 0
fi

echo "== upgrade to $chart_name $version (backup: ${PROD_BACKUP_REF:-none, merge to main})"
helm upgrade "$release" "$archive" -n "$ns" "${flags[@]}" --atomic --wait --timeout 30m
helm history "$release" -n "$ns" --max 2
kubectl -n "$ns" logs job/livestock-registry-sanity --tail=3 2>/dev/null || echo "   (no sanity job log)"

echo "== dashboard API (delivered)"
bash ci/dashboard/verify-prod.sh api

# Its own release, after the registry whose dashboard API it reads: ci/deploy/dashboard-ui-prod.json.
bash ci/deploy/deploy-prod-dashboard-ui.sh
