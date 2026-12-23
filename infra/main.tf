# The account that runs OpenTofu.
data "azurerm_client_config" "current" {}

resource "azurerm_resource_group" "resource_group" {
  name     = local.resource_group_name
  location = var.location
}

# --- Storage ---

resource "azurerm_storage_account" "storage_account" {
  name                            = local.storage_account_name
  resource_group_name             = azurerm_resource_group.resource_group.name
  location                        = var.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "payloads" {
  name               = "payloads"
  storage_account_id = azurerm_storage_account.storage_account.id
}

# Flex Consumption keeps the deployed code of each app in a container.
resource "azurerm_storage_container" "fetcher_code" {
  name               = "fetcher-code"
  storage_account_id = azurerm_storage_account.storage_account.id
}

resource "azurerm_storage_container" "sender_code" {
  name               = "sender-code"
  storage_account_id = azurerm_storage_account.storage_account.id
}

# --- Service Bus ---

resource "azurerm_servicebus_namespace" "service_bus_namespace" {
  name                = local.service_bus_namespace_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  sku                 = "Basic"
}

resource "azurerm_servicebus_queue" "service_bus_queue" {
  name         = local.service_bus_queue_name
  namespace_id = azurerm_servicebus_namespace.service_bus_namespace.id
}

# --- Monitoring ---

resource "azurerm_log_analytics_workspace" "log_analytics_workspace" {
  name                = local.log_analytics_workspace_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  sku                 = "PerGB2018"
}

resource "azurerm_application_insights" "application_insights" {
  name                = local.application_insights_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  workspace_id        = azurerm_log_analytics_workspace.log_analytics_workspace.id
  application_type    = "web"
}

# --- Key Vault ---

resource "azurerm_key_vault" "key_vault" {
  name                       = local.key_vault_name
  resource_group_name        = azurerm_resource_group.resource_group.name
  location                   = var.location
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  soft_delete_retention_days = 7
}

# --- Function Apps (Flex Consumption allows one app per plan) ---

resource "azurerm_service_plan" "fetcher" {
  name                = local.fetcher_service_plan_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_service_plan" "sender" {
  name                = local.sender_service_plan_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_function_app_flex_consumption" "fetcher" {
  name                = local.fetcher_function_app_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  service_plan_id     = azurerm_service_plan.fetcher.id
  https_only          = true

  runtime_name    = "python"
  runtime_version = "3.11"

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.storage_account.primary_blob_endpoint}${azurerm_storage_container.fetcher_code.name}"
  storage_authentication_type = "SystemAssignedIdentity"

  app_settings = merge(local.shared_app_settings, local.fetcher_secret_references)

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_insights_connection_string = azurerm_application_insights.application_insights.connection_string
  }
}

resource "azurerm_function_app_flex_consumption" "sender" {
  name                = local.sender_function_app_name
  resource_group_name = azurerm_resource_group.resource_group.name
  location            = var.location
  service_plan_id     = azurerm_service_plan.sender.id
  https_only          = true

  runtime_name    = "python"
  runtime_version = "3.11"

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.storage_account.primary_blob_endpoint}${azurerm_storage_container.sender_code.name}"
  storage_authentication_type = "SystemAssignedIdentity"

  app_settings = local.shared_app_settings

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_insights_connection_string = azurerm_application_insights.application_insights.connection_string
  }
}

# --- Role assignments: who (principal_id) may do what (role) and where (scope) ---

# The Functions runtime needs Blob Data Owner on its storage account. This also covers the payloads.
resource "azurerm_role_assignment" "fetcher_storage" {
  scope                = azurerm_storage_account.storage_account.id
  role_definition_name = "Storage Blob Data Owner"
  principal_id         = azurerm_function_app_flex_consumption.fetcher.identity[0].principal_id
}

resource "azurerm_role_assignment" "sender_storage" {
  scope                = azurerm_storage_account.storage_account.id
  role_definition_name = "Storage Blob Data Owner"
  principal_id         = azurerm_function_app_flex_consumption.sender.identity[0].principal_id
}

resource "azurerm_role_assignment" "fetcher_queue" {
  scope                = azurerm_servicebus_queue.service_bus_queue.id
  role_definition_name = "Azure Service Bus Data Sender"
  principal_id         = azurerm_function_app_flex_consumption.fetcher.identity[0].principal_id
}

resource "azurerm_role_assignment" "sender_queue" {
  scope                = azurerm_servicebus_queue.service_bus_queue.id
  role_definition_name = "Azure Service Bus Data Receiver"
  principal_id         = azurerm_function_app_flex_consumption.sender.identity[0].principal_id
}

resource "azurerm_role_assignment" "fetcher_key_vault" {
  scope                = azurerm_key_vault.key_vault.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_function_app_flex_consumption.fetcher.identity[0].principal_id
}

# For the mail password, which is added in the mail issue.
resource "azurerm_role_assignment" "sender_key_vault" {
  scope                = azurerm_key_vault.key_vault.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_function_app_flex_consumption.sender.identity[0].principal_id
}

# Lets the person who deploys add the secret values by hand.
resource "azurerm_role_assignment" "deployer_key_vault" {
  scope                = azurerm_key_vault.key_vault.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}
