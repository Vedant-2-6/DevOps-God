variable "keyvault_name" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "sku_name" { type = string; default = "standard" }
variable "tenant_id" { type = string }
variable "env" { type = string }
variable "secrets" { type = map(string); default = {} }
