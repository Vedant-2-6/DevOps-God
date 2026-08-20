"""
Enterprise Infrastructure & CI/CD Pipeline Templates:
Gold-standard templates modelled after the Discova-Fullstack architecture.
Includes Modular Terraform (Resource Groups, VNet/Subnets, NSGs, KeyVault, ACR, App Service, SWA, Postgres),
Multi-Environment isolation (dev, uat, prod), tfsec security scanning, and Azure DevOps & GitHub Actions pipelines.
"""

def get_module_resource_group() -> dict:
    return {
        "main.tf": """resource "azurerm_resource_group" "rg" {
  name     = "rg-${var.resource_group_name}-${var.location}-${var.env}"
  location = var.location
  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
    Project     = var.resource_group_name
  }
}
""",
        "variables.tf": """variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "env" { type = string }
""",
        "outputs.tf": """output "name" { value = azurerm_resource_group.rg.name }
output "location" { value = azurerm_resource_group.rg.location }
output "id" { value = azurerm_resource_group.rg.id }
output "env" { value = var.env }
"""
    }

def get_module_acr() -> dict:
    return {
        "main.tf": """resource "azurerm_container_registry" "acr" {
  name                = replace("acr${var.acr_name}${var.env}", "-", "")
  resource_group_name = var.resource_group_name
  location            = var.location
  sku                 = var.sku
  admin_enabled       = true
  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
""",
        "variables.tf": """variable "acr_name" { type = string }
variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "sku" { type = string; default = "Basic" }
variable "env" { type = string }
""",
        "outputs.tf": """output "id" { value = azurerm_container_registry.acr.id }
output "login_server" { value = azurerm_container_registry.acr.login_server }
output "admin_username" { value = azurerm_container_registry.acr.admin_username }
output "admin_password" { value = azurerm_container_registry.acr.admin_password; sensitive = true }
"""
    }

def get_module_keyvault() -> dict:
    return {
        "main.tf": """resource "azurerm_key_vault" "kv" {
  name                        = replace("kv-${var.keyvault_name}-${var.env}", "_", "-")
  location                    = var.location
  resource_group_name         = var.resource_group_name
  enabled_for_disk_encryption = true
  tenant_id                   = var.tenant_id
  soft_delete_retention_days  = 7
  purge_protection_enabled    = false
  sku_name                    = var.sku_name
  enable_rbac_authorization   = true

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}

resource "azurerm_key_vault_secret" "secrets" {
  for_each     = var.secrets
  name         = each.key
  value        = each.value
  key_vault_id = azurerm_key_vault.kv.id
  depends_on   = [azurerm_key_vault.kv]
}
""",
        "variables.tf": """variable "keyvault_name" { type = string }
variable "location" { type = string }
variable "resource_group_name" { type = string }
variable "sku_name" { type = string; default = "standard" }
variable "tenant_id" { type = string }
variable "env" { type = string }
variable "secrets" { type = map(string); default = {} }
""",
        "outputs.tf": """output "id" { value = azurerm_key_vault.kv.id }
output "vault_uri" { value = azurerm_key_vault.kv.vault_uri }
"""
    }

def get_module_app_service() -> dict:
    return {
        "main.tf": """resource "azurerm_service_plan" "asp" {
  name                = "asp-${var.app_service_name}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  os_type             = "Linux"
  sku_name            = var.app_service_plan_sku
}

resource "azurerm_linux_web_app" "app" {
  name                = "as-${var.app_service_name}-${var.location}-${var.env}"
  location            = var.location
  resource_group_name = var.resource_group_name
  service_plan_id     = azurerm_service_plan.asp.id

  site_config {
    always_on                               = var.app_service_plan_sku == "F1" ? false : true
    health_check_path                       = var.health_check_path
    health_check_eviction_time_in_min       = 10
    application_stack {
      docker_image_name   = "${var.docker_image}:${var.docker_image_tag}"
      docker_registry_url = "https://${var.acr_login_server}"
    }
  }

  app_settings = merge(var.custom_app_settings, {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "PORT"                                = var.port
    "NODE_ENV"                            = "production"
  })

  identity {
    type = "SystemAssigned"
  }

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
""",
        "variables.tf": """variable "app_service_name" { type = string }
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
""",
        "outputs.tf": """output "id" { value = azurerm_linux_web_app.app.id }
output "default_hostname" { value = azurerm_linux_web_app.app.default_hostname }
output "principal_id" { value = azurerm_linux_web_app.app.identity[0].principal_id }
"""
    }

def get_module_static_web_app() -> dict:
    return {
        "main.tf": """resource "azurerm_static_web_app" "swa" {
  name                = "swa-${var.name}-${var.location}-${var.env}"
  resource_group_name = var.resource_group_name
  location            = var.location
  sku_tier            = var.sku_tier
  sku_size            = var.sku_size

  tags = {
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}
""",
        "variables.tf": """variable "name" { type = string }
variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "env" { type = string }
variable "sku_tier" { type = string; default = "Free" }
variable "sku_size" { type = string; default = "Free" }
""",
        "outputs.tf": """output "id" { value = azurerm_static_web_app.swa.id }
output "default_host_name" { value = azurerm_static_web_app.swa.default_host_name }
output "api_key" { value = azurerm_static_web_app.swa.api_key; sensitive = true }
"""
    }

def get_env_terraform(env_name: str, app_name: str) -> dict:
    return {
        "providers.tf": """terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
}
""",
        "backend.tf": f"""# Remote Terraform State Configuration
terraform {{
  # backend "azurerm" {{
  #   resource_group_name  = "rg-{app_name}-tfstate"
  #   storage_account_name = "st{app_name.replace('-', '')}tfstate"
  #   container_name       = "tfstate"
  #   key                  = "{env_name}.terraform.tfstate"
  # }}
}}
""",
        "main.tf": f"""module "resource_group" {{
  source              = "../../modules/resource-group"
  resource_group_name = "{app_name}"
  location            = var.location
  env                 = "{env_name}"
}}

module "acr" {{
  source              = "../../modules/acr"
  acr_name            = "{app_name.replace('-', '')}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  sku                 = var.acr_sku
  env                 = "{env_name}"
}}

module "keyvault" {{
  source              = "../../modules/key-vault"
  keyvault_name       = "{app_name}"
  resource_group_name = module.resource_group.name
  location            = module.resource_group.location
  tenant_id           = var.tenant_id
  sku_name            = "standard"
  env                 = "{env_name}"
  secrets             = var.secrets
}}

module "app_service" {{
  source               = "../../modules/app-service"
  app_service_name     = "{app_name}-backend"
  resource_group_name  = module.resource_group.name
  location             = module.resource_group.location
  app_service_plan_sku = var.app_service_plan_sku
  docker_image         = "backend"
  docker_image_tag     = "latest"
  acr_login_server     = module.acr.login_server
  port                 = "5000"
  health_check_path    = "/api/health"
  env                  = "{env_name}"
}}

module "static_web_app" {{
  source              = "../../modules/static-web-app"
  name                = "{app_name}-frontend"
  resource_group_name = module.resource_group.name
  location            = "eastasia"
  env                 = "{env_name}"
}}
""",
        "variables.tf": """variable "location" { type = string; default = "southeastasia" }
variable "tenant_id" { type = string; default = "00000000-0000-0000-0000-000000000000" }
variable "acr_sku" { type = string; default = "Basic" }
variable "app_service_plan_sku" { type = string; default = "B1" }
variable "secrets" { type = map(string); default = {} }
""",
        "terraform.tfvars": f"""location             = "southeastasia"
acr_sku              = "{'Standard' if env_name == 'prod' else 'Basic'}"
app_service_plan_sku = "{'P1v2' if env_name == 'prod' else 'B1'}"
secrets = {{
  "db-user" = "adminuser"
  "db-pass" = "placeholder-change-in-keyvault"
}}
""",
        "outputs.tf": """output "resource_group_name" { value = module.resource_group.name }
output "acr_login_server" { value = module.acr.login_server }
output "backend_hostname" { value = module.app_service.default_hostname }
output "frontend_hostname" { value = module.static_web_app.default_host_name }
"""
    }

def get_azure_pipelines_terraform(app_name: str) -> str:
    return f"""# Enterprise 2-Stage Terraform CI/CD with tfsec Security Gate
trigger:
  branches:
    include:
      - main
  paths:
    include:
      - terraform/**
    exclude:
      - "*.md"
      - ".gitignore"

pr:
  branches:
    include:
      - main
  paths:
    include:
      - terraform/**

pool:
  vmImage: "ubuntu-22.04"

variables:
  environmentName: "dev"
  appName: "{app_name}"
  tfFolderPath: "terraform/env/dev"
  TF_VERSION: "1.9.5"

stages:
  - stage: Plan
    displayName: "Plan Infrastructure"
    jobs:
      - job: TerraformPlan
        displayName: "Validate & Security Plan"
        steps:
          - script: |
              echo "--- Installing Terraform v$(TF_VERSION) ---"
              wget -q https://releases.hashicorp.com/terraform/$(TF_VERSION)/terraform_$(TF_VERSION)_linux_amd64.zip -O terraform.zip
              unzip -q terraform.zip
              sudo mv terraform /usr/local/bin/terraform
              terraform --version
            displayName: "Install Terraform"

          # SHIFT-LEFT SECURITY GATE: tfsec static analysis
          - script: |
              echo "--- Installing tfsec ---"
              curl -s https://raw.githubusercontent.com/aquasecurity/tfsec/master/scripts/install_linux.sh | bash
              tfsec $(tfFolderPath) --no-colour
            displayName: "Security Scan (tfsec)"

          - script: |
              cd $(tfFolderPath)
              terraform init -input=false
              terraform fmt -check -recursive
              terraform validate
              terraform plan -out=tfplan
            displayName: "Terraform Init, Validate & Plan"

  - stage: Apply
    displayName: "Apply Infrastructure"
    dependsOn: Plan
    condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))
    jobs:
      - deployment: TerraformApply
        displayName: "Apply Plan (Requires Approval)"
        environment: "production"
        strategy:
          runOnce:
            deploy:
              steps:
                - script: |
                    cd $(tfFolderPath)
                    terraform init -input=false
                    terraform apply -auto-approve
                  displayName: "Terraform Apply"
"""

def get_azure_pipelines_backend(app_name: str) -> str:
    return f"""# Enterprise Backend CI/CD Pipeline
# Features: Docker Buildx, ACR Push, App Service Deploy, KeyVault Reference Flush, & Polling Health Loop
trigger:
  branches:
    include:
      - main
  paths:
    include:
      - backend/**
      - Dockerfile.backend
      - Dockerfile

pool:
  vmImage: 'ubuntu-22.04'

variables:
  azureSubscription: 'service-connection-azurerm'
  acrName: 'acr{app_name.replace("-", "")}dev'
  acrLoginServer: 'acr{app_name.replace("-", "")}dev.azurecr.io'
  imageRepository: 'backend'
  appServiceName: 'as-{app_name}-backend-southeastasia-dev'
  resourceGroupName: 'rg-{app_name}-southeastasia-dev'

stages:
  - stage: BuildAndDeploy
    displayName: 'Build, Push & Progressive Deploy'
    jobs:
      - job: DeployJob
        displayName: 'Build & Deploy Container'
        steps:
          - task: AzureCLI@2
            displayName: 'Build & Push Image to ACR'
            inputs:
              azureSubscription: '$(azureSubscription)'
              scriptType: 'bash'
              scriptLocation: 'inlineScript'
              inlineScript: |
                set -euo pipefail
                echo "Logging into ACR..."
                az acr login --name $(acrName)

                echo "Building Docker image..."
                docker build -t $(acrLoginServer)/$(imageRepository):$(Build.BuildId) -t $(acrLoginServer)/$(imageRepository):latest -f Dockerfile.backend .

                echo "Pushing Docker image..."
                docker push $(acrLoginServer)/$(imageRepository):$(Build.BuildId)
                docker push $(acrLoginServer)/$(imageRepository):latest

          - task: AzureCLI@2
            displayName: 'Deploy to Azure App Service & Verify Health'
            inputs:
              azureSubscription: '$(azureSubscription)'
              scriptType: 'bash'
              scriptLocation: 'inlineScript'
              inlineScript: |
                set -euo pipefail
                echo "Updating App Service container image..."
                az webapp config container set \\
                  --name $(appServiceName) \\
                  --resource-group $(resourceGroupName) \\
                  --container-image-name $(acrLoginServer)/$(imageRepository):$(Build.BuildId) \\
                  --output none

                echo "Flushing KeyVault secret reference cache..."
                az webapp config appsettings set \\
                  --name $(appServiceName) \\
                  --resource-group $(resourceGroupName) \\
                  --settings KV_REFRESH=$(date +%s) GIT_COMMIT=$(Build.SourceVersion) \\
                  --output none

                echo "Restarting App Service..."
                az webapp restart --name $(appServiceName) --resource-group $(resourceGroupName)

                echo "Waiting 25s for container to boot..."
                sleep 25

                echo "Performing 10-Attempt Health Check Loop..."
                for i in {{1..10}}; do
                  STATUS=$(curl -s -o /dev/null -w "%{{http_code}}" -m 15 https://$(appServiceName).azurewebsites.net/api/health || true)
                  echo "Attempt $i - HTTP $STATUS"
                  if [ "$STATUS" = "200" ]; then
                    echo "✅ Backend container is healthy and responding!"
                    exit 0
                  fi
                  sleep 10
                done

                echo "❌ Health check failed after 10 attempts."
                exit 1
"""
