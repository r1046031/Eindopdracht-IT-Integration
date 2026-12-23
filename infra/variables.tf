variable "firstName" {
  type        = string
  description = "First name, used in the resource names"
  default     = "Ilona"
}

variable "lastName" {
  type        = string
  description = "Last name, used in the resource names"
  default     = "Defevere"
}

variable "resource_group_name" {
  type        = string
  description = "Name of the resource group where all resources are located"
  default     = "rg-ilona-defevere"
}

variable "service_bus_namespace_name" {
  type        = string
  description = "Name of the Service Bus namespace"
  default     = "sb-ilona-defevere"
}

variable "keyvault_name" {
  type        = string
  description = "Name of the new Key Vault, at most 24 characters"
  default     = "kv-brief-ilona-defevere"
}

variable "location" {
  type        = string
  description = "Azure region for all resources"
  default     = "northeurope"
}
