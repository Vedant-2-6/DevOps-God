resource "azurerm_static_web_app" "swa" { name = "swa-${var.name}-${var.env}"; resource_group_name = var.resource_group_name; location = "eastasia"; sku_tier = "Free"; sku_size = "Free" }
