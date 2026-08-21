"""
Cloud Templates Package: Provides real-world modular Terraform for AWS, Azure, GCP, and OCI across Enterprise, Growth, and Budget tiers.
"""
from core.architecture.cloud_templates.aws_templates import get_aws_templates
from core.architecture.cloud_templates.azure_templates import get_azure_templates

__all__ = ["get_aws_templates", "get_azure_templates"]
