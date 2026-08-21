variable "app_service_name" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "app_service_plan_sku" { type = string; default = "B1" }
variable "docker_image" { type = string }
variable "docker_image_tag" { type = string; default = "latest" }
variable "acr_login_server" { type = string }
variable "port" { type = string; default = "5000" }
variable "health_check_path" { type = string; default = "/api/health" }
variable "env" { type = string }
variable "custom_app_settings" { type = map(string); default = {} }
