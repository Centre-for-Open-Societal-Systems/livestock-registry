#!/usr/bin/env bash
# Package helm/openg2p-livestock-registry with this build's images into built-chart/, with
# scripts/ci/package_chart.py of oan-helm. The deploy installs that archive and publish-chart.sh
# publishes the same file. .build/image-digests.tsv (component, ECR repository, digest) comes from the stage
# Build & Push Images.
set -euo pipefail
: "${BRANCH_NAME:?Jenkins sets the branch}"
: "${ECR_REGISTRY:?Missing ECR registry}"
: "${IMAGE_TAG:?Missing image tag}"
namespace=livestock
overlay=environments/dev/values/livestock.yaml
if [ "$BRANCH_NAME" = develop_agristack ]; then
  namespace=agristack
  overlay=environments/agristack/values/livestock.yaml
fi
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

while IFS=$'\t' read -r component repository digest; do
  case "$component" in
    staff-api) paths=registry.staffApi.image ;;
    partner-api) paths=registry.partnerApi.image ;;
    celery) paths='registry.celeryWorker.image registry.celeryBeat.image' ;;
    db-seed) paths=registry.dbSeed.image ;;
    sanity-tests) paths=registry.sanity.image ;;
    staff-ui) paths=registry.staffUi.image ;;
    dashboard-api) paths=dashboardApi.image ;;
    *) echo "No chart image for $component" >&2; exit 1 ;;
  esac
  for path in $paths; do
    printf '%s\t%s\t%s@%s\n' "$path" "$ECR_REGISTRY/$repository" "$IMAGE_TAG" "$digest"
  done
done < .build/image-digests.tsv > "$WORK/images.tsv"

git clone --quiet --depth 1 --filter=blob:none --sparse \
  https://github.com/Centre-for-Open-Societal-Systems/oan-helm.git "$WORK/oan-helm"
git -C "$WORK/oan-helm" sparse-checkout set scripts/ci
python3 "$WORK/oan-helm/scripts/ci/package_chart.py" \
  --chart helm/openg2p-livestock-registry --images "$WORK/images.tsv" --output built-chart \
  --source-repository Centre-for-Open-Societal-Systems/livestock-registry \
  --source-commit "$(git rev-parse HEAD)" --subject "$(git log -1 --pretty=%s)" \
  --release livestock-registry --namespace "$namespace" \
  --overlay "$overlay" --branch "$BRANCH_NAME"
