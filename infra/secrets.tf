variable "weatherapi_key" {
  type      = string
  sensitive = true
  ephemeral = true
}

variable "schedule_ics_url" {
  type      = string
  sensitive = true
  ephemeral = true
}

variable "apple_school_extra_calendar" {
  type      = string
  sensitive = true
  ephemeral = true
}

variable "apple_calendar_private" {
  type      = string
  sensitive = true
  ephemeral = true
}

resource "azurerm_key_vault_secret" "weatherapi_key" {
  name             = "WEATHERAPI-KEY"
  key_vault_id     = data.azurerm_key_vault.key_vault.id
  value_wo         = var.weatherapi_key
  value_wo_version = 1

  depends_on = [azurerm_role_assignment.deployer_key_vault]
}

resource "azurerm_key_vault_secret" "schedule_ics_url" {
  name             = "SCHEDULE-ICS-URL"
  key_vault_id     = data.azurerm_key_vault.key_vault.id
  value_wo         = var.schedule_ics_url
  value_wo_version = 1

  depends_on = [azurerm_role_assignment.deployer_key_vault]
}

resource "azurerm_key_vault_secret" "apple_school_extra_calendar" {
  name             = "APPLE-SCHOOL-EXTRA-CALENDAR"
  key_vault_id     = data.azurerm_key_vault.key_vault.id
  value_wo         = var.apple_school_extra_calendar
  value_wo_version = 1

  depends_on = [azurerm_role_assignment.deployer_key_vault]
}

resource "azurerm_key_vault_secret" "apple_calendar_private" {
  name             = "APPLE-CALENDAR-PRIVATE"
  key_vault_id     = data.azurerm_key_vault.key_vault.id
  value_wo         = var.apple_calendar_private
  value_wo_version = 1

  depends_on = [azurerm_role_assignment.deployer_key_vault]
}