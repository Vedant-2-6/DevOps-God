# RDS Module
variable "vpc_id" { type = string }
variable "database_subnet_ids" { type = list(string) }
variable "environment" { type = string }

resource "aws_db_subnet_group" "main" {
  name       = "godops-${var.environment}-db-subnet-group"
  subnet_ids = var.database_subnet_ids
}

resource "aws_db_instance" "postgres" {
  identifier             = "godops-${var.environment}-pg"
  allocated_storage      = 50
  max_allocated_storage  = 500
  engine                 = "postgres"
  engine_version         = "16.2"
  instance_class         = "db.r6g.xlarge"
  multi_az               = true
  db_subnet_group_name   = aws_db_subnet_group.main.name
  skip_final_snapshot    = true
  storage_encrypted      = true
  deletion_protection    = true
}

output "endpoint" { value = aws_db_instance.postgres.endpoint }
