locals {
  suffix = "${var.project}-${var.owner}-${var.environment}"

  resource_group_name          = "rg-${local.suffix}"
  storage_account_name         = lower(replace("sa-${local.suffix}", "-", "")) # only lowercase letters and numbers allowed
  service_bus_namespace_name   = "sb-${local.suffix}"
  service_bus_queue_name       = "briefing-ready"
  log_analytics_workspace_name = "law-${local.suffix}"
  application_insights_name    = "ai-${local.suffix}"
  key_vault_name               = "kv-${local.suffix}"

  fetcher_service_plan_name = "sp-fetcher-${local.suffix}"
  sender_service_plan_name  = "sp-sender-${local.suffix}"
  fetcher_function_app_name = "func-fetcher-${local.suffix}"
  sender_function_app_name  = "func-sender-${local.suffix}"

  # Settings whose values are added to the Key Vault by hand.
  fetcher_secret_settings = [
    "WEATHERAPI_KEY",
    "SCHEDULE_ICS_URL",
    "APPLE_SCHOOL_EXTRA_CALENDAR",
    "APPLE_CALENDAR_PRIVATE",
  ]

  # Key Vault names can't contain underscores: WEATHERAPI_KEY is stored as WEATHERAPI-KEY.
  fetcher_secret_references = {
    for setting in local.fetcher_secret_settings :
    setting => "@Microsoft.KeyVault(VaultName=${local.key_vault_name};SecretName=${replace(setting, "_", "-")})"
  }

  # Settings both Function Apps need. They hold names and addresses only, no secrets.
  shared_app_settings = {
    AzureWebJobsStorage__accountName     = azurerm_storage_account.storage_account.name
    SERVICE_BUS__fullyQualifiedNamespace = "${azurerm_servicebus_namespace.service_bus_namespace.name}.servicebus.windows.net"
    SERVICE_BUS_QUEUE_NAME               = azurerm_servicebus_queue.service_bus_queue.name
    PAYLOAD_STORAGE_URL                  = azurerm_storage_account.storage_account.primary_blob_endpoint
    PAYLOAD_CONTAINER_NAME               = azurerm_storage_container.payloads.name
  }
}
