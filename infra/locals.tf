locals {
  suffix = "${var.project}-${var.firstName}-${var.lastName}-${var.environment}"

  service_bus_name = "sb-${local.suffix}"
  # the rest follows the same pattern
}