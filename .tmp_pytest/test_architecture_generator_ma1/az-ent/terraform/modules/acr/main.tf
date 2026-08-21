resource "azurerm_container_registry" "acr" {
  name                = replace("acr${var.name}${var.env}", "-", "")
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = "Premium"
  admin_enabled       = true
}
