resource "azurerm_resource_group" "rg" {
  name     = "rg-${var.resource_group_name}-${var.location}-${var.env}"
  location = var.location
  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
    Project     = var.resource_group_name
  }
}
