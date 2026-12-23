#!/usr/bin/env bash
# Render ci/connector/chart with the livestock-connector values and check what
# the upgrade relies on. Offline; needs helm.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
out=$(mktemp)
base=$(mktemp)
trap 'rm -f "$out" "$base"' EXIT
helm lint chart -f livestock-connector.values.yaml > /dev/null
helm template livestock-connector chart -n livestock -f livestock-connector.values.yaml > "$base"
helm lint chart -f livestock-connector.values.yaml -f definitions.newdev.yaml > /dev/null
helm template livestock-connector chart -n livestock -f livestock-connector.values.yaml -f definitions.newdev.yaml > "$out"
digest=sha256:7eab1f5bb5300d582a859f494eb5e81ccd974927de4e12acb12cc2f99158c210
test "$(grep -c "image: \"379220350808.dkr.ecr.ap-south-1.amazonaws.com/eoan/livestock-registry/registry-connector-api@$digest\"" "$out")" -eq 4  # api, worker, beat and the definitions Job
ui_digest=sha256:a228c772beff628821b169279e36704f155ee9aa871572c25d4f1383189b9fdd
grep -q "image: \"379220350808.dkr.ecr.ap-south-1.amazonaws.com/eoan/livestock-registry/registry-connector-ui@$ui_digest\"" "$out"
for name in CONNECTOR_VALIDATE_MAPPED_PAYLOAD CONNECTOR_SIGNING_KID CONNECTOR_SIGNING_KEY_PEM; do
  # api, worker and beat each render it in the container and in the postgres-checker init container.
  test "$(grep -c "name: $name\$" "$out")" -eq 6
done
grep -q 'name: livestock-farmer-lookup-signing-ed25519' "$out"
grep -q -- '- "istio-system/development"' "$out"
grep -q 'connector-livestock-registry.development.oanstaging.com' "$out"
# Without definitions the chart renders no Job; with them, exactly the post-upgrade definitions hook.
if grep -q 'kind: Job' "$base"; then echo "FAIL: the chart renders a Job without definitions" >&2; exit 1; fi
test "$(grep -c 'kind: Job' "$out")" -eq 1
grep -q 'helm.sh/hook: post-install,post-upgrade' "$out"
grep -q 'name: livestock-connector-definitions$' "$out"
grep -q 'Livestock ODK Central' "$out"
grep -q 'Approved Farmer reference refresh v1' "$out"  # listed under retired, so the upgrade deletes it
helm lint chart -f livestock-connector.values.yaml -f definitions.staging.yaml > /dev/null
# Staging: the release values plus the digests the staging pipeline writes (any digests here).
staging=$(mktemp)
trap 'rm -f "$out" "$base" "$staging"' EXIT
sd=sha256:$(printf 'a%.0s' $(seq 1 64))
sui=sha256:$(printf 'b%.0s' $(seq 1 64))
repo=379220350808.dkr.ecr.ap-south-1.amazonaws.com/eoan/livestock-registry
override='{"api":{"image":{"repository":"'$repo'/registry-connector-api","tag":"t","digest":"'$sd'"}},"worker":{"image":{"repository":"'$repo'/registry-connector-api","tag":"t","digest":"'$sd'"}},"beat":{"image":{"repository":"'$repo'/registry-connector-api","tag":"t","digest":"'$sd'"}},"ui":{"image":{"repository":"'$repo'/registry-connector-ui","tag":"t","digest":"'$sui'"}}}'
echo "$override" > "$staging.json"
helm lint chart -f livestock-connector.staging.values.yaml -f "$staging.json" -f definitions.staging.yaml > /dev/null
helm template livestock-connector chart -n live -f livestock-connector.staging.values.yaml -f "$staging.json" -f definitions.staging.yaml > "$staging"
rm -f "$staging.json"
test "$(grep -c "image: \"$repo/registry-connector-api@$sd\"" "$staging")" -eq 4  # api, worker, beat and the definitions Job
grep -q "image: \"$repo/registry-connector-ui@$sui\"" "$staging"
if grep -q 'connector-service\|postgres-init:develop' "$staging"; then echo "FAIL: staging renders a retired image or the database init Job" >&2; exit 1; fi
test "$(grep -c 'kind: Job' "$staging")" -eq 1
grep -q 'name: livestock-connector-postgres-init$' "$staging" && { echo "FAIL: staging renders the postgres-init ServiceAccount" >&2; exit 1; }
grep -q 'name: livestock-farmer-lookup-signing-ed25519' "$staging"
grep -q 'connector-livestock-registry.qa.oanstaging.com' "$staging"
grep -q '"istio-system/staging"' "$staging" || { echo "FAIL: the staging route does not bind istio-system/staging" >&2; exit 1; }
grep -q 'livestock_connector_live' "$staging"
# The connector must expect the issuer of the tokens each definitions hook fetches.
check_issuer() {
  local defs=$1 manifest=$2 token_url issuer
  token_url=$(sed -n 's/^ *tokenUrl: *//p' "$defs")
  issuer=${token_url%/protocol/openid-connect/token}
  test -n "$issuer"
  test "$(grep -A1 'name: CONNECTOR_ADMIN_AUTH_ISSUER$' "$manifest" | grep -Fc "value: \"$issuer\"")" -ge 3 || {
    echo "FAIL: $manifest does not configure issuer $issuer" >&2
    exit 1
  }
}
check_issuer definitions.newdev.yaml "$out"
check_issuer definitions.staging.yaml "$staging"
echo "PASS: livestock-connector chart renders the pinned image, signing env, the existing route and the definitions hook"
