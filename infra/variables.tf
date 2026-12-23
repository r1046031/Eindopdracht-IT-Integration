variable "project" {
  type        = string
  description = "Short project name; keep it short, Key Vault names allow 24 characters in total"
  default     = "brief"
}

variable "owner" {
  type        = string
  description = "Student number, makes the names globally unique"
  default     = "r1046031"
}

variable "environment" {
  type        = string
  description = "Environment name, at most 6 characters with the default project and owner"
  default     = "dev"
}

variable "location" {
  type        = string
  description = "Azure region for all resources"
  default     = "westeurope"
}
