"""
Azure Real-World Terraform Infrastructure Templates:
Supports Enterprise (AKS HA + FrontDoor + Cosmos/Postgres HA + Redis),
Growth (Discova App Service + Static Web App + KeyVault), and
Budget (Container Apps Serverless + Free SWA).
"""
from typing import Dict, Any, Optional
from core.architecture.tuning_state import TuningState


def get_azure_templates(app_name: str, tier: str, db_type: str = "mongodb", tuning_state: Optional[TuningState] = None) -> Dict[str, Any]:
    if tuning_state:
        return _build_azure_tuned(app_name, tuning_state)
        
    tier = tier.lower()
    if tier == "enterprise":
        return _build_azure_enterprise(app_name, db_type)
    elif tier == "budget":
        return _build_azure_budget(app_name, db_type)
    else:
        return _build_azure_growth(app_name, db_type)


def _build_azure_enterprise(app_name: str, db_type: str) -> Dict[str, Any]:
    clean_name = app_name.replace("-", "")
    is_mongo = "mongo" in db_type.lower()

    modules = {
        "resource-group": {
            "main.tf": """resource "azurerm_resource_group" "rg" {
  name     = "rg-${var.resource_group_name}-${var.location}-${var.env}"
  location = var.location
  tags     = { Environment = var.env, ManagedBy = "Terraform" }
}
""",
            "variables.tf": "variable \"resource_group_name\" {}\nvariable \"location\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"name\" { value = azurerm_resource_group.rg.name }\noutput \"location\" { value = azurerm_resource_group.rg.location }\noutput \"id\" { value = azurerm_resource_group.rg.id }\n"
        },
        "vnet": {
            "main.tf": """resource "azurerm_virtual_network" "vnet" {
  name                = "vnet-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  address_space       = ["10.0.0.0/16"]
}

resource "azurerm_subnet" "aks_subnet" {
  name                 = "snet-aks"
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.vnet.name
  address_prefixes     = ["10.0.1.0/24"]
}

resource "azurerm_subnet" "db_subnet" {
  name                 = "snet-db"
  resource_group_name  = var.resource_group_name
  virtual_network_name = azurerm_virtual_network.vnet.name
  address_prefixes     = ["10.0.2.0/24"]
  delegation {
    name = "fs-delegation"
    service_delegation {
      name    = "Microsoft.DBforPostgreSQL/flexibleServers"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"aks_subnet_id\" { value = azurerm_subnet.aks_subnet.id }\noutput \"db_subnet_id\" { value = azurerm_subnet.db_subnet.id }\noutput \"vnet_id\" { value = azurerm_virtual_network.vnet.id }\n"
        },
        "aks": {
            "main.tf": """resource "azurerm_kubernetes_cluster" "aks" {
  name                = "aks-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  dns_prefix          = "aks-${var.name}-${var.env}"
  sku_tier            = "Standard"

  default_node_pool {
    name                = "systempool"
    node_count          = var.node_count
    vm_size             = var.vm_size
    vnet_subnet_id      = var.subnet_id
    enable_auto_scaling = true
    min_count           = 2
    max_count           = 10
    zones               = ["1", "2", "3"]
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin    = "azure"
    load_balancer_sku = "standard"
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"subnet_id\" {}\nvariable \"node_count\" { default = 3 }\nvariable \"vm_size\" { default = \"Standard_D4s_v5\" }\n",
            "outputs.tf": "output \"id\" { value = azurerm_kubernetes_cluster.aks.id }\noutput \"kube_config\" { value = azurerm_kubernetes_cluster.aks.kube_config_raw; sensitive = true }\noutput \"principal_id\" { value = azurerm_kubernetes_cluster.aks.identity[0].principal_id }\n"
        },
        "database": {
            "main.tf": """resource "azurerm_cosmosdb_account" "cosmos" {
  name                = "cosmos-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  offer_type          = "Standard"
  kind                = "MongoDB"

  capabilities {
    name = "EnableMongo"
  }

  consistency_policy {
    consistency_level = "Session"
  }

  geo_location {
    location          = var.location
    failover_priority = 0
  }
}
""" if is_mongo else """resource "azurerm_postgresql_flexible_server" "pg" {
  name                   = "psql-${var.name}-${var.env}"
  resource_group_name    = var.resource_group_name
  location               = var.location
  version                = "16"
  delegated_subnet_id    = var.subnet_id
  administrator_login    = var.db_user
  administrator_password = var.db_password
  zone                   = "1"
  storage_mb             = 65536
  sku_name               = "GP_Standard_D4ds_v5"

  high_availability {
    mode                      = "ZoneRedundant"
    standby_availability_zone = "2"
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"subnet_id\" { default = \"\" }\nvariable \"db_user\" { default = \"adminuser\" }\nvariable \"db_password\" { default = \"ChangeMe123!#$\" }\n",
            "outputs.tf": "output \"endpoint\" { value = " + ("azurerm_cosmosdb_account.cosmos.endpoint" if is_mongo else "azurerm_postgresql_flexible_server.pg.fqdn") + " }\n"
        },
        "redis": {
            "main.tf": """resource "azurerm_redis_cache" "redis" {
  name                = "redis-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  capacity            = 2
  family              = "C"
  sku_name            = "Standard"
  enable_non_ssl_port = false
  minimum_tls_version = "1.2"
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"hostname\" { value = azurerm_redis_cache.redis.hostname }\noutput \"ssl_port\" { value = azurerm_redis_cache.redis.ssl_port }\noutput \"primary_access_key\" { value = azurerm_redis_cache.redis.primary_access_key; sensitive = true }\n"
        },
        "key-vault": {
            "main.tf": """resource "azurerm_key_vault" "kv" {
  name                      = replace("kv-${var.name}-${var.env}", "_", "-")
  location                  = var.location
  resource_group_name       = var.resource_group_name
  tenant_id                 = var.tenant_id
  sku_name                  = "premium"
  enable_rbac_authorization = true
  purge_protection_enabled  = true
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"tenant_id\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"id\" { value = azurerm_key_vault.kv.id }\noutput \"vault_uri\" { value = azurerm_key_vault.kv.vault_uri }\n"
        },
        "acr": {
            "main.tf": """resource "azurerm_container_registry" "acr" {
  name                = replace("acr${var.name}${var.env}", "-", "")
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = "Premium"
  admin_enabled       = true
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"login_server\" { value = azurerm_container_registry.acr.login_server }\n"
        },
        "blob-storage": {
            "main.tf": """resource "azurerm_storage_account" "sa" {
  name                     = replace("st${var.name}${var.env}", "-", "")
  resource_group_name      = var.resource_group_name
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "ZRS"
  min_tls_version          = "TLS1_2"
}

resource "azurerm_storage_container" "uploads" {
  name                  = "uploads"
  storage_account_name  = azurerm_storage_account.sa.name
  container_access_type = "private"
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"primary_blob_endpoint\" { value = azurerm_storage_account.sa.primary_blob_endpoint }\n"
        }
    }

    env_dev = {
        "main.tf": f"""module "resource_group" {{
  source              = "../../modules/resource-group"
  resource_group_name = "{app_name}"
  location            = var.location
  env                 = "dev"
}}

module "vnet" {{
  source              = "../../modules/vnet"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  env                 = "dev"
}}

module "aks" {{
  source              = "../../modules/aks"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  subnet_id           = module.vnet.aks_subnet_id
  node_count          = 2
  vm_size             = "Standard_D2s_v5"
  env                 = "dev"
}}

module "database" {{
  source              = "../../modules/database"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  subnet_id           = module.vnet.db_subnet_id
  env                 = "dev"
}}

module "redis" {{
  source              = "../../modules/redis"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  env                 = "dev"
}}

module "acr" {{
  source              = "../../modules/acr"
  name                = "{clean_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  env                 = "dev"
}}

module "keyvault" {{
  source              = "../../modules/key-vault"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  tenant_id           = var.tenant_id
  env                 = "dev"
}}

module "storage" {{
  source              = "../../modules/blob-storage"
  name                = "{clean_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  env                 = "dev"
}}
""",
        "variables.tf": """variable "location" { default = "southeastasia" }
variable "tenant_id" { default = "00000000-0000-0000-0000-000000000000" }
""",
        "providers.tf": """terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 3.0" }
  }
}
provider "azurerm" { features {} }
""",
        "outputs.tf": """output "aks_id" { value = module.aks.id }
output "db_endpoint" { value = module.database.endpoint }
output "acr_login_server" { value = module.acr.login_server }
"""
    }

    env_prod = {
        "main.tf": env_dev["main.tf"].replace('"dev"', '"prod"').replace('node_count          = 2', 'node_count          = 4').replace('Standard_D2s_v5', 'Standard_D4s_v5'),
        "variables.tf": env_dev["variables.tf"],
        "providers.tf": env_dev["providers.tf"],
        "outputs.tf": env_dev["outputs.tf"]
    }

    return {"modules": modules, "envs": {"dev": env_dev, "prod": env_prod}}


def _build_azure_growth(app_name: str, db_type: str) -> Dict[str, Any]:
    from core.scaffold import enterprise_templates
    clean_name = app_name.replace("-", "")
    is_mongo = "mongo" in db_type.lower()

    modules = {
        "resource-group": enterprise_templates.get_module_resource_group(),
        "acr": enterprise_templates.get_module_acr(),
        "key-vault": enterprise_templates.get_module_keyvault(),
        "app-service": enterprise_templates.get_module_app_service(),
        "static-web-app": enterprise_templates.get_module_static_web_app(),
        "database": {
            "main.tf": """resource "azurerm_cosmosdb_account" "cosmos" {
  name                = "cosmos-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  offer_type          = "Standard"
  kind                = "MongoDB"
  capabilities { name = "EnableMongo" }
  consistency_policy { consistency_level = "Session" }
  geo_location { location = var.location; failover_priority = 0 }
}
""" if is_mongo else """resource "azurerm_postgresql_flexible_server" "pg" {
  name                   = "psql-${var.name}-${var.env}"
  resource_group_name    = var.resource_group_name
  location               = var.location
  version                = "16"
  administrator_login    = "adminuser"
  administrator_password = "ChangeMe123!#$"
  zone                   = "1"
  storage_mb             = 32768
  sku_name               = "B_Standard_B2s"
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"endpoint\" { value = " + ("azurerm_cosmosdb_account.cosmos.endpoint" if is_mongo else "azurerm_postgresql_flexible_server.pg.fqdn") + " }\n"
        }
    }

    env_dev = enterprise_templates.get_env_terraform("dev", app_name)
    env_prod = enterprise_templates.get_env_terraform("prod", app_name)

    return {"modules": modules, "envs": {"dev": env_dev, "prod": env_prod}}


def _build_azure_budget(app_name: str, db_type: str) -> Dict[str, Any]:
    clean_name = app_name.replace("-", "")
    is_mongo = "mongo" in db_type.lower()

    modules = {
        "resource-group": {
            "main.tf": "resource \"azurerm_resource_group\" \"rg\" { name = \"rg-${var.name}-${var.env}\"; location = var.location }\n",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"name\" { value = azurerm_resource_group.rg.name }\noutput \"location\" { value = azurerm_resource_group.rg.location }\n"
        },
        "container-apps": {
            "main.tf": """resource "azurerm_log_analytics_workspace" "logs" {
  name                = "log-${var.name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
}

resource "azurerm_container_app_environment" "env" {
  name                       = "cae-${var.name}-${var.env}"
  location                   = var.location
  resource_group_name        = var.resource_group_name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.logs.id
}

resource "azurerm_container_app" "app" {
  name                         = "ca-${var.name}-${var.env}"
  container_app_environment_id = azurerm_container_app_environment.env.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"

  template {
    min_replicas = 0
    max_replicas = 3
    container {
      name   = "backend"
      image  = "${var.acr_server}/backend:latest"
      cpu    = 0.25
      memory = "0.5Gi"
    }
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"acr_server\" { default = \"mcr.microsoft.com\" }\n",
            "outputs.tf": "output \"fqdn\" { value = azurerm_container_app.app.latest_revision_fqdn }\n"
        },
        "static-web-app": {
            "main.tf": "resource \"azurerm_static_web_app\" \"swa\" { name = \"swa-${var.name}-${var.env}\"; resource_group_name = var.resource_group_name; location = \"eastasia\"; sku_tier = \"Free\"; sku_size = \"Free\" }\n",
            "variables.tf": "variable \"name\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"default_host_name\" { value = azurerm_static_web_app.swa.default_host_name }\n"
        }
    }

    env_dev = {
        "main.tf": f"""module "resource_group" {{
  source   = "../../modules/resource-group"
  name     = "{app_name}"
  location = var.location
  env      = "dev"
}}

module "container_app" {{
  source              = "../../modules/container-apps"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  env                 = "dev"
}}

module "frontend_swa" {{
  source              = "../../modules/static-web-app"
  name                = "{app_name}"
  resource_group_name = module.resource_group.name
  env                 = "dev"
}}
""",
        "variables.tf": "variable \"location\" { default = \"southeastasia\" }\n",
        "providers.tf": "terraform { required_providers { azurerm = { source = \"hashicorp/azurerm\", version = \"~> 3.0\" } } }\nprovider \"azurerm\" { features {} }\n",
        "outputs.tf": "output \"backend_url\" { value = module.container_app.fqdn }\noutput \"frontend_url\" { value = module.frontend_swa.default_host_name }\n"
    }

    return {"modules": modules, "envs": {"dev": env_dev}}

def _build_azure_tuned(app_name: str, state: TuningState) -> Dict[str, Any]:
    clean_name = app_name.replace("-", "")
    
    modules = {}
    
    # 1. Base Resource Group
    modules["resource-group"] = {
        "main.tf": """resource "azurerm_resource_group" "rg" {
  name     = "rg---"
  location = var.location
  tags     = { Environment = var.env, ManagedBy = "DevOps-God Wizard" }
}
""",
        "variables.tf": "variable \"resource_group_name\" {}\nvariable \"location\" {}\nvariable \"env\" {}\n",
        "outputs.tf": "output \"name\" { value = azurerm_resource_group.rg.name }\noutput \"location\" { value = azurerm_resource_group.rg.location }\noutput \"id\" { value = azurerm_resource_group.rg.id }\n"
    }
    
    # 2. Compute Target based on TuningState
    if state.compute_model == "aks":
        modules["compute"] = {
            "main.tf": """resource "azurerm_kubernetes_cluster" "aks" {
  name                = "aks--"
  location            = var.location
  resource_group_name = var.resource_group_name
  dns_prefix          = "aks-"
  
  default_node_pool {
    name                = "systempool"
    vm_size             = "Standard_D4s_v5"
    enable_auto_scaling = true
    min_count           = var.min_replicas
    max_count           = var.max_replicas
  }
  identity { type = "SystemAssigned" }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"min_replicas\" { default = 2 }\nvariable \"max_replicas\" { default = 10 }\n",
            "outputs.tf": "output \"id\" { value = azurerm_kubernetes_cluster.aks.id }\n"
        }
    elif state.compute_model == "container_app":
        modules["compute"] = {
            "main.tf": """resource "azurerm_container_app_environment" "env" {
  name                = "cae--"
  location            = var.location
  resource_group_name = var.resource_group_name
}

resource "azurerm_container_app" "app" {
  name                         = "ca--"
  container_app_environment_id = azurerm_container_app_environment.env.id
  resource_group_name          = var.resource_group_name
  revision_mode                = "Single"
  
  template {
    container {
      name   = "main"
      image  = "nginx:latest"
      cpu    = var.cpu
      memory = var.memory
    }
    min_replicas = var.min_replicas
    max_replicas = var.max_replicas
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"min_replicas\" { default = 1 }\nvariable \"max_replicas\" { default = 5 }\nvariable \"cpu\" { default = 0.5 }\nvariable \"memory\" { default = \"1Gi\" }\n",
            "outputs.tf": "output \"id\" { value = azurerm_container_app.app.id }\n"
        }
    elif state.compute_model == "vmss":
        modules["compute"] = {
            "main.tf": """resource "azurerm_linux_virtual_machine_scale_set" "vmss" {
  name                = "vmss--"
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = "Standard_F2"
  instances           = var.min_replicas
  admin_username      = "adminuser"
  # Authentication and networking blocks omitted for brevity
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"min_replicas\" { default = 2 }\n",
            "outputs.tf": "output \"id\" { value = azurerm_linux_virtual_machine_scale_set.vmss.id }\n"
        }
    else:
        # App Service / VM fallback
        modules["compute"] = {
            "main.tf": """resource "azurerm_service_plan" "asp" {
  name                = "asp--"
  resource_group_name = var.resource_group_name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "P1v2"
}
resource "azurerm_linux_web_app" "app" {
  name                = "app--"
  resource_group_name = var.resource_group_name
  location            = var.location
  service_plan_id     = azurerm_service_plan.asp.id
  site_config {}
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"id\" { value = azurerm_linux_web_app.app.id }\n"
        }

    # 3. Database
    if state.db_service == "cosmos_mongo":
        modules["database"] = {
            "main.tf": """resource "azurerm_cosmosdb_account" "db" {
  name                = "cosmos--"
  location            = var.location
  resource_group_name = var.resource_group_name
  offer_type          = "Standard"
  kind                = "MongoDB"
  
  consistency_policy {
    consistency_level = "Session"
  }
  geo_location {
    location          = var.location
    failover_priority = 0
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\n",
            "outputs.tf": "output \"endpoint\" { value = azurerm_cosmosdb_account.db.endpoint }\n"
        }
    elif state.db_service == "flexible_postgres":
        modules["database"] = {
            "main.tf": """resource "azurerm_postgresql_flexible_server" "db" {
  name                   = "psql--"
  resource_group_name    = var.resource_group_name
  location               = var.location
  version                = "14"
  administrator_login    = "psqladmin"
  administrator_password = "ComplexPassword!123"
  sku_name               = "B_Standard_B1ms"
  storage_mb             = 32768
  
  high_availability {
    mode = var.ha_mode
  }
}
""",
            "variables.tf": "variable \"name\" {}\nvariable \"location\" {}\nvariable \"resource_group_name\" {}\nvariable \"env\" {}\nvariable \"ha_mode\" { default = \"ZoneRedundant\" }\n",
            "outputs.tf": "output \"fqdn\" { value = azurerm_postgresql_flexible_server.db.fqdn }\n"
        }

    # Compose Environment bindings
    envs = {
        "prod": {
            "main.tf": f"""module "rg" {{
  source = "../../modules/resource-group"
  resource_group_name = "{app_name}"
  location = "eastus"
  env = "prod"
}}

module "compute" {{
  source = "../../modules/compute"
  name = "{app_name}"
  location = module.rg.location
  resource_group_name = module.rg.name
  env = "prod"
  min_replicas = {state.compute_min_instances}
  max_replicas = {state.compute_max_instances}
}}
"""
        }
    }
    
    # Conditionally bind database if it exists
    if state.db_service:
        ha_mapped = "ZoneRedundant" if state.db_ha_mode == "zone_redundant" else "Disabled"
        envs["prod"]["main.tf"] += f"""
module "database" {{
  source = "../../modules/database"
  name = "{app_name}"
  location = module.rg.location
  resource_group_name = module.rg.name
  env = "prod"
  {f'ha_mode = "{ha_mapped}"' if state.db_service == 'flexible_postgres' else ''}
}}
"""

    return {
        "modules": modules,
        "envs": envs
    }
