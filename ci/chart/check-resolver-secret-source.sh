#!/usr/bin/env bash
set -euo pipefail

scope=(':(glob)**/*.sql' ':(glob)**/*values*.yaml' ':(glob)**/*values*.yml' \
       ':(glob)**/values/**/*.yaml' ':(glob)**/values/**/*.yml')
check() {
    local pattern=$1
    shift
    local status=0
    # Filenames only. A failing check must never print the matching line.
    git grep -ilE "$pattern" -- "$@" || status=$?
    if [[ $status == 0 ]]; then
        echo 'Remove committed approver resolver credentials from the files above.' >&2
        exit 1
    fi
    if [[ $status != 1 ]]; then
        exit "$status"
    fi
}

check "secret=[^[:space:]\"'&#]+" "${scope[@]}"
check "(^|[[:space:]{,])[\"']?APPROVER_RESOLVER_SECRET[\"']?[[:space:]]*:[[:space:]]*[^[:space:]#]" "${scope[@]}"
check "livestock-approver-resolver" 'helm/openg2p-livestock-registry/values.yaml'
