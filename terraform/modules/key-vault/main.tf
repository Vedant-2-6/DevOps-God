resource "azurerm_key_vault" "kv" {
  name                        = replace("kv-${var.keyvault_name}-${var.env}", "_", "-")
  location                    = var.location
  resource_group_name         = var.resource_group_name
  enabled_for_disk_encryption = true
  tenant_id                   = var.tenant_id
  soft_delete_retention_days  = 7
  purge_protection_enabled    = false
  sku_name                    = var.sku_name
  enable_rbac_authorization   = true

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}

resource "azurerm_key_vault_secret" "secrets" {
  for_each     = var.secrets
  name         = each.key
  value        = each.value
  key_vault_id = azurerm_key_vault.kv.id
  depends_on   = [azurerm_key_vault.kv]
}
