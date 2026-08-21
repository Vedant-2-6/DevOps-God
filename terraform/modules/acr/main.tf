resource "azurerm_container_registry" "acr" {
  name                = replace("acr${var.acr_name}${var.env}", "-", "")
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = var.sku
  admin_enabled       = true
  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
