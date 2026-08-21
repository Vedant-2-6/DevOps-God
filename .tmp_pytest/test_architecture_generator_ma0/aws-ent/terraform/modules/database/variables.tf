variable "name" {}
variable "env" {}
variable "subnet_ids" { type = list(string) }
variable "db_user" { default = "adminuser" }
variable "db_password" { default = "ChangeMe123!#$" }
