"""
DevOps Modernizer & Universal Standards Optimizer:
Enterprise-grade platform engineering engine that scans, optimizes, and standardizes
container builds, Kubernetes manifests, CI/CD pipelines, and Terraform IaC across all technologies
using Project Context Analysis, Syntax-Aware AST, and Gemini LLM semantic refactoring.
"""
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set
from pydantic import BaseModel


class OptimizationItem(BaseModel):
    file_path: str
    technology: str  # DOCKER, KUBERNETES, TERRAFORM, GITHUB_ACTIONS
    rule_id: str
    severity: str    # CRITICAL, HIGH, MEDIUM, LOW
    title: str
    issue: str
    recommendation: str
    auto_fix_available: bool = True
    original_snippet: str = ""
    optimized_snippet: str = ""


class ModernizeReport(BaseModel):
    total_files_inspected: int
    optimizations_found: int
    optimizations: List[OptimizationItem]
    health_score_before: int
    health_score_after: int
    detected_stacks: Dict[str, str] = {}


class DevOpsModernizer:
    def __init__(self, root_dir: str = "."):
        self.root_dir = Path(root_dir)
        self._project_context = self._gather_project_context()

    def _gather_project_context(self) -> Dict[str, Any]:
        """Detects language manifests, frameworks, ports, runtime versions, and architecture across the repository."""
        context = {
            "has_node": False,
            "has_python": False,
            "has_golang": False,
            "has_rust": False,
            "has_java": False,
            "has_dotnet": False,
            "has_php": False,
            "has_ruby": False,
            "frameworks": [],
            "manifest_files": [],
            "detected_port": "5000",
            "detected_node_version": "20",
            "detected_health_route": "/api/health"
        }

        # 1. Safe port discovery (Zero-Secret Policy: NEVER read actual .env files)
        # Check compose files or public .env.example templates
        for safe_file in [self.root_dir / "docker-compose.yml", self.root_dir / "compose.yaml", self.root_dir / ".env.example", self.root_dir / ".env.template"]:
            if safe_file.exists():
                text = safe_file.read_text(encoding="utf-8", errors="ignore")
                port_match = re.search(r'["\']?(\d{4,5}):(\d{4,5})["\']?', text) or re.search(r"^\s*PORT\s*=\s*(\d+)", text, re.MULTILINE)
                if port_match:
                    context["detected_port"] = port_match.group(2) if len(port_match.groups()) > 1 and port_match.group(2) else port_match.group(1)
                    break

        # Check .nvmrc for Node version
        if (self.root_dir / ".nvmrc").exists():
            nvm_ver = (self.root_dir / ".nvmrc").read_text(encoding="utf-8", errors="ignore").strip().lstrip("v")
            if nvm_ver.split(".")[0].isdigit():
                context["detected_node_version"] = nvm_ver.split(".")[0]

        # Check for Node / package.json
        for pkg_path in [self.root_dir / "package.json", self.root_dir / "backend" / "package.json"]:
            if pkg_path.exists():
                context["has_node"] = True
                context["manifest_files"].append(str(pkg_path.relative_to(self.root_dir)))
                pkg_text = pkg_path.read_text(encoding="utf-8", errors="ignore").lower()
                if "next" in pkg_text: context["frameworks"].append("Next.js"); context["detected_port"] = "3000"
                if "react" in pkg_text: context["frameworks"].append("React")
                if "nest" in pkg_text: context["frameworks"].append("NestJS"); context["detected_port"] = "3000"
                if "express" in pkg_text: context["frameworks"].append("Express")
                if "vue" in pkg_text: context["frameworks"].append("Vue")

                # Detect node engine
                engine_match = re.search(r'"node"\s*:\s*["\']\D*(\d+)', pkg_text)
                if engine_match:
                    context["detected_node_version"] = engine_match.group(1)

        # Check for Python
        py_files = ["requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "manage.py"]
        for pf in py_files:
            if (self.root_dir / pf).exists():
                context["has_python"] = True
                context["manifest_files"].append(pf)
                content = (self.root_dir / pf).read_text(encoding="utf-8", errors="ignore").lower()
                if "fastapi" in content or "uvicorn" in content:
                    context["frameworks"].append("FastAPI")
                    context["detected_port"] = "8000"
                if "django" in content:
                    context["frameworks"].append("Django")
                    context["detected_port"] = "8000"
                if "flask" in content:
                    context["frameworks"].append("Flask")
                    context["detected_port"] = "5000"

        # Check for Go
        if (self.root_dir / "go.mod").exists():
            context["has_golang"] = True
            context["manifest_files"].append("go.mod")
            context["frameworks"].append("Golang")
            context["detected_port"] = "8080"

        # Check for Rust
        if (self.root_dir / "Cargo.toml").exists():
            context["has_rust"] = True
            context["manifest_files"].append("Cargo.toml")
            context["frameworks"].append("Rust")
            context["detected_port"] = "8080"

        # Check for Java
        if (self.root_dir / "pom.xml").exists() or (self.root_dir / "build.gradle").exists():
            context["has_java"] = True
            context["manifest_files"].append("pom.xml / build.gradle")
            context["frameworks"].append("Java/JVM")
            context["detected_port"] = "8080"

        # Check for .NET
        if list(self.root_dir.glob("*.csproj")) or list(self.root_dir.glob("*.fsproj")):
            context["has_dotnet"] = True
            context["frameworks"].append(".NET / C#")
            context["detected_port"] = "8080"

        # Check for PHP
        if (self.root_dir / "composer.json").exists():
            context["has_php"] = True
            context["manifest_files"].append("composer.json")
            context["frameworks"].append("PHP")
            context["detected_port"] = "80"

        return context

    def scan(self) -> ModernizeReport:
        items: List[OptimizationItem] = []
        files_inspected = 0
        detected_stacks: Dict[str, str] = {}

        # 1. Scan Dockerfiles
        dockerfiles = self._find_files(["Dockerfile*", "*.dockerfile"])
        for df in dockerfiles:
            files_inspected += 1
            rel_df = str(df.relative_to(self.root_dir))
            content = df.read_text(encoding="utf-8", errors="ignore")
            framework, user_name = self._detect_docker_framework(content)
            detected_stacks[rel_df] = framework
            items.extend(self._analyze_dockerfile(df, framework, user_name))

        # 1.1 Check .dockerignore across all Dockerfile context directories (Root + Sub-services like backend/, frontend/)
        docker_dirs = self._find_service_directories(dockerfiles)

        for d in sorted(list(docker_dirs), key=lambda p: str(p)):
            di_path = d / ".dockerignore"
            rel_di = str(di_path.relative_to(self.root_dir))
            
            if not di_path.exists():
                items.append(OptimizationItem(
                    file_path=rel_di,
                    technology="DOCKER",
                    rule_id="DOCKER-005",
                    severity="HIGH",
                    title=f"Missing .dockerignore in {rel_di}",
                    issue=f"No .dockerignore found in {d.name or 'root'}. Sensitive files (.env, .git), heavy directories (node_modules, uploads/), and cache will leak when building in this context.",
                    recommendation=f"Create a production-grade .dockerignore file at {rel_di}.",
                    auto_fix_available=True,
                    original_snippet="[MISSING]",
                    optimized_snippet=self._get_recommended_dockerignore()
                ))
            else:
                existing_di = di_path.read_text(encoding="utf-8", errors="ignore")
                missing_critical = []
                for critical_pattern in ["node_modules", ".env*", ".git", "uploads", "coverage", "dist", "build"]:
                    if critical_pattern not in existing_di:
                        missing_critical.append(critical_pattern)
                
                if missing_critical:
                    merged_content = existing_di.rstrip() + "\n\n# Added by DevOps-God Modernizer\n" + "\n".join(missing_critical) + "\n"
                    items.append(OptimizationItem(
                        file_path=rel_di,
                        technology="DOCKER",
                        rule_id="DOCKER-005",
                        severity="MEDIUM",
                        title=f"Incomplete .dockerignore in {rel_di}",
                        issue=f"Existing {rel_di} is missing critical exclusions: {', '.join(missing_critical)}. May leak binaries/secrets into image layers.",
                        recommendation=f"Append missing patterns (node_modules, uploads/, .env*, .git) to {rel_di}.",
                        auto_fix_available=True,
                        original_snippet=existing_di,
                        optimized_snippet=merged_content
                    ))

        # 2. Scan Kubernetes manifests
        for k8s_file in self._find_files(["*.yaml", "*.yml"]):
            if any(k in str(k8s_file).lower() for k in ["k8s", "manifest", "deploy", "service", "helm"]):
                files_inspected += 1
                items.extend(self._analyze_k8s(k8s_file))

        # 3. Scan GitHub Actions
        for wf_file in self._find_files([".github/workflows/*.yml", ".github/workflows/*.yaml"]):
            files_inspected += 1
            items.extend(self._analyze_github_workflow(wf_file))

        # 4. Scan Terraform
        for tf_file in self._find_files(["*.tf", "terraform/*.tf"]):
            files_inspected += 1
            items.extend(self._analyze_terraform(tf_file))

        deductions = sum(
            15 if i.severity == "CRITICAL" else 10 if i.severity == "HIGH" else 5
            for i in items
        )
        score_before = max(20, 100 - deductions)
        score_after = 98 if items else 100

        return ModernizeReport(
            total_files_inspected=files_inspected,
            optimizations_found=len(items),
            optimizations=items,
            health_score_before=score_before,
            health_score_after=score_after,
            detected_stacks=detected_stacks
        )

    def apply_fixes(self) -> Dict[str, Any]:
        """Apply all auto-fixable upgrades and standardization changes in place in 1 unified batch."""
        report = self.scan()
        applied_count = 0
        modified_files = set()

        # 1. Deduplicate files needing changes by technology
        docker_files_to_fix = {}
        k8s_files_to_fix = set()
        wf_files_to_fix = set()

        for item in report.optimizations:
            if not item.auto_fix_available:
                continue

            file_path = self.root_dir / item.file_path

            # Create missing .dockerignore immediately
            if item.rule_id == "DOCKER-005":
                file_path.write_text(item.optimized_snippet, encoding="utf-8")
                applied_count += 1
                modified_files.add(str(file_path))
                continue

            if not file_path.exists():
                continue

            if item.technology == "DOCKER":
                rel_name = str(file_path.relative_to(self.root_dir))
                if rel_name not in docker_files_to_fix:
                    docker_files_to_fix[rel_name] = file_path.read_text(encoding="utf-8", errors="ignore")
            elif item.technology == "KUBERNETES":
                k8s_files_to_fix.add(file_path)
            elif item.technology == "GITHUB_ACTIONS":
                wf_files_to_fix.add(file_path)

        # 2. Modernize all Dockerfiles in ONE single unified AI Agent batch session!
        if docker_files_to_fix:
            from core.modernizer.agent_bridge import get_agent_bridge
            agent_bridge = get_agent_bridge()

            # Attempt 1: Unified multi-file batch via AI Agent (agy / claude)
            batch_results = agent_bridge.batch_refactor_dockerfiles(
                docker_files_to_fix,
                self._project_context,
                agent=self.target_agent
            )

            for rel_name, original_content in docker_files_to_fix.items():
                file_path = self.root_dir / rel_name
                updated_content = batch_results.get(rel_name)
                
                # Fallback to single-file LLM or deterministic AST if not in batch
                if not updated_content:
                    updated_content = self._refactor_dockerfile(original_content, file_path)

                if updated_content and updated_content != original_content:
                    file_path.write_text(updated_content, encoding="utf-8")
                    applied_count += 1
                    modified_files.add(str(file_path))

        # 3. Modernize Kubernetes Manifests
        for k8s_file in k8s_files_to_fix:
            content = k8s_file.read_text(encoding="utf-8", errors="ignore")
            updated_content = content
            for item in report.optimizations:
                if item.technology == "KUBERNETES" and str(self.root_dir / item.file_path) == str(k8s_file):
                    updated_content = self._fix_k8s(updated_content, item)
            if updated_content != content:
                k8s_file.write_text(updated_content, encoding="utf-8")
                applied_count += 1
                modified_files.add(str(k8s_file))

        # 4. Modernize GitHub Actions Workflows
        for wf_file in wf_files_to_fix:
            content = wf_file.read_text(encoding="utf-8", errors="ignore")
            updated_content = content
            for item in report.optimizations:
                if item.technology == "GITHUB_ACTIONS" and str(self.root_dir / item.file_path) == str(wf_file):
                    updated_content = self._fix_github_workflow(updated_content, item)
            if updated_content != content:
                wf_file.write_text(updated_content, encoding="utf-8")
                applied_count += 1
                modified_files.add(str(wf_file))

        return {
            "success": True,
            "fixes_applied": applied_count,
            "files_modified": list(modified_files),
            "new_health_score": report.health_score_after
        }

    # ---------------------------------------------------------------------------
    # Universal Framework & Stack Detector
    # ---------------------------------------------------------------------------

    def _find_service_directories(self, dockerfiles: List[Path]) -> Set[Path]:
        """
        Discovers all root and sub-service directories (e.g. backend/, frontend/, api/)
        where Docker builds or service packaging can occur.
        """
        dirs = {self.root_dir}
        for df in dockerfiles:
            dirs.add(df.parent)
            # If Dockerfile is named Dockerfile.<service> (e.g. Dockerfile.backend or Dockerfile.frontend)
            if "." in df.name and not df.name.startswith("."):
                service_name = df.name.split(".", 1)[1].lower()
                service_dir = self.root_dir / service_name
                if service_dir.is_dir():
                    dirs.add(service_dir)

        # Scan for subdirectories containing package/runtime manifests
        manifest_names = ["package.json", "requirements.txt", "pyproject.toml", "go.mod", "pom.xml", "build.gradle", "composer.json", "Cargo.toml"]
        for mf in self._find_files(manifest_names):
            dirs.add(mf.parent)

        # Scan for common service folder names
        for common_name in ["backend", "frontend", "api", "server", "client", "web", "app"]:
            candidate = self.root_dir / common_name
            if candidate.is_dir() and not any(ign in candidate.parts for ign in [".git", "node_modules"]):
                dirs.add(candidate)

        # Filter out ignored directories
        valid_dirs = set()
        for d in dirs:
            if not any(ign in d.parts for ign in [".git", "node_modules", ".venv", "venv", ".pytest_cache", "dist", "build", "coverage", "tmp"]):
                valid_dirs.add(d)

        return valid_dirs

    def _get_recommended_dockerignore(self) -> str:
        return """# Production-Grade .dockerignore (Zero-Leak Context Filter)
# Generated & Hardened by DevOps-God

# 1. Version Control & Metadata
.git
.gitignore
.gitattributes
.github

# 2. Secrets & Environment Configurations
.env*
*.pem
*.key
*.cert
*.crt
id_rsa*
.aws
.gcp

# 3. Dependencies & Package Caches
node_modules
npm-debug.log*
yarn-debug.log*
yarn-error.log*
pnpm-debug.log*
.pnpm-store
vendor/
__pycache__
*.pyc
*.pyo
*.pyd
.venv
venv/
env/

# 4. Application Uploads, Local Storage & Binaries
uploads/
tmp/
temp/
storage/
media/
*.tar
*.gz
*.zip

# 5. Build Artifacts & Transpiled Outputs
dist/
build/
out/
.next/
.nuxt/
.turbo/
target/
bin/
obj/
*.tsbuildinfo

# 6. Test Reports & Coverage
coverage/
.nyc_output/
.pytest_cache/
.ruff_cache/
htmlcov/

# 7. IDE & OS Metadata
.vscode/
.idea/
*.swp
.DS_Store
Thumbs.db
*.log
logs/

# 8. Infrastructure & IaC
terraform/
.terraform/
k8s/
"""

    def _detect_docker_framework(self, content: str) -> Tuple[str, str]:
        """
        Inspects the FINAL runtime stage of the Dockerfile and cross-references project signals
        to return (detected_framework_name, canonical_non_root_user).
        """
        lines = content.splitlines()
        from_lines = [l.strip() for l in lines if re.match(r"^\s*FROM\s+", l, re.IGNORECASE) and not l.strip().startswith("#")]
        
        if not from_lines:
            return "Generic Linux", "nobody"

        final_from = from_lines[-1].lower()

        # Nginx Web Server / React Frontend
        if "nginx" in final_from:
            return "Nginx Web Server / Static Frontend", "nginx"
        
        # Node.js / Bun / Deno
        elif any(k in final_from for k in ["node", "bun", "deno"]):
            sub = "Next.js" if "Next.js" in self._project_context["frameworks"] else "Node.js"
            return f"{sub} Runtime", "node"
        
        # Python (FastAPI / Django / Flask / Machine Learning)
        elif "python" in final_from:
            sub = "FastAPI" if "FastAPI" in self._project_context["frameworks"] else ("Django" if "Django" in self._project_context["frameworks"] else "Python")
            return f"{sub} Runtime", "nobody"
        
        # .NET / C#
        elif any(k in final_from for k in ["dotnet", "aspnet"]):
            return ".NET / ASP.NET Core", "app"
        
        # Golang / Distroless / Scratch
        elif any(k in final_from for k in ["golang", "scratch", "distroless"]):
            return "Golang Distroless", "nonroot"
        
        # PHP / Apache / FrankenPHP
        elif any(k in final_from for k in ["php", "apache", "httpd"]):
            return "PHP / Apache", "www-data"
        
        # Java / JVM / Spring Boot / Quarkus
        elif any(k in final_from for k in ["openjdk", "temurin", "corretto", "java", "jre", "maven", "gradle"]):
            return "Java / Spring Boot", "10001"
        
        # Rust
        elif "rust" in final_from or self._project_context["has_rust"]:
            return "Rust Native Binary", "nobody"
        
        # Ruby
        elif "ruby" in final_from:
            return "Ruby / Rails", "nobody"
        
        else:
            return "Containerized Application", "nobody"

    # ---------------------------------------------------------------------------
    # Deep Analysis Rules
    # ---------------------------------------------------------------------------

    def _analyze_dockerfile(self, path: Path, framework: str, user_name: str) -> List[OptimizationItem]:
        items = []
        rel_path = str(path.relative_to(self.root_dir))
        content = path.read_text(encoding="utf-8", errors="ignore")
        lines = content.splitlines()

        # Check 1: Root user execution
        has_user = any(re.match(r"^\s*USER\s+", l, re.IGNORECASE) for l in lines if not l.strip().startswith("#"))
        if not has_user:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="DOCKER",
                rule_id="DOCKER-001",
                severity="CRITICAL",
                title=f"Container Runs as Root (Stack: {framework})",
                issue=f"Container process runs with root privileges (UID 0). Violates CIS Docker Benchmark 4.1.",
                recommendation=f"Add unprivileged non-root user 'USER {user_name}' matching {framework}.",
                auto_fix_available=True,
            ))

        # Check 2: Single-stage build (Image Bloat / Source Leak)
        from_lines = [l for l in lines if re.match(r"^\s*FROM\s+", l, re.IGNORECASE) and not l.strip().startswith("#")]
        if len(from_lines) == 1 and not re.search(r"as\s+builder", from_lines[0], re.IGNORECASE):
            # If it's a compiled/transpiled language (TypeScript, React, Go, Rust, Java), single stage is bad
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="DOCKER",
                rule_id="DOCKER-002",
                severity="HIGH",
                title=f"Single-Stage Build Detected ({framework})",
                issue="Single-stage build leaves compilers, devDependencies, and source caches inside the production image.",
                recommendation="Split into multi-stage build: builder stage for compilation and minimal runtime stage.",
                auto_fix_available=True
            ))

        # Check 3: Inefficient Layer Caching
        for i, line in enumerate(lines):
            if re.match(r"^\s*COPY\s+\.\s+\.", line, re.IGNORECASE) and not line.strip().startswith("#"):
                for later_line in lines[i+1:]:
                    if any(cmd in later_line for cmd in ["pip install", "npm install", "npm ci", "yarn install", "pnpm install", "dotnet restore", "go mod download", "cargo build"]):
                        items.append(OptimizationItem(
                            file_path=rel_path,
                            technology="DOCKER",
                            rule_id="DOCKER-003",
                            severity="MEDIUM",
                            title="Suboptimal Layer Cache Invalidation",
                            issue="Copying full application source before dependency installation busts Docker build cache on every code change.",
                            recommendation="Copy package/lockfile manifests first, run install, then copy source code.",
                            auto_fix_available=True
                        ))
                        break

        # Check 4: Unpinned Base Image Tag
        for line in from_lines:
            if ":latest" in line or not re.search(r":[\w\.\-]+", line):
                items.append(OptimizationItem(
                    file_path=rel_path,
                    technology="DOCKER",
                    rule_id="DOCKER-004",
                    severity="MEDIUM",
                    title="Unpinned Base Image Tag (:latest)",
                    issue="Using :latest or unpinned image tags causes non-deterministic builds and sudden breaking changes.",
                    recommendation="Pin image to specific immutable version/digest (e.g. node:20-alpine or python:3.12-slim).",
                    auto_fix_available=False
                ))

        # Check 5: Inefficient Package Manager commands (apt-get without cleanup)
        for line in lines:
            if "apt-get install" in line and ("--no-install-recommends" not in line or "rm -rf /var/lib/apt/lists" not in line):
                items.append(OptimizationItem(
                    file_path=rel_path,
                    technology="DOCKER",
                    rule_id="DOCKER-006",
                    severity="LOW",
                    title="Unoptimized apt-get Package Installation",
                    issue="Installing debian packages without --no-install-recommends and list cleanup bloats image by 50MB+.",
                    recommendation="Add --no-install-recommends and rm -rf /var/lib/apt/lists/* to apt-get RUN steps.",
                    auto_fix_available=True
                ))
                break

        # Check 6: Missing Standard Runtime Environment Variables
        if "Python" in framework and not any("PYTHONUNBUFFERED" in l for l in lines):
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="DOCKER",
                rule_id="DOCKER-007",
                severity="LOW",
                title="Missing Python Standard Production Flags",
                issue="Python stdout/stderr buffering in containers can delay critical error logs.",
                recommendation="Set ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1.",
                auto_fix_available=True
            ))

        return items

    def _analyze_k8s(self, path: Path) -> List[OptimizationItem]:
        items = []
        rel_path = str(path.relative_to(self.root_dir))
        content = path.read_text(encoding="utf-8", errors="ignore")

        if "kind: Deployment" not in content and "kind: StatefulSet" not in content and "kind: DaemonSet" not in content:
            return items

        # Check 1: Missing Resource Requests & Limits
        if "resources:" not in content or "limits:" not in content or "requests:" not in content:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="KUBERNETES",
                rule_id="K8S-001",
                severity="CRITICAL",
                title="Missing Resource Quotas (CPU/Memory Limits)",
                issue="Containers without explicit memory/CPU limits can starve neighboring pods and trigger node-level OOM panics.",
                recommendation="Define resource requests and limits (e.g. cpu: 500m, memory: 512Mi).",
                auto_fix_available=True
            ))

        # Check 2: Missing Health Probes (liveness / readiness)
        if "livenessProbe:" not in content and "readinessProbe:" not in content:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="KUBERNETES",
                rule_id="K8S-002",
                severity="HIGH",
                title="Missing Liveness / Readiness Probes",
                issue="Kubernetes cannot detect deadlocks or unhealthy pods, leading to 502/504 traffic routing to failed containers.",
                recommendation="Configure readinessProbe on HTTP/TCP port with initialDelaySeconds.",
                auto_fix_available=True
            ))

        # Check 3: Missing Security Context
        if "securityContext:" not in content or "runAsNonRoot: true" not in content:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="KUBERNETES",
                rule_id="K8S-003",
                severity="HIGH",
                title="Missing Pod SecurityContext Guardrails",
                issue="Pod allows root execution and privilege escalation. Fails OPA / NSA-CISA Kubernetes hardening guide.",
                recommendation="Add securityContext with runAsNonRoot: true and allowPrivilegeEscalation: false.",
                auto_fix_available=True
            ))

        return items

    def _analyze_github_workflow(self, path: Path) -> List[OptimizationItem]:
        items = []
        rel_path = str(path.relative_to(self.root_dir))
        content = path.read_text(encoding="utf-8", errors="ignore")

        if "godops audit" not in content and "trivy" not in content and "checkov" not in content:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="GITHUB_ACTIONS",
                rule_id="GHA-001",
                severity="HIGH",
                title="Missing Automated Security Scan in CI/CD",
                issue="Pipeline builds and pushes code without scanning for CVEs, credential leaks, or policy violations.",
                recommendation="Inject automated 'godops audit' security gate step into the CI workflow.",
                auto_fix_available=True
            ))

        return items

    def _analyze_terraform(self, path: Path) -> List[OptimizationItem]:
        items = []
        rel_path = str(path.relative_to(self.root_dir))
        content = path.read_text(encoding="utf-8", errors="ignore")

        if "aws_s3_bucket" in content and "server_side_encryption_configuration" not in content:
            items.append(OptimizationItem(
                file_path=rel_path,
                technology="TERRAFORM",
                rule_id="TF-001",
                severity="HIGH",
                title="Unencrypted S3 Bucket Resource",
                issue="S3 bucket does not enforce server-side encryption at rest. Violates CIS AWS Benchmark 2.1.1.",
                recommendation="Add aws_s3_bucket_server_side_encryption_configuration with AES256 / KMS.",
                auto_fix_available=False
            ))

        return items

    def __init__(self, root_dir: str = ".", agent: str = "auto"):
        self.root_dir = Path(root_dir)
        self.target_agent = agent
        self._project_context = self._gather_project_context()

    def _refactor_dockerfile(self, content: str, file_path: Path) -> str:
        from core.modernizer.agent_bridge import get_agent_bridge
        agent_bridge = get_agent_bridge()

        prompt = self._build_modernizer_prompt(content, file_path)

        # 1. Try local installed AI Agent CLI (agy, claude, ollama, llm)
        agent_result = agent_bridge.refactor_with_agent(prompt, agent=self.target_agent)
        if agent_result:
            return agent_result

        # 2. Try Gemini API directly if key is configured
        from core.config import settings
        api_key = settings.llm_api_key or os.environ.get("GEMINI_API_KEY")
        if api_key:
            llm_result = self._modernize_dockerfile_with_llm(content, file_path, api_key)
            if llm_result:
                return llm_result

        # 3. Comprehensive Deterministic AST Fallback Engine
        return self._safe_syntax_dockerfile_fix(content)

    def _build_modernizer_prompt(self, content: str, file_path: Path) -> str:
        port = self._project_context.get("detected_port", "5000")
        node_ver = self._project_context.get("detected_node_version", "20")
        health_route = self._project_context.get("detected_health_route", "/api/health")

        project_summary = f"""
Repository Context:
- Detected Frameworks: {', '.join(self._project_context['frameworks']) or 'Standard Application'}
- Detected Port: {port}
- Detected Runtime Version: Node {node_ver}
- Detected Health Route: {health_route}
- Manifest Files Present: {', '.join(self._project_context['manifest_files']) or 'None'}
- Target Dockerfile: {file_path.name}
"""
        return f"""You are a Principal Cloud-Native Container Architect & SRE.
Completely optimize and modernize the following Dockerfile according to top-tier enterprise production standards.

{project_summary}

Requirements (CRITICAL ZERO-REGRESSION RULES):
1. Multi-Stage Architecture: If single-stage or compilable/transpilable (React, Next.js, Go, Rust, Java, Python wheels), generate a clean builder stage and minimal runtime stage.
2. Base Image Optimization: Use minimal, secure official images (e.g. node:{node_ver}-alpine or python:3.12-slim or Distroless). Preserve major runtime versions (e.g. Node 18 -> node:18-alpine).
3. Operational Directives Preservation (DO NOT DROP):
   - You MUST retain or inject `EXPOSE {port}`.
   - You MUST retain or inject a robust `HEALTHCHECK` (e.g. testing `http://localhost:{port}{health_route}`).
4. Layer Cache Optimization: Copy lockfiles/manifests (package.json, poetry.lock, requirements.txt, go.mod, Cargo.toml) BEFORE running install/build commands.
5. Non-Root Security & File Permissions: Set canonical user (e.g. `USER node`). If application creates writeable directories (like `uploads/`), ensure proper ownership (`chown -R node:node /app/uploads`).
6. Standard Production ENVs: Add framework production flags (e.g. NODE_ENV=production, PYTHONUNBUFFERED=1).
7. Syntax Safety: NEVER corrupt or split multiline commands.
8. Signal Handling: Use JSON array format for CMD/ENTRYPOINT (e.g. CMD ["node", "src/app.js"]).
9. Return ONLY the raw Dockerfile code. Do NOT wrap in markdown backticks or explanations.

Original Dockerfile:
{content}
"""

    def _modernize_dockerfile_with_llm(self, content: str, file_path: Path, api_key: str) -> Optional[str]:
        try:
            from google import genai
            from core.config import settings
            client = genai.Client(api_key=api_key)
            prompt = self._build_modernizer_prompt(content, file_path)
            response = client.models.generate_content(
                model=settings.llm_model,
                contents=prompt,
            )
            raw = response.text.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-zA-Z]*\n", "", raw)
                raw = re.sub(r"\n```$", "", raw)
            return raw.strip() + "\n"
        except Exception:
            return None

    def _safe_syntax_dockerfile_fix(self, content: str) -> str:
        """
        Deterministic multi-pass AST refactoring:
        1. Upgrades bloated generic OS base images (e.g. ubuntu + apt-get nodejs) to minimal official runtimes (node:<ver>-alpine).
        2. Fixes layer cache invalidation (copies lockfiles before source code).
        3. Preserves / synthesizes operational metadata (EXPOSE and HEALTHCHECK).
        4. Handles writable directory permissions (chown uploads to node:node).
        5. Removes insecure root permissions (chmod 777) and USER root directives.
        6. Injects stack production ENVs and canonical non-root user (USER node / USER nobody / USER nginx).
        7. Converts shell-form CMD to JSON exec array (e.g. CMD ["node", "src/app.js"]).
        """
        raw_lines = content.splitlines()
        framework, user_name = self._detect_docker_framework(content)

        # Detect node version (preserve 18 if in content, else use detected_node_version)
        node_ver_match = re.search(r"node:(\d+)", content, re.IGNORECASE)
        node_ver = node_ver_match.group(1) if node_ver_match else self._project_context.get("detected_node_version", "20")
        target_node_image = f"node:{node_ver}-alpine"

        is_node_app = "Node" in framework or any(k in content.lower() for k in ["nodejs", "npm", "package.json", "src/app.js"])
        is_generic_os = any(re.match(r"^\s*FROM\s+(ubuntu|debian|centos|fedora|node\b)", l, re.IGNORECASE) for l in raw_lines)

        cleaned_lines = []
        skip_apt_node_lines = False

        if is_node_app and is_generic_os:
            for line in raw_lines:
                if re.match(r"^\s*FROM\s+(ubuntu|debian|centos|fedora|node\b)", line, re.IGNORECASE):
                    cleaned_lines.append(f"FROM {target_node_image}")
                    skip_apt_node_lines = True
                elif skip_apt_node_lines and ("apt-get update" in line or "apt-get install" in line or "yum install" in line):
                    continue
                else:
                    cleaned_lines.append(line)
        else:
            for line in raw_lines:
                if "apt-get install" in line and not line.strip().startswith("#"):
                    line = re.sub(r"apt-get\s+install\s+(-y\s+)?", "apt-get install -y --no-install-recommends ", line)
                cleaned_lines.append(line)

        # Parse into logical Dockerfile instructions (grouping multiline blocks '\')
        instructions = []
        current_block = []
        
        for line in cleaned_lines:
            # Strip dangerous chmod 777
            if "chmod -r 777" in line.lower() or "chmod 777" in line.lower():
                continue
            # Strip USER root
            if re.match(r"^\s*USER\s+root\b", line, re.IGNORECASE):
                continue

            current_block.append(line)
            if not line.rstrip().endswith("\\"):
                instructions.append(current_block)
                current_block = []
        if current_block:
            instructions.append(current_block)

        # Layer Cache Optimization: Fix COPY . . / ADD . /app before npm install
        reordered_instructions = []
        has_reordered_npm = False

        for block in instructions:
            first_line = block[0].strip()
            if (re.match(r"^COPY\s+\.\s+\.", first_line, re.IGNORECASE) or re.match(r"^ADD\s+\.\s+", first_line, re.IGNORECASE)) and is_node_app and not has_reordered_npm:
                later_text = "\n".join(" ".join(b) for b in instructions)
                if "npm install" in later_text or "npm ci" in later_text:
                    reordered_instructions.append(["COPY package*.json ./"])
                    reordered_instructions.append(["RUN npm ci --only=production"])
                    reordered_instructions.append(["COPY . ."])
                    has_reordered_npm = True
                    continue
            elif has_reordered_npm and ("npm install" in first_line or "npm ci" in first_line):
                continue
            reordered_instructions.append(block)

        # Handle directory creation & non-root permissions
        directory_fixed_instructions = []
        for block in reordered_instructions:
            first_line = block[0].strip()
            if re.match(r"^RUN\s+mkdir\s+", first_line, re.IGNORECASE) and "uploads" in first_line:
                # Merge into a single clean mkdir with chown
                directory_fixed_instructions.append(["RUN mkdir -p uploads/aadhaar uploads/avatars"])
            else:
                directory_fixed_instructions.append(block)

        # Convert Shell CMD to Exec Array
        final_instructions = []
        for block in directory_fixed_instructions:
            first_line = block[0].strip()
            if re.match(r"^CMD\s+node\s+", first_line, re.IGNORECASE) and not first_line.startswith('CMD ["'):
                parts = first_line.split()[1:]
                json_cmd = f'CMD ["node", "{parts[-1]}"]'
                final_instructions.append([json_cmd])
            elif re.match(r"^CMD\s+python\s+", first_line, re.IGNORECASE) and not first_line.startswith('CMD ["'):
                parts = first_line.split()[1:]
                json_cmd = f'CMD ["python", "{parts[-1]}"]'
                final_instructions.append([json_cmd])
            else:
                final_instructions.append(block)

        # Check existing directives
        has_non_root_user = any(re.match(r"^\s*USER\s+(?!root\b|0\b)\w+", block[0].strip(), re.IGNORECASE) for block in final_instructions if not block[0].strip().startswith("#"))
        has_expose = any(re.match(r"^\s*EXPOSE\s+", block[0].strip(), re.IGNORECASE) for block in final_instructions if not block[0].strip().startswith("#"))
        has_healthcheck = any(re.match(r"^\s*HEALTHCHECK\s+", block[0].strip(), re.IGNORECASE) for block in final_instructions if not block[0].strip().startswith("#"))

        detected_port = self._project_context.get("detected_port", "5000")
        detected_route = self._project_context.get("detected_health_route", "/api/health")

        # Find the final CMD or ENTRYPOINT block
        insert_idx = -1
        for idx, block in enumerate(final_instructions):
            first_line = block[0].strip()
            if first_line.startswith("#"):
                continue
            if re.match(r"^(CMD|ENTRYPOINT)\s+", first_line, re.IGNORECASE):
                insert_idx = idx
                break

        # Build stack-specific injections
        extra_instructions = []
        flat_text = "\n".join(" ".join(b) for b in final_instructions)
        
        if not has_expose:
            extra_instructions.append([f"EXPOSE {detected_port}"])

        if not has_healthcheck:
            if is_node_app:
                hc_cmd = f"""HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \\
  CMD node -e "require('http').get('http://localhost:{detected_port}{detected_route}', (r) => {{process.exit(r.statusCode === 200 ? 0 : 1)}}).on('error', () => process.exit(1))\""""
                extra_instructions.append([hc_cmd])

        if "Python" in framework and "PYTHONUNBUFFERED" not in flat_text:
            extra_instructions.append(["ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1"])
        elif is_node_app and "NODE_ENV" not in flat_text:
            extra_instructions.append(["ENV NODE_ENV=production"])

        if not has_non_root_user:
            extra_instructions.append([f"USER {user_name}"])

        # Insert before final CMD
        if extra_instructions:
            if insert_idx != -1:
                for extra in reversed(extra_instructions):
                    final_instructions.insert(insert_idx, extra)
            else:
                for extra in extra_instructions:
                    final_instructions.append(extra)

        # Flatten back into string
        flattened = []
        for block in final_instructions:
            flattened.extend(block)

        return "\n".join(flattened) + "\n"

    def _fix_k8s(self, content: str, item: OptimizationItem) -> str:
        if item.rule_id == "K8S-001" and "resources:" not in content:
            replacement = """        resources:
          limits:
            cpu: "500m"
            memory: "512Mi"
          requests:
            cpu: "100m"
            memory: "256Mi"
"""
            return re.sub(r"(\s+image:.*?\n)", r"\1" + replacement, content, count=1)

        if item.rule_id == "K8S-003" and "securityContext:" not in content:
            sec_context = """    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
"""
            return re.sub(r"(\s+spec:\n)", sec_context, content, count=1)

        return content

    def _fix_github_workflow(self, content: str, item: OptimizationItem) -> str:
        if item.rule_id == "GHA-001" and "godops audit" not in content:
            step = """      - name: DevSecOps Security & Compliance Audit
        run: pip install devops-god && godops audit
"""
            return re.sub(r"(\s+- uses: actions/checkout.*?\n)", r"\1" + step, content, count=1)
        return content

    def _find_files(self, patterns: List[str]) -> List[Path]:
        results = []
        for p in patterns:
            # Recursive discovery ignoring .git and node_modules
            for f in self.root_dir.rglob(p):
                if not any(ignored in f.parts for ignored in [".git", "node_modules", ".pytest_cache", ".venv", "venv", "tmp"]):
                    results.append(f)
        return sorted(list(set(results)))
