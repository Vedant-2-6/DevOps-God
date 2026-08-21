resource "azurerm_log_analytics_workspace" "logs" {
  name                = "log-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
}

resource "azurerm_container_app_environment" "env" {
  name                       = "cae-${var.name}-${var.env}"
  location                   = var.location
  resource_group_name        = var.resource_group_name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.logs.id
}

resource "azurerm_container_app" "app" {
  name                         = "ca-${var.name}-${var.env}"
  container_app_environment_id = azurerm_container_app_environment.env.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"

  template {
    min_replicas = 0
    max_replicas = 3
    container {
      name   = "backend"
      image  = "${var.acr_server}/backend:latest"
      cpu    = 0.25
      memory = "0.5Gi"
    }
  }
}
