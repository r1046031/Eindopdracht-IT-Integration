resource "azurerm_resource_group" "resource_group" {
  name     = local.resource_group_name
  location = var.location
  sku      = "Basic"
}

resource "azurerm_storage_account" "storage_account" {
  name                = local.storage_account_name
  resource_group_name = local.resource_group_name
  location            = var.location
  sku                 = "Basic"
}

resource "azurerm_servicebus_namespace" "service_bus_namespace" {
  name                = local.service_bus_namespace_name
  resource_group_name = local.resource_group_name
  location            = var.location
  sku                 = "Basic"
}

resource "azurerm_servicebus_queue" "service_bus_queue" {
  name                = local.service_bus_queue_name
  resource_group_name = local.resource_group_name
  namespace_name      = local.service_bus_namespace_name
  location            = var.location
  sku                 = "Basic"
}

resource "azurerm_log_analytics_workspace" "log_analytics_workspace" {
  name                = local.log_analytics_workspace_name
  resource_group_name = local.resource_group_name
  location            = var.location
  sku                 = "Basic"
}

resource "azurerm_application_insights" "application_insights" {
  name                = local.application_insights_name
  resource_group_name = local.resource_group_name
  location            = var.location
  application_type    = "web" # not sure here
}

resource "azurerm_key_vault" "key_vault" {
  name                = local.key_vault_name
  resource_group_name = local.resource_group_name
  location            = var.location
  sku_name            = "standard"
}

resource "azurerm_service_plan" "service_plan" {
  name                = local.service_plan_name
  resource_group_name = local.resource_group_name
  location            = var.location
  sku { # size?
    tier = "Basic"
    size = "B1"
  }
}

resource "azurerm_function_app" "function_app" {
  name                       = local.function_app_name
  resource_group_name        = local.resource_group_name
  location                   = var.location
  # dont know what these are (except os type and stuff)
  app_service_plan_id        = azurerm_service_plan.service_plan.id
  storage_account_name       = local.storage_account_name
  storage_account_access_key = azurerm_storage_account.storage_account.primary_access_key
  os_type                    = "linux"
  version                    = "~4"
}

resource "azurerm_managed_identity" "managed_identity" {
  name                = local.managed_identity_name
  resource_group_name = local.resource_group_name
  location            = var.location
}

resource "azurerm_role_assignment" "role_assignments" {
  name               = local.role_assignments_name
  # not sure what these below are as well
  scope              = azurerm_resource_group.resource_group.id
  role_definition_id = data.azurerm_role_definition.contributor.id
  principal_id       = managed_identity.managed_identity.principal_id
}