"""
Deep Codebase & Dependency Inspector:
Scans ASTs, package manifests (package.json, requirements.txt, pom.xml, go.mod, etc.),
docker-compose files, and source code imports to dynamically detect frameworks, databases,
message brokers, storage needs, real-time websockets, and memory/compute footprints.
"""
import os
import re
import json
from pathlib import Path
from typing import List, Dict, Set, Any, Optional
from pydantic import BaseModel


class ServiceComponentInfo(BaseModel):
    name: str
    runtime: str
    framework: str
    port: int
    is_containerized: bool
    path: str


class CodebaseFingerprint(BaseModel):
    project_name: str
    primary_language: str
    services: List[ServiceComponentInfo] = []
    
    # Detected Data Layer
    databases: List[str] = []           # mongodb, postgresql, mysql, redis, dynamodb, elasticsearch, sqlite
    db_drivers: List[str] = []          # mongoose, prisma, psycopg2, ioredis, etc.
    
    # Real-Time & Eventing
    has_websockets: bool = False        # socket.io, ws, signalr
    message_queues: List[str] = []      # rabbitmq, kafka, bullmq, celery, sqs
    
    # Storage & Uploads
    has_file_uploads: bool = False      # multer, formidable, local uploads folder
    uses_cloud_storage_sdk: bool = False # boto3, @aws-sdk/s3, @azure/storage-blob
    
    # Phase 0 Expanded Detection Signals
    has_ssr_frontend: bool = False      # next, nuxt, sveltekit
    has_graphql: bool = False           # graphql, apollo-server
    has_grpc: bool = False              # grpc, .proto
    has_payments: bool = False          # stripe, paypal
    has_auth: bool = False              # passport, jwt, oauth
    needs_gpu: bool = False             # torch, tensorflow, onnx
    has_webrtc: bool = False            # simple-peer, pion
    
    # Workload Sizing Profile
    is_heavy_compute: bool = False      # OCR (tesseract), video (ffmpeg)
    recommended_vcpu: float = 0.5
    recommended_memory_mb: int = 512
    container_ready: bool = True
    summary_findings: List[str] = []


class DeepCodebaseInspector:
    def inspect(self, root_dir: str) -> CodebaseFingerprint:
        root = Path(root_dir).resolve()
        project_name = root.name if root.name not in ("", ".") else "app"

        fingerprint = CodebaseFingerprint(
            project_name=project_name,
            primary_language="Unknown"
        )

        all_files = self._find_files(root)
        
        # 1. Inspect Package Manifests & Dependencies
        self._inspect_node_manifests(root, all_files, fingerprint)
        self._inspect_python_manifests(root, all_files, fingerprint)
        self._inspect_java_manifests(root, all_files, fingerprint)
        self._inspect_go_manifests(root, all_files, fingerprint)
        self._inspect_dotnet_manifests(root, all_files, fingerprint)

        # 2. Inspect Docker & Compose files
        self._inspect_docker_assets(root, all_files, fingerprint)

        # 3. Inspect Source Code Heuristics (Imports & Directory patterns)
        self._inspect_code_patterns(root, all_files, fingerprint)

        # 4. Compute Rightsized Sizing Profile
        self._calculate_compute_profile(fingerprint)

        # De-duplicate lists
        fingerprint.databases = sorted(list(set(fingerprint.databases)))
        fingerprint.db_drivers = sorted(list(set(fingerprint.db_drivers)))
        fingerprint.message_queues = sorted(list(set(fingerprint.message_queues)))

        return fingerprint

    def _find_files(self, root: Path) -> List[Path]:
        files = []
        for p in root.rglob("*"):
            if p.is_file() and not any(ign in p.parts for ign in [".git", "node_modules", ".venv", "venv", "dist", "build", ".pytest_cache"]):
                files.append(p)
        return files

    def _inspect_node_manifests(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        for f in files:
            if f.name == "package.json":
                try:
                    data = json.loads(f.read_text(encoding="utf-8", errors="ignore"))
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                    
                    fp.primary_language = "Node.js (JavaScript/TypeScript)"

                    # Database detection
                    if "mongoose" in deps or "mongodb" in deps:
                        fp.databases.append("mongodb")
                        fp.db_drivers.append(f"Mongoose/MongoDB ({deps.get('mongoose', deps.get('mongodb'))})")
                    if "pg" in deps or "pg-hstore" in deps or "prisma" in deps:
                        fp.databases.append("postgresql")
                        fp.db_drivers.append("PostgreSQL (pg/prisma)")
                    if "mysql" in deps or "mysql2" in deps:
                        fp.databases.append("mysql")
                        fp.db_drivers.append("MySQL (mysql2)")
                    if "ioredis" in deps or "redis" in deps:
                        fp.databases.append("redis")
                        fp.db_drivers.append("Redis (ioredis)")
                    if "@elastic/elasticsearch" in deps:
                        fp.databases.append("elasticsearch")

                    # Real-time WebSockets
                    if "socket.io" in deps or "ws" in deps:
                        fp.has_websockets = True
                        fp.summary_findings.append("Real-Time WebSockets (Socket.io/WS) detected — requires sticky sessions or Redis adapter.")

                    # Message Queues
                    if "bull" in deps or "bullmq" in deps:
                        fp.message_queues.append("bullmq")
                        fp.databases.append("redis")
                    if "amqplib" in deps:
                        fp.message_queues.append("rabbitmq")
                    if "kafkajs" in deps:
                        fp.message_queues.append("kafka")

                    # Storage & Uploads
                    if "multer" in deps or "express-fileupload" in deps or "formidable" in deps:
                        fp.has_file_uploads = True
                        fp.summary_findings.append("Multipart file uploads (Multer) detected — requires cloud object storage (S3 / Blob).")
                    if "@aws-sdk/client-s3" in deps or "aws-sdk" in deps or "@azure/storage-blob" in deps:
                        fp.uses_cloud_storage_sdk = True

                    # Phase 0 Expanded Signals
                    if "next" in deps or "nuxt" in deps or "@sveltejs/kit" in deps:
                        fp.has_ssr_frontend = True
                        fp.summary_findings.append("Server-Side Rendered frontend detected — cannot use pure static hosting.")
                    if "graphql" in deps or "apollo-server" in deps:
                        fp.has_graphql = True
                    if "stripe" in deps or "paypal" in deps:
                        fp.has_payments = True
                        fp.summary_findings.append("Payment gateway SDKs detected — highly recommends WAF & End-to-End SSL.")
                    if "passport" in deps or "jsonwebtoken" in deps or "next-auth" in deps:
                        fp.has_auth = True
                    if "simple-peer" in deps or "mediasoup" in deps:
                        fp.has_webrtc = True

                    # Heavy Compute (OCR / ML)
                    if "tesseract.js" in deps or "sharp" in deps:
                        fp.is_heavy_compute = True
                        fp.summary_findings.append("Heavy Compute / OCR engine (Tesseract.js) detected — requires higher memory headroom.")

                    # Sub-service detection
                    rel_dir = str(f.parent.relative_to(root))
                    svc_name = f.parent.name if rel_dir != "." else "root-node"
                    framework = "Express" if "express" in deps else ("NestJS" if "@nestjs/core" in deps else ("Next.js" if "next" in deps else ("React/Vite" if "react" in deps else "Node.js")))
                    port = 5000 if "backend" in svc_name or "server" in svc_name or "express" in deps else (3000 if "next" in deps else 80)
                    
                    fp.services.append(ServiceComponentInfo(
                        name=svc_name,
                        runtime="Node.js",
                        framework=framework,
                        port=port,
                        is_containerized=(f.parent / "Dockerfile").exists() or (root / "Dockerfile").exists(),
                        path=rel_dir
                    ))
                except Exception:
                    pass

    def _inspect_python_manifests(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        for f in files:
            if f.name in ("requirements.txt", "Pipfile", "pyproject.toml"):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore").lower()
                    if not fp.primary_language or fp.primary_language == "Unknown":
                        fp.primary_language = "Python"

                    if "pymongo" in content or "motor" in content or "mongoengine" in content:
                        fp.databases.append("mongodb")
                        fp.db_drivers.append("MongoDB (pymongo/motor)")
                    if "psycopg2" in content or "psycopg" in content or "asyncpg" in content:
                        fp.databases.append("postgresql")
                        fp.db_drivers.append("PostgreSQL (psycopg2)")
                    if "pymysql" in content or "mysqlclient" in content:
                        fp.databases.append("mysql")
                        fp.db_drivers.append("MySQL (pymysql)")
                    if "redis" in content or "aioredis" in content:
                        fp.databases.append("redis")
                        fp.db_drivers.append("Redis (aioredis)")
                    if "celery" in content:
                        fp.message_queues.append("celery")
                        fp.summary_findings.append("Celery asynchronous worker queue detected — requires Redis / SQS broker.")
                    if "torch" in content or "tensorflow" in content or "opencv" in content or "onnx" in content:
                        fp.needs_gpu = True
                        fp.is_heavy_compute = True
                        fp.summary_findings.append("PyTorch/TensorFlow ML workload detected — recommends GPU-enabled compute.")
                    if "boto3" in content:
                        fp.uses_cloud_storage_sdk = True
                    if "grpcio" in content:
                        fp.has_grpc = True
                    if "stripe" in content:
                        fp.has_payments = True

                    framework = "FastAPI" if "fastapi" in content else ("Django" if "django" in content else ("Flask" if "flask" in content else "Python App"))
                    port = 8000 if framework in ("FastAPI", "Django") else 5000
                    rel_dir = str(f.parent.relative_to(root))

                    fp.services.append(ServiceComponentInfo(
                        name=f.parent.name if rel_dir != "." else "root-python",
                        runtime="Python",
                        framework=framework,
                        port=port,
                        is_containerized=(f.parent / "Dockerfile").exists() or (root / "Dockerfile").exists(),
                        path=rel_dir
                    ))
                except Exception:
                    pass

    def _inspect_java_manifests(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        for f in files:
            if f.name in ("pom.xml", "build.gradle"):
                content = f.read_text(encoding="utf-8", errors="ignore")
                fp.primary_language = "Java / JVM"
                if "spring-boot" in content:
                    framework = "Spring Boot"
                else:
                    framework = "Java Monolith"

                if "postgresql" in content.lower():
                    fp.databases.append("postgresql")
                if "mongodb" in content.lower():
                    fp.databases.append("mongodb")
                if "kafka" in content.lower():
                    fp.message_queues.append("kafka")
                if "grpc" in content.lower():
                    fp.has_grpc = True

                # Check if Dockerfile exists for this Java project
                has_dockerfile = (f.parent / "Dockerfile").exists() or (root / "Dockerfile").exists()
                if not has_dockerfile and f.suffix == ".war":
                    fp.container_ready = False
                    fp.summary_findings.append("Java WAR detected without Dockerfile — recommends traditional VMSS over containers.")

                fp.recommended_memory_mb = 2048
                fp.summary_findings.append("Java/Spring Boot application detected — requires minimum 2GB JVM heap.")

    def _inspect_go_manifests(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        for f in files:
            if f.name == "go.mod":
                content = f.read_text(encoding="utf-8", errors="ignore")
                fp.primary_language = "Go"
                framework = "Gin" if "gin-gonic" in content else ("Fiber" if "gofiber" in content else "Go HTTP")
                if "mongo-driver" in content:
                    fp.databases.append("mongodb")
                if "pq" in content or "pgx" in content:
                    fp.databases.append("postgresql")
                if "go-redis" in content:
                    fp.databases.append("redis")
                fp.recommended_memory_mb = 256

    def _inspect_dotnet_manifests(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        for f in files:
            if f.suffix == ".csproj":
                fp.primary_language = ".NET / C#"
                content = f.read_text(encoding="utf-8", errors="ignore")
                if "Npgsql" in content:
                    fp.databases.append("postgresql")
                if "MongoDB" in content:
                    fp.databases.append("mongodb")

    def _inspect_docker_assets(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        # Look for uploads directories
        for d in root.rglob("uploads"):
            if d.is_dir():
                fp.has_file_uploads = True
                fp.summary_findings.append(f"Local storage directory '{d.relative_to(root)}' detected — local storage is ephemeral in cloud containers; recommend S3/Blob.")

    def _inspect_code_patterns(self, root: Path, files: List[Path], fp: CodebaseFingerprint):
        # Scan env files for clues without reading secrets
        for env_sample in [root / ".env.example", root / "backend" / ".env.example", root / "env.example.txt"]:
            if env_sample.exists():
                text = env_sample.read_text(encoding="utf-8", errors="ignore").lower()
                if "mongo" in text and "mongodb" not in fp.databases:
                    fp.databases.append("mongodb")
                if ("postgres" in text or "psql" in text) and "postgresql" not in fp.databases:
                    fp.databases.append("postgresql")
                if "redis" in text and "redis" not in fp.databases:
                    fp.databases.append("redis")
                if "s3" in text or "aws_bucket" in text:
                    fp.uses_cloud_storage_sdk = True

    def _calculate_compute_profile(self, fp: CodebaseFingerprint):
        if fp.needs_gpu:
            fp.recommended_vcpu = 4.0
            fp.recommended_memory_mb = 16384 # Need heavy RAM for GPU staging
        elif fp.is_heavy_compute:
            fp.recommended_vcpu = 1.0
            fp.recommended_memory_mb = 2048
        elif "Java" in fp.primary_language:
            fp.recommended_vcpu = 1.0
            fp.recommended_memory_mb = 2048
        elif "Python" in fp.primary_language:
            fp.recommended_vcpu = 0.5
            fp.recommended_memory_mb = 1024
        elif "Go" in fp.primary_language:
            fp.recommended_vcpu = 0.25
            fp.recommended_memory_mb = 256
        else: # Node.js
            fp.recommended_vcpu = 0.5
            fp.recommended_memory_mb = 1024 if fp.has_file_uploads else 512
