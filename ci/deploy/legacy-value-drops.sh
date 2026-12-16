# Sourced by ci/deploy/deploy-livestock-dev.sh and ci/chart/check-resolver-secret-reuse.sh.
#
# The New Dev deploy feeds the live release's saved values (`helm get values --all`) back in, and
# those still hold the chart defaults of the release that was deployed before. A key the chart no
# longer sets therefore survives the upgrade. The approver resolver credential used to be a literal
# chart value; it now comes from a Secret (registry.staffApi.envVarsFrom), so the saved literal has to be
# dropped or it keeps rendering as a plain env value. `null` removes a key from the merged values.
LEGACY_VALUE_DROPS=(
  --set registry.staffApi.envVars.APPROVER_RESOLVER_SECRET=null
  --set registry.dbSeed.envVars.APPROVER_RESOLVER_SECRET=null
)
