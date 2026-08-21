variable "name" {}
variable "location" {}
variable "resource_group_name" {}
variable "env" {}
variable "subnet_id" {}
variable "node_count" { default = 3 }
variable "vm_size" { default = "Standard_D4s_v5" }
