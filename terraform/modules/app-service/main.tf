resource "azurerm_service_plan" "asp" {
  name                = "asp-${var.app_service_name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  os_type             = "Linux"
  sku_name            = var.app_service_plan_sku
}

resource "azurerm_linux_web_app" "app" {
  name                = "as-${var.app_service_name}-${var.location}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  service_plan_id     = azurerm_service_plan.asp.id

  site_config {
    always_on                               = var.app_service_plan_sku == "F1" ? false : true
    health_check_path                       = var.health_check_path
    health_check_eviction_time_in_min       = 10
    application_stack {
      docker_image_name   = "${var.docker_image}:${var.docker_image_tag}"
      docker_registry_url = "https://${var.acr_login_server}"
    }
  }

  app_settings = merge(var.custom_app_settings, {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "PORT"                                = var.port
    "NODE_ENV"                            = "production"
  })

  identity {
    type = "SystemAssigned"
  }

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
