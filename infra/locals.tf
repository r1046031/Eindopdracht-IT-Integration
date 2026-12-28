locals {
  suffix = "${var.firstName}-${var.lastName}"

  storage_account_name         = lower(replace("sa-${local.suffix}", "-", "")) # only lowercase letters and numbers allowed
  service_bus_queue_name       = "briefing-ready"
  log_analytics_workspace_name = "law-${local.suffix}"
  application_insights_name    = "ai-${local.suffix}"

  fetcher_service_plan_name = "sp-fetcher-${local.suffix}"
  sender_service_plan_name  = "sp-sender-${local.suffix}"
  fetcher_function_app_name = "func-fetcher-${local.suffix}"
  sender_function_app_name  = "func-sender-${local.suffix}"

  # Settings whose values come from the Key Vault (see secrets.tf).
  fetcher_secret_settings = [
    "WEATHERAPI_KEY",
    "SCHEDULE_ICS_URL",
    "APPLE_SCHOOL_EXTRA_CALENDAR",
    "APPLE_CALENDAR_PRIVATE"
  ]
  sender_secret_settings = [
    "GMAIL_ADDRESS",
    "GMAIL_APP_PASSWORD",
    "BRIEFING_RECIPIENTS"
  ]

  # Key Vault names can't contain underscores: WEATHERAPI_KEY is stored as WEATHERAPI-KEY.
  fetcher_secret_references = {
    for setting in local.fetcher_secret_settings :
    setting => "@Microsoft.KeyVault(VaultName=${var.keyvault_name};SecretName=${replace(setting, "_", "-")})"
  }

  sender_secret_references = {
    for setting in local.sender_secret_settings :
    setting => "@Microsoft.KeyVault(VaultName=${var.keyvault_name};SecretName=${replace(setting, "_", "-")})"
  }

  # Settings both Function Apps need.
  shared_app_settings = {
    SERVICE_BUS_QUEUE_NAME            = azurerm_servicebus_queue.service_bus_queue.name
    PAYLOAD_STORAGE_CONNECTION_STRING = azurerm_storage_account.storage_account.primary_connection_string
    PAYLOAD_CONTAINER_NAME            = azurerm_storage_container.payloads.name
  }
}
