"""
Docker Runner: Real container build, run, health-check, and teardown
against the local Docker Desktop daemon.
"""
import shutil
import subprocess
import socket
import time
from pathlib import Path
from typing import Optional
from pydantic import BaseModel

from core.utils.logger import audit_logger


class ContainerInfo(BaseModel):
    image_name: str
    container_id: str
    host_port: int
    status: str           # "running" | "healthy" | "stopped" | "error"
    url: str
    build_duration_s: float
    error: str = ""


class DockerRunner:
    """Wraps the local Docker CLI to build/run/teardown project containers."""

    def __init__(self):
        self._check_docker()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_and_run(
        self,
        project_dir: Path,
        image_name: str,
        host_port: int = 0,
    ) -> ContainerInfo:
        """Build the Dockerfile in project_dir, run it, and return live info."""
        host_port = host_port or self._free_port()
        audit_logger.info(f"[DockerRunner] Building image '{image_name}' from {project_dir}")

        # --- Build ---
        t0 = time.monotonic()
        ok, err = self._docker(
            ["build", "-t", image_name, "."],
            cwd=str(project_dir),
        )
        if not ok:
            audit_logger.error(f"[DockerRunner] Build failed: {err}")
            return ContainerInfo(
                image_name=image_name,
                container_id="",
                host_port=host_port,
                status="error",
                url="",
                build_duration_s=0.0,
                error=err,
            )
        build_s = round(time.monotonic() - t0, 2)
        audit_logger.info(f"[DockerRunner] Build succeeded in {build_s}s")

        # --- Run ---
        ok, out = self._docker(
            [
                "run", "-d",
                "--name", image_name,
                "-p", f"{host_port}:8080",
                image_name,
            ]
        )
        if not ok:
            # Container name might already exist — try removing stale one
            self._docker(["rm", "-f", image_name])
            ok, out = self._docker(
                ["run", "-d", "--name", image_name, "-p", f"{host_port}:8080", image_name]
            )
        if not ok:
            return ContainerInfo(
                image_name=image_name,
                container_id="",
                host_port=host_port,
                status="error",
                url="",
                build_duration_s=build_s,
                error=out,
            )

        container_id = out.strip()[:12]
        url = f"http://localhost:{host_port}"
        audit_logger.info(f"[DockerRunner] Container {container_id} started → {url}")

        # --- Health-check: wait up to 15 s ---
        status = self._wait_healthy(host_port, timeout=15)
        return ContainerInfo(
            image_name=image_name,
            container_id=container_id,
            host_port=host_port,
            status=status,
            url=url,
            build_duration_s=build_s,
        )

    def stop(self, image_name: str) -> bool:
        ok, _ = self._docker(["rm", "-f", image_name])
        audit_logger.info(f"[DockerRunner] Stopped/removed container '{image_name}'")
        return ok

    def list_running(self) -> list[dict]:
        ok, out = self._docker(
            ["ps", "--format", "{{.Names}}\t{{.Status}}\t{{.Ports}}"]
        )
        if not ok or not out.strip():
            return []
        rows = []
        for line in out.strip().splitlines():
            parts = line.split("\t")
            rows.append({
                "name": parts[0] if len(parts) > 0 else "",
                "status": parts[1] if len(parts) > 1 else "",
                "ports": parts[2] if len(parts) > 2 else "",
            })
        return rows

    def image_exists(self, image_name: str) -> bool:
        ok, out = self._docker(["images", "-q", image_name])
        return ok and bool(out.strip())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _check_docker(self):
        if not shutil.which("docker"):
            raise EnvironmentError(
                "Docker not found in PATH. Install Docker Desktop and ensure it is running."
            )

    def _docker(self, args: list[str], cwd: Optional[str] = None):
        try:
            result = subprocess.run(
                ["docker"] + args,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=120,
            )
            if result.returncode == 0:
                return True, result.stdout
            return False, (result.stderr or result.stdout).strip()
        except subprocess.TimeoutExpired:
            return False, "Docker command timed out"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _free_port() -> int:
        with socket.socket() as s:
            s.bind(("", 0))
            return s.getsockname()[1]

    @staticmethod
    def _wait_healthy(port: int, timeout: int = 15) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1):
                    return "healthy"
            except OSError:
                time.sleep(0.5)
        return "running"   # Container started but not serving HTTP yet — that's OK
