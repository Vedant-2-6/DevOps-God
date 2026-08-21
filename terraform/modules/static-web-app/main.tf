resource "azurerm_static_web_app" "swa" {
  name                = "swa-${var.name}-${var.location}-${var.env}"
  resource_group_name = var.resource_group_name
  location            = var.location
  sku_tier            = var.sku_tier
  sku_size            = var.sku_size

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
