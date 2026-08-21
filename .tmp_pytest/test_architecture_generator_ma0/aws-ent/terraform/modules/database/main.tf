resource "aws_docdb_subnet_group" "docdb" {
  name       = "${var.name}-docdb-subnet-${var.env}"
  subnet_ids = var.subnet_ids
}

resource "aws_docdb_cluster" "docdb" {
  cluster_identifier      = "${var.name}-docdb-${var.env}"
  engine                  = "docdb"
  master_username         = var.db_user
  master_password         = var.db_password
  backup_retention_period = 7
  preferred_backup_window = "07:00-09:00"
  skip_final_snapshot     = true
  db_subnet_group_name    = aws_docdb_subnet_group.docdb.name
  storage_encrypted       = true
}

resource "aws_docdb_cluster_instance" "instances" {
  count              = 2
  identifier         = "${var.name}-docdb-${count.index}-${var.env}"
  cluster_identifier = aws_docdb_cluster.docdb.id
  instance_class     = "db.r6g.large"
}
