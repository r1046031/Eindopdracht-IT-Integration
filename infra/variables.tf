variable "project" {
  type    = string
  default = "briefing"
}

variable "firstName" {
  type        = string
  default = "Ilona"
}

variable "lastName" {
  type        = string
  default = "Defevere"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "location" {
  type        = string
  description = "Azure region for all resources"
  default     = "westeurope"
}