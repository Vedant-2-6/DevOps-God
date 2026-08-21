output "id" { value = azurerm_static_web_app.swa.id }
output "default_host_name" { value = azurerm_static_web_app.swa.default_host_name }
output "api_key" { value = azurerm_static_web_app.swa.api_key; sensitive = true }
