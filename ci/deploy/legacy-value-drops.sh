# Sourced by ci/deploy/deploy-livestock-dev.sh and ci/chart/test_resolver_secret_reuse.py.
#
# New Dev reuses saved release values, so remove the old plain env value and Secret reference from
# both workloads before upgrading. `null` removes a key from the merged values.
LEGACY_VALUE_DROPS=(
  --set registry.staffApi.envVars.APPROVER_RESOLVER_SECRET=null
  --set registry.staffApi.envVarsFrom.APPROVER_RESOLVER_SECRET=null
  --set registry.dbSeed.envVars.APPROVER_RESOLVER_SECRET=null
  --set registry.dbSeed.envVarsFrom.APPROVER_RESOLVER_SECRET=null
)
