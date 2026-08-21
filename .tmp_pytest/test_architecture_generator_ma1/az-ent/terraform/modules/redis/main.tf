resource "azurerm_redis_cache" "redis" {
  name                = "redis-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  capacity            = 2
  family              = "C"
  sku_name            = "Standard"
  enable_non_ssl_port = false
  minimum_tls_version = "1.2"
}
