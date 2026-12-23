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

variable "location" {
  type        = string
  description = "Azure region for all resources"
  default     = "westeurope"
}
