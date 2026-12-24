# The account that runs OpenTofu.
data "azurerm_client_config" "current" {}

# Storage

data "azurerm_resource_group" "resource_group" {
  name = var.resource_group_name
}

resource "azurerm_storage_account" "storage_account" {
  name                            = local.storage_account_name
  resource_group_name             = data.azurerm_resource_group.resource_group.name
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

# Service Bus

data "azurerm_servicebus_namespace" "service_bus_namespace" {
  name                = var.service_bus_namespace_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
}

resource "azurerm_servicebus_queue" "service_bus_queue" {
  name         = local.service_bus_queue_name
  namespace_id = data.azurerm_servicebus_namespace.service_bus_namespace.id
}

# The fetcher may only send to the queue, the sender may only receive from it.
resource "azurerm_servicebus_queue_authorization_rule" "fetcher" {
  name     = "fetcher-send"
  queue_id = azurerm_servicebus_queue.service_bus_queue.id
  send     = true
}

resource "azurerm_servicebus_queue_authorization_rule" "sender" {
  name     = "sender-listen"
  queue_id = azurerm_servicebus_queue.service_bus_queue.id
  listen   = true
}

# Monitoring

resource "azurerm_log_analytics_workspace" "log_analytics_workspace" {
  name                = local.log_analytics_workspace_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  sku                 = "PerGB2018"
  daily_quota_gb      = 0.5
}

resource "azurerm_application_insights" "application_insights" {
  name                = local.application_insights_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  workspace_id        = azurerm_log_analytics_workspace.log_analytics_workspace.id
  application_type    = "web"
}

# Key Vault

# Uses access policies, because creating role assignments needs more rights than Contributor.
resource "azurerm_key_vault" "key_vault" {
  name                       = var.keyvault_name
  resource_group_name        = data.azurerm_resource_group.resource_group.name
  location                   = var.location
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = false
  soft_delete_retention_days = 7
}

# Lets the person who deploys add the secret values, which secrets.tf does.
resource "azurerm_key_vault_access_policy" "deployer" {
  key_vault_id       = azurerm_key_vault.key_vault.id
  tenant_id          = data.azurerm_client_config.current.tenant_id
  object_id          = data.azurerm_client_config.current.object_id
  secret_permissions = ["Get", "List", "Set", "Delete", "Recover", "Purge"]
}

resource "azurerm_key_vault_access_policy" "fetcher" {
  key_vault_id       = azurerm_key_vault.key_vault.id
  tenant_id          = data.azurerm_client_config.current.tenant_id
  object_id          = azurerm_function_app_flex_consumption.fetcher.identity[0].principal_id
  secret_permissions = ["Get"]
}

# For the Gmail address and app password.
resource "azurerm_key_vault_access_policy" "sender" {
  key_vault_id       = azurerm_key_vault.key_vault.id
  tenant_id          = data.azurerm_client_config.current.tenant_id
  object_id          = azurerm_function_app_flex_consumption.sender.identity[0].principal_id
  secret_permissions = ["Get"]
}

# Function Apps (Flex Consumption allows one app per plan)

resource "azurerm_service_plan" "fetcher" {
  name                = local.fetcher_service_plan_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_service_plan" "sender" {
  name                = local.sender_service_plan_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_function_app_flex_consumption" "fetcher" {
  name                = local.fetcher_function_app_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  service_plan_id     = azurerm_service_plan.fetcher.id
  https_only          = true

  runtime_name    = "python"
  runtime_version = "3.11"

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.storage_account.primary_blob_endpoint}${azurerm_storage_container.fetcher_code.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.storage_account.primary_access_key

  app_settings = merge(local.shared_app_settings, local.fetcher_secret_references, {
    FUNCTION_APP_ROLE             = "fetcher"
    SERVICE_BUS_CONNECTION_STRING = azurerm_servicebus_queue_authorization_rule.fetcher.primary_connection_string
  })

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_insights_connection_string = azurerm_application_insights.application_insights.connection_string
  }
}

resource "azurerm_function_app_flex_consumption" "sender" {
  name                = local.sender_function_app_name
  resource_group_name = data.azurerm_resource_group.resource_group.name
  location            = var.location
  service_plan_id     = azurerm_service_plan.sender.id
  https_only          = true

  runtime_name    = "python"
  runtime_version = "3.11"

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.storage_account.primary_blob_endpoint}${azurerm_storage_container.sender_code.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.storage_account.primary_access_key

  app_settings = merge(local.shared_app_settings, local.sender_secret_references, {
    FUNCTION_APP_ROLE             = "sender"
    SERVICE_BUS_CONNECTION_STRING = azurerm_servicebus_queue_authorization_rule.sender.primary_connection_string
  })

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_insights_connection_string = azurerm_application_insights.application_insights.connection_string
  }
}
