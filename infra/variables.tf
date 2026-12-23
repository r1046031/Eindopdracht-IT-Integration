variable "firstName" {
  type        = string
  description = "Student number, makes the names globally unique"
  default     = "Ilona"
}

variable "lastName" {
  type        = string
  description = "Student number, makes the names globally unique"
  default     = "Defevere"
}

variable "resource_group_name" {
  type        = string
  description = "Name of the resource group where all resources are located"
  default     = "rg-Ilona-Defevere"
}

variable "service_bus_namespace_name" {
  type        = string
  description = "Name of the Service Bus namespace"
  default     = "sb-Ilona-Defevere"
}

variable "keyvault_name" {
  type        = string
  description = "Name of the Key Vault"
  default     = "kv-Ilona-Defevere"
}

variable "location" {
  type        = string
  description = "Azure region for all resources"
  default     = "westeurope"
}
