#!/usr/bin/env bash
set -euo pipefail

rendered=$(helm template oan-check helm/openg2p-livestock-registry --namespace oan-check)
if grep -Eq 'APPROVER_RESOLVER_SECRET|livestock-approver-resolver' <<<"$rendered"; then
    echo 'Rendered chart contains an approver resolver secret reference.' >&2
    exit 1
fi
