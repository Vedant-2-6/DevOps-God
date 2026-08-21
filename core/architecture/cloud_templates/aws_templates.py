"""
AWS Real-World Terraform Infrastructure Templates:
Supports Enterprise (EKS HA + Aurora/DocumentDB + ElastiCache + WAF),
Growth (ECS Fargate + ALB + RDS/DocumentDB + S3), and
Budget (App Runner + Micro DB + S3).
"""
from typing import Dict, Any, Optional
from core.architecture.tuning_state import TuningState


def get_aws_templates(app_name: str, tier: str, db_type: str = "mongodb", tuning_state: Optional[TuningState] = None) -> Dict[str, Any]:
    if tuning_state:
        return _build_aws_tuned(app_name, tuning_state)
        
    tier = tier.lower()
    if tier == "enterprise":
        return _build_aws_enterprise(app_name, db_type)
    elif tier == "budget":
        return _build_aws_budget(app_name, db_type)
    else:
        return _build_aws_growth(app_name, db_type)


def _build_aws_enterprise(app_name: str, db_type: str) -> Dict[str, Any]:
    is_mongo = "mongo" in db_type.lower()

    modules = {
        "vpc": {
            "main.tf": """resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = "${var.name}-vpc-${var.env}", Environment = var.env }
}

resource "aws_subnet" "public_1" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${var.region}a"
  map_public_ip_on_launch = true
  tags                    = { Name = "public-1", "kubernetes.io/role/elb" = "1" }
}

resource "aws_subnet" "public_2" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = "${var.region}b"
  map_public_ip_on_launch = true
  tags                    = { Name = "public-2", "kubernetes.io/role/elb" = "1" }
}

resource "aws_subnet" "private_1" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.10.0/24"
  availability_zone = "${var.region}a"
  tags              = { Name = "private-1", "kubernetes.io/role/internal-elb" = "1" }
}

resource "aws_subnet" "private_2" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.11.0/24"
  availability_zone = "${var.region}b"
  tags              = { Name = "private-2", "kubernetes.io/role/internal-elb" = "1" }
}

resource "aws_internet_gateway" "igw" {
  vpc_id = aws_vpc.main.id
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"region\" { default = \"us-east-1\" }\nvariable \"env\" {}\n",
            "outputs.tf": "output \"vpc_id\" { value = aws_vpc.main.id }\noutput \"public_subnets\" { value = [aws_subnet.public_1.id, aws_subnet.public_2.id] }\noutput \"private_subnets\" { value = [aws_subnet.private_1.id, aws_subnet.private_2.id] }\n"
        },
        "eks": {
            "main.tf": """resource "aws_iam_role" "eks_cluster" {
  name = "${var.name}-eks-cluster-role-${var.env}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "eks.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_cluster_policy" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy"
  role       = aws_iam_role.eks_cluster.name
}

resource "aws_eks_cluster" "eks" {
  name     = "${var.name}-eks-${var.env}"
  role_arn = aws_iam_role.eks_cluster.arn
  version  = "1.30"

  vpc_config {
    subnet_ids = var.subnet_ids
  }
  depends_on = [aws_iam_role_policy_attachment.eks_cluster_policy]
}

resource "aws_iam_role" "eks_nodes" {
  name = "${var.name}-eks-node-role-${var.env}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "node_worker" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy"
  role       = aws_iam_role.eks_nodes.name
}

resource "aws_iam_role_policy_attachment" "node_cni" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy"
  role       = aws_iam_role.eks_nodes.name
}

resource "aws_eks_node_group" "main" {
  cluster_name    = aws_eks_cluster.eks.name
  node_group_name = "main-nodes"
  node_role_arn   = aws_iam_role.eks_nodes.arn
  subnet_ids      = var.subnet_ids
  instance_types  = [var.instance_type]

  scaling_config {
    desired_size = var.desired_nodes
    max_size     = 10
    min_size     = 2
  }
  depends_on = [aws_iam_role_policy_attachment.node_worker, aws_iam_role_policy_attachment.node_cni]
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"subnet_ids\" { type = list(string) }\nvariable \"instance_type\" { default = \"m6i.large\" }\nvariable \"desired_nodes\" { default = 3 }\n",
            "outputs.tf": "output \"cluster_name\" { value = aws_eks_cluster.eks.name }\noutput \"cluster_endpoint\" { value = aws_eks_cluster.eks.endpoint }\noutput \"cluster_arn\" { value = aws_eks_cluster.eks.arn }\n"
        },
        "database": {
            "main.tf": """resource "aws_docdb_subnet_group" "docdb" {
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
""" if is_mongo else """resource "aws_db_subnet_group" "db" {
  name       = "${var.name}-db-subnet-${var.env}"
  subnet_ids = var.subnet_ids
}

resource "aws_rds_cluster" "aurora" {
  cluster_identifier      = "${var.name}-aurora-${var.env}"
  engine                  = "aurora-postgresql"
  engine_mode             = "provisioned"
  engine_version          = "16.1"
  database_name           = replace(var.name, "-", "_")
  master_username         = var.db_user
  master_password         = var.db_password
  db_subnet_group_name    = aws_db_subnet_group.db.name
  storage_encrypted       = true
  skip_final_snapshot     = true

  serverlessv2_scaling_configuration {
    max_capacity = 16.0
    min_capacity = 0.5
  }
}

resource "aws_rds_cluster_instance" "instances" {
  count              = 2
  identifier         = "${var.name}-aurora-${count.index}-${var.env}"
  cluster_identifier = aws_rds_cluster.aurora.id
  instance_class     = "db.serverless"
  engine             = aws_rds_cluster.aurora.engine
  engine_version     = aws_rds_cluster.aurora.engine_version
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"subnet_ids\" { type = list(string) }\nvariable \"db_user\" { default = \"adminuser\" }\nvariable \"db_password\" { default = \"ChangeMe123!#$\" }\n",
            "outputs.tf": "output \"endpoint\" { value = " + ("aws_docdb_cluster.docdb.endpoint" if is_mongo else "aws_rds_cluster.aurora.endpoint") + " }\n"
        },
        "elasticache": {
            "main.tf": """resource "aws_elasticache_subnet_group" "redis" {
  name       = "${var.name}-redis-subnets-${var.env}"
  subnet_ids = var.subnet_ids
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "${var.name}-redis-${var.env}"
  description                = "Redis cluster for ${var.name}"
  node_type                  = "cache.t4g.medium"
  num_cache_clusters         = 2
  port                       = 6379
  parameter_group_name       = "default.redis7"
  subnet_group_name          = aws_elasticache_subnet_group.redis.name
  automatic_failover_enabled = true
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"subnet_ids\" { type = list(string) }\n",
            "outputs.tf": "output \"primary_endpoint\" { value = aws_elasticache_replication_group.redis.primary_endpoint_address }\n"
        },
        "s3": {
            "main.tf": """resource "aws_s3_bucket" "uploads" {
  bucket_prefix = "${var.name}-uploads-"
  force_destroy = false
}

resource "aws_s3_bucket_server_side_encryption_configuration" "s3_crypto" {
  bucket = aws_s3_bucket.uploads.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "block_public" {
  bucket                  = aws_s3_bucket.uploads.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"bucket_name\" { value = aws_s3_bucket.uploads.id }\noutput \"bucket_arn\" { value = aws_s3_bucket.uploads.arn }\n"
        },
        "ecr": {
            "main.tf": """resource "aws_ecr_repository" "repo" {
  name                 = var.name
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
}
""",
            "variables.tf": "variable \"name\" {}\n",
            "outputs.tf": "output \"repository_url\" { value = aws_ecr_repository.repo.repository_url }\n"
        }
    }

    env_dev = {
        "main.tf": f"""module "vpc" {{
  source = "../../modules/vpc"
  name   = "{app_name}"
  region = var.aws_region
  env    = "dev"
}}

module "eks" {{
  source        = "../../modules/eks"
  name          = "{app_name}"
  subnet_ids    = module.vpc.private_subnets
  instance_type = "m6i.large"
  desired_nodes = 2
  env           = "dev"
}}

module "database" {{
  source     = "../../modules/database"
  name       = "{app_name}"
  subnet_ids = module.vpc.private_subnets
  env        = "dev"
}}

module "redis" {{
  source     = "../../modules/elasticache"
  name       = "{app_name}"
  subnet_ids = module.vpc.private_subnets
  env        = "dev"
}}

module "s3" {{
  source = "../../modules/s3"
  name   = "{app_name}"
  env    = "dev"
}}

module "ecr" {{
  source = "../../modules/ecr"
  name   = "{app_name}"
}}
""",
        "variables.tf": "variable \"aws_region\" { default = \"us-east-1\" }\n",
        "providers.tf": """terraform {
  required_version = ">= 1.5.0"
  required_providers { aws = { source = "hashicorp/aws", version = "~> 5.0" } }
}
provider "aws" { region = var.aws_region }
""",
        "outputs.tf": """output "eks_cluster_name" { value = module.eks.cluster_name }
output "database_endpoint" { value = module.database.endpoint }
output "ecr_repository_url" { value = module.ecr.repository_url }
output "s3_bucket" { value = module.s3.bucket_name }
"""
    }

    env_prod = {
        "main.tf": env_dev["main.tf"].replace('"dev"', '"prod"').replace('desired_nodes = 2', 'desired_nodes = 4'),
        "variables.tf": env_dev["variables.tf"],
        "providers.tf": env_dev["providers.tf"],
        "outputs.tf": env_dev["outputs.tf"]
    }

    return {"modules": modules, "envs": {"dev": env_dev, "prod": env_prod}}


def _build_aws_growth(app_name: str, db_type: str) -> Dict[str, Any]:
    is_mongo = "mongo" in db_type.lower()

    modules = {
        "vpc": {
            "main.tf": """resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = "${var.name}-vpc-${var.env}" }
}
resource "aws_subnet" "public_1" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = "${var.region}a"
}
resource "aws_subnet" "public_2" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.2.0/24"
  availability_zone = "${var.region}b"
}
resource "aws_internet_gateway" "igw" { vpc_id = aws_vpc.main.id }
""",
            "variables.tf": "variable \"name\" {}\nvariable \"region\" { default = \"us-east-1\" }\nvariable \"env\" {}\n",
            "outputs.tf": "output \"vpc_id\" { value = aws_vpc.main.id }\noutput \"subnets\" { value = [aws_subnet.public_1.id, aws_subnet.public_2.id] }\n"
        },
        "alb": {
            "main.tf": """resource "aws_lb" "alb" {
  name               = "${var.name}-alb-${var.env}"
  internal           = false
  load_balancer_type = "application"
  subnets            = var.subnet_ids
}

resource "aws_lb_target_group" "tg" {
  name        = "${var.name}-tg-${var.env}"
  port        = 5000
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  target_type = "ip"
  health_check { path = "/api/health"; interval = 30 }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.alb.arn
  port              = 80
  protocol          = "HTTP"
  default_action { type = "forward"; target_group_arn = aws_lb_target_group.tg.arn }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"vpc_id\" {}\nvariable \"subnet_ids\" { type = list(string) }\nvariable \"env\" {}\n",
            "outputs.tf": "output \"dns_name\" { value = aws_lb.alb.dns_name }\noutput \"target_group_arn\" { value = aws_lb_target_group.tg.arn }\n"
        },
        "ecs-fargate": {
            "main.tf": """resource "aws_ecs_cluster" "cluster" {
  name = "${var.name}-ecs-${var.env}"
}

resource "aws_iam_role" "ecs_execution" {
  name = "${var.name}-ecs-exec-${var.env}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "ecs-tasks.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "ecs_exec_policy" {
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
  role       = aws_iam_role.ecs_execution.name
}

resource "aws_ecs_task_definition" "task" {
  family                   = "${var.name}-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.ecs_execution.arn

  container_definitions = jsonencode([{
    name      = "backend"
    image     = "${var.ecr_url}:latest"
    essential = true
    portMappings = [{ containerPort = 5000, hostPort = 5000 }]
  }])
}

resource "aws_ecs_service" "service" {
  name            = "${var.name}-service-${var.env}"
  cluster         = aws_ecs_cluster.cluster.id
  task_definition = aws_ecs_task_definition.task.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.subnet_ids
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = var.target_group_arn
    container_name   = "backend"
    container_port   = 5000
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"subnet_ids\" { type = list(string) }\nvariable \"target_group_arn\" {}\nvariable \"ecr_url\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"service_name\" { value = aws_ecs_service.service.name }\noutput \"cluster_name\" { value = aws_ecs_cluster.cluster.name }\n"
        },
        "database": {
            "main.tf": """resource "aws_db_instance" "rds" {
  identifier          = "${var.name}-rds-${var.env}"
  allocated_storage   = 20
  engine              = "postgres"
  engine_version      = "16.1"
  instance_class      = "db.t4g.medium"
  username            = "adminuser"
  password            = "ChangeMe123!#$"
  skip_final_snapshot = true
}
""" if not is_mongo else """resource "aws_docdb_cluster" "docdb" {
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
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"endpoint\" { value = " + ("aws_docdb_cluster.docdb.endpoint" if is_mongo else "aws_db_instance.rds.endpoint") + " }\n"
        }
    }

    env_dev = {
        "main.tf": f"""module "vpc" {{
  source = "../../modules/vpc"
  name   = "{app_name}"
  region = var.aws_region
  env    = "dev"
}}

module "alb" {{
  source     = "../../modules/alb"
  name       = "{app_name}"
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.subnets
  env        = "dev"
}}

module "ecs" {{
  source           = "../../modules/ecs-fargate"
  name             = "{app_name}"
  subnet_ids       = module.vpc.subnets
  target_group_arn = module.alb.target_group_arn
  ecr_url          = "public.ecr.aws/ecs/sample"
  env              = "dev"
}}

module "database" {{
  source = "../../modules/database"
  name   = "{app_name}"
  env    = "dev"
}}
""",
        "variables.tf": "variable \"aws_region\" { default = \"us-east-1\" }\n",
        "providers.tf": "terraform { required_providers { aws = { source = \"hashicorp/aws\", version = \"~> 5.0\" } } }\nprovider \"aws\" { region = var.aws_region }\n",
        "outputs.tf": """output "alb_dns_name" { value = module.alb.dns_name }
output "database_endpoint" { value = module.database.endpoint }
"""
    }

    env_prod = {
        "main.tf": env_dev["main.tf"].replace('"dev"', '"prod"'),
        "variables.tf": env_dev["variables.tf"],
        "providers.tf": env_dev["providers.tf"],
        "outputs.tf": env_dev["outputs.tf"]
    }

    return {"modules": modules, "envs": {"dev": env_dev, "prod": env_prod}}


def _build_aws_budget(app_name: str, db_type: str) -> Dict[str, Any]:
    modules = {
        "app-runner": {
            "main.tf": """resource "aws_apprunner_service" "service" {
  service_name = "${var.name}-app-${var.env}"
  source_configuration {
    image_repository {
      image_identifier      = "${var.image_url}:latest"
      image_repository_type = "ECR_PUBLIC"
      image_configuration { port = "5000" }
    }
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"image_url\" { default = \"public.ecr.aws/ecs/sample\" }\nvariable \"env\" {}\n",
            "outputs.tf": "output \"service_url\" { value = aws_apprunner_service.service.service_url }\n"
        }
    }

    env_dev = {
        "main.tf": f"""module "app_runner" {{
  source = "../../modules/app-runner"
  name   = "{app_name}"
  env    = "dev"
}}
""",
        "variables.tf": "variable \"aws_region\" { default = \"us-east-1\" }\n",
        "providers.tf": "terraform { required_providers { aws = { source = \"hashicorp/aws\", version = \"~> 5.0\" } } }\nprovider \"aws\" { region = var.aws_region }\n",
        "outputs.tf": "output \"service_url\" { value = module.app_runner.service_url }\n"
    }

    return {"modules": modules, "envs": {"dev": env_dev}}

def _build_aws_tuned(app_name: str, state: TuningState) -> Dict[str, Any]:
    clean_name = app_name.replace("-", "")
    
    modules = {}
    
    # 1. Base VPC
    modules["vpc"] = {
        "main.tf": """module "vpc" {
  source = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"
  
  name = "vpc--"
  cidr = "10.0.0.0/16"
  azs             = ["a", "b", "c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  
  enable_nat_gateway = true
  single_nat_gateway = true
}
""",
        "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"region\" {}\n",
        "outputs.tf": "output \"vpc_id\" { value = module.vpc.vpc_id }\noutput \"private_subnets\" { value = module.vpc.private_subnets }\noutput \"public_subnets\" { value = module.vpc.public_subnets }\n"
    }
    
    # 2. Compute Target based on TuningState
    if state.compute_model == "aks": # Corresponds to EKS in AWS
        modules["compute"] = {
            "main.tf": """module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = "eks--"
  cluster_version = "1.30"
  vpc_id          = var.vpc_id
  subnet_ids      = var.private_subnets

  eks_managed_node_groups = {
    general = {
      desired_size = var.min_replicas
      min_size     = var.min_replicas
      max_size     = var.max_replicas
      instance_types = ["t3.medium"]
    }
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"vpc_id\" {}\nvariable \"private_subnets\" { type = list(string) }\nvariable \"min_replicas\" { default = 2 }\nvariable \"max_replicas\" { default = 10 }\n",
            "outputs.tf": "output \"cluster_endpoint\" { value = module.eks.cluster_endpoint }\n"
        }
    elif state.compute_model == "container_app": # Corresponds to ECS Fargate
        modules["compute"] = {
            "main.tf": """resource "aws_ecs_cluster" "cluster" {
  name = "ecs--"
}
resource "aws_ecs_service" "svc" {
  name            = "svc-"
  cluster         = aws_ecs_cluster.cluster.id
  task_definition = aws_ecs_task_definition.task.arn
  desired_count   = var.min_replicas
  launch_type     = "FARGATE"
  network_configuration {
    subnets = var.private_subnets
  }
}
resource "aws_ecs_task_definition" "task" {
  family                   = "task-"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  container_definitions    = jsonencode([{
    name  = "main"
    image = "nginx:latest"
  }])
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"vpc_id\" {}\nvariable \"private_subnets\" { type = list(string) }\nvariable \"min_replicas\" { default = 1 }\nvariable \"max_replicas\" { default = 5 }\n",
            "outputs.tf": "output \"cluster_name\" { value = aws_ecs_cluster.cluster.name }\n"
        }
    else:
        # App Runner fallback
        modules["compute"] = {
            "main.tf": """resource "aws_apprunner_service" "app" {
  service_name = "app--"
  source_configuration {
    image_repository {
      image_identifier      = "public.ecr.aws/nginx/nginx:latest"
      image_repository_type = "ECR_PUBLIC"
    }
  }
  instance_configuration {
    cpu    = "1024"
    memory = "2048"
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"env\" {}\nvariable \"vpc_id\" {}\nvariable \"private_subnets\" { type = list(string) }\n",
            "outputs.tf": "output \"service_url\" { value = aws_apprunner_service.app.service_url }\n"
        }

    # Compose Environment bindings
    envs = {
        "prod": {
            "main.tf": f"""module "vpc" {{
  source = "../../modules/vpc"
  name = "{app_name}"
  region = "us-east-1"
  env = "prod"
}}

module "compute" {{
  source = "../../modules/compute"
  name = "{app_name}"
  env = "prod"
  vpc_id = module.vpc.vpc_id
  private_subnets = module.vpc.private_subnets
  {"min_replicas = " + str(state.compute_min_instances) if state.compute_model in ["aks", "container_app"] else ""}
  {"max_replicas = " + str(state.compute_max_instances) if state.compute_model in ["aks", "container_app"] else ""}
}}
"""
        }
    }
    
    return {
        "modules": modules,
        "envs": envs
    }
