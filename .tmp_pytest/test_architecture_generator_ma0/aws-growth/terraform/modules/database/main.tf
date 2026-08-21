resource "aws_docdb_cluster" "docdb" {
  cluster_identifier  = "${var.name}-docdb-${var.env}"
  engine              = "docdb"
  master_username     = "adminuser"
  master_password     = "ChangeMe123!#$"
  skip_final_snapshot = true
}
resource "aws_docdb_cluster_instance" "ins" {
  identifier         = "${var.name}-docdb-0-${var.env}"
  cluster_identifier = aws_docdb_cluster.docdb.id
  instance_class     = "db.t4g.medium"
}
