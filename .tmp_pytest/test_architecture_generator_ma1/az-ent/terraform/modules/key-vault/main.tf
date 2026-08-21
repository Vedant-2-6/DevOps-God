resource "azurerm_key_vault" "kv" {
  name                      = replace("kv-${var.name}-${var.env}", "_", "-")
  location                  = var.location
  resource_group_name       = var.resource_group_name
  tenant_id                 = var.tenant_id
  sku_name                  = "premium"
  enable_rbac_authorization = true
  purge_protection_enabled  = true
}
