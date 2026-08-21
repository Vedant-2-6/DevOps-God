variable "name" {}
variable "env" {}
variable "subnet_ids" { type = list(string) }
variable "instance_type" { default = "m6i.large" }
variable "desired_nodes" { default = 3 }
