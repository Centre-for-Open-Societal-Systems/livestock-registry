#!/usr/bin/env bash
set -euo pipefail

chart=helm/openg2p-livestock-registry
staff_template="charts/registry/templates/staff-api/deployment.yaml"

check_reference() {
    local name=$1 key=$2
    shift 2
    helm template oan-check "$chart" --namespace oan-check \
        --set-string global.keycloakBaseUrl=https://keycloak.example.invalid \
        --show-only "$staff_template" "$@" |
        awk -v name="$name" -v key="$key" '
            /^[[:space:]]*- name: APPROVER_RESOLVER_SECRET$/ {
                count++
                getline
                if ($1 != "valueFrom:") invalid = 1
                getline
                if ($1 != "secretKeyRef:") invalid = 1
                getline
                if ($1 != "key:" || $2 != key) invalid = 1
                getline
                if ($1 != "name:" || $2 != name) invalid = 1
            }
            END {
                if (count != 2 || invalid) {
                    print "Expected the approver resolver Secret reference in both staff-api containers" > "/dev/stderr"
                    exit 1
                }
            }'
}

check_reference livestock-approver-resolver secret
reference=registry.staffApi.envVarsFrom.APPROVER_RESOLVER_SECRET.secretKeyRef
check_reference fixture-secret fixture-key \
    --set-string "$reference.name=fixture-secret" \
    --set-string "$reference.key=fixture-key"
