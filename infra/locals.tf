locals {
  suffix = "${var.project}-${var.firstName}-${var.lastName}-${var.environment}"

  resource_group_name = "rg-${local.suffix}"
  storage_account_name = "sa-${local.suffix}"
  service_bus_namespace_name = "sb-${local.suffix}"
  service_bus_queue_name = "queue-${local.suffix}"
  log_analytics_workspace_name = "law-${local.suffix}"
  application_insights_name = "ai-${local.suffix}"
  key_vault_name = "kv-${local.suffix}"
  service_plan_name = "sp-${local.suffix}"
  function_app_name = "func-${local.suffix}"
  managed_identity_name = "mi-${local.suffix}"
  role_assignments_name = "ra-${local.suffix}"
}