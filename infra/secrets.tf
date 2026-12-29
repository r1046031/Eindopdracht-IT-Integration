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

variable "gmail_address" {
  type      = string
  sensitive = true
  ephemeral = true
}

variable "gmail_app_password" {
  type      = string
  sensitive = true
  ephemeral = true
}

# One or more e-mail addresses, separated by commas.
variable "briefing_recipients" {
  type      = string
  sensitive = true
  ephemeral = true
}

resource "azurerm_key_vault_secret" "weatherapi_key" {
  name             = "WEATHERAPI-KEY"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.weatherapi_key
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "schedule_ics_url" {
  name             = "SCHEDULE-ICS-URL"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.schedule_ics_url
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "apple_school_extra_calendar" {
  name             = "APPLE-SCHOOL-EXTRA-CALENDAR"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.apple_school_extra_calendar
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "apple_calendar_private" {
  name             = "APPLE-CALENDAR-PRIVATE"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.apple_calendar_private
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "gmail_address" {
  name             = "GMAIL-ADDRESS"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.gmail_address
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "gmail_app_password" {
  name             = "GMAIL-APP-PASSWORD"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.gmail_app_password
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}

resource "azurerm_key_vault_secret" "briefing_recipients" {
  name             = "BRIEFING-RECIPIENTS"
  key_vault_id     = azurerm_key_vault.key_vault.id
  value_wo         = var.briefing_recipients
  value_wo_version = 1

  depends_on = [azurerm_key_vault_access_policy.deployer]
}
