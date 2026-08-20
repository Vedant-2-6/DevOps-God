"""
AI Agent CLI Bridge for DevOps-God:
Orchestrates local AI coding agents (agy, claude, ollama, llm) to perform
deep semantic DevOps modernization and refactoring with zero manual API keys.
Supports batch multi-file modernization in a single unified session.
"""
import shutil
import subprocess
import os
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any


class AIAgentBridge:
    def __init__(self):
        self.available_agents = self.detect_agents()

    def detect_agents(self) -> List[str]:
        """Detects which AI agent CLIs are installed and accessible on the host machine."""
        agents = []
        if shutil.which("agy") or os.path.exists(os.path.expanduser(r"~\AppData\Local\agy\bin\agy.exe")):
            agents.append("agy")
        if shutil.which("claude") or os.path.exists(os.path.expanduser(r"~\.npm-global\claude.ps1")):
            agents.append("claude")
        if shutil.which("ollama"):
            agents.append("ollama")
        if shutil.which("llm"):
            agents.append("llm")
        return agents

    def batch_refactor_dockerfiles(
        self,
        files_map: Dict[str, str],
        project_context: Dict[str, Any],
        agent: str = "auto"
    ) -> Dict[str, str]:
        """
        Modernizes multiple Dockerfiles across the project in ONE single AI agent session.
        Returns a dictionary mapping relative_file_path -> modernized_content.
        """
        if not files_map or agent == "none" or not self.available_agents:
            return {}

        # If only 1 file, standard refactor
        if len(files_map) == 1:
            file_name, content = next(iter(files_map.items()))
            prompt = self._build_single_file_prompt(file_name, content, project_context)
            res = self.refactor_with_agent(prompt, agent=agent)
            if res:
                return {file_name: res}
            return {}

        # Multi-file batch prompt
        prompt = self._build_batch_prompt(files_map, project_context)
        raw_output = self.refactor_with_agent(prompt, agent=agent)
        if not raw_output:
            return {}

        return self._parse_batch_output(raw_output, list(files_map.keys()))

    def refactor_with_agent(self, prompt: str, agent: str = "auto") -> Optional[str]:
        """
        Pipes the optimization prompt to an installed AI Agent CLI and extracts the refactored code.
        """
        target_agent = agent
        if target_agent == "auto":
            if "agy" in self.available_agents:
                target_agent = "agy"
            elif "claude" in self.available_agents:
                target_agent = "claude"
            elif "ollama" in self.available_agents:
                target_agent = "ollama"
            elif "llm" in self.available_agents:
                target_agent = "llm"
            else:
                return None

        if target_agent == "agy":
            return self._run_agy(prompt)
        elif target_agent == "claude":
            return self._run_claude(prompt)
        elif target_agent == "ollama":
            return self._run_ollama(prompt)
        elif target_agent == "llm":
            return self._run_llm(prompt)

        return None

    def _build_batch_prompt(self, files_map: Dict[str, str], project_context: Dict[str, Any]) -> str:
        port = project_context.get("detected_port", "5000")
        node_ver = project_context.get("detected_node_version", "20")
        health_route = project_context.get("detected_health_route", "/api/health")

        files_section = ""
        for name, content in files_map.items():
            files_section += f"\n--- FILE: {name} ---\n{content}\n"

        return f"""You are a Principal Cloud-Native Container Architect & SRE.
Completely optimize and modernize all {len(files_map)} Dockerfiles in this project in ONE unified pass.

Repository Context:
- Detected Frameworks: {', '.join(project_context.get('frameworks', [])) or 'Standard Multi-Service App'}
- Detected Port: {port}
- Detected Runtime Version: Node {node_ver}
- Detected Health Route: {health_route}
- Manifest Files Present: {', '.join(project_context.get('manifest_files', [])) or 'None'}

Requirements (CRITICAL ZERO-REGRESSION RULES):
1. Multi-Stage Architecture: If single-stage or compilable (React, Next.js, Go, Rust, Java), generate clean builder stage and minimal runtime stage.
2. Base Image Optimization: Use minimal official images (Alpine, Debian Slim, or Distroless). Preserve exact major runtime versions (e.g. Node 18 -> node:18-alpine, Node 20 -> node:20-alpine) so application dependencies are never broken.
3. Operational Directives Preservation (DO NOT DROP):
   - You MUST retain or inject `EXPOSE {port}`.
   - You MUST retain or inject a robust `HEALTHCHECK` (e.g. testing `http://localhost:{port}{health_route}`).
4. Layer Cache Optimization: Copy package/lockfiles before running install commands.
5. Non-Root Security & File Permissions: Detect the exact runtime in the final stage (Nginx -> USER nginx, Node -> USER node, Dotnet -> USER app, PHP -> USER www-data, Python -> USER nobody, Java -> USER 10001, Go -> USER nonroot). If application creates directories (e.g. uploads), ensure proper ownership.
6. Standard Production ENVs: Add framework production flags (e.g. NODE_ENV=production, PYTHONUNBUFFERED=1).
7. Syntax Safety: NEVER corrupt or split multiline commands.
8. Signal Handling: Use JSON array format for CMD/ENTRYPOINT (e.g. CMD ["node", "src/app.js"]).

--- INPUT DOCKERFILES ---
{files_section}

--- OUTPUT FORMAT REQUIREMENTS ---
For each file, output its modernized code wrapped inside exact delimiter tags:
<<<FILE: <filename>>>>
[modernized code]
<<<END_FILE>>>

Output ONLY the tagged blocks. Do not add conversational text or markdown codeblocks outside the tags.
"""

    def _build_single_file_prompt(self, file_name: str, content: str, project_context: Dict[str, Any]) -> str:
        port = project_context.get("detected_port", "5000")
        node_ver = project_context.get("detected_node_version", "20")
        health_route = project_context.get("detected_health_route", "/api/health")

        return f"""You are a Principal Cloud-Native Container Architect & SRE.
Completely optimize and modernize the following Dockerfile according to top-tier enterprise production standards.

Repository Context:
- Detected Frameworks: {', '.join(project_context.get('frameworks', [])) or 'Standard Application'}
- Detected Port: {port}
- Detected Runtime Version: Node {node_ver}
- Detected Health Route: {health_route}
- Manifest Files Present: {', '.join(project_context.get('manifest_files', [])) or 'None'}
- Target Dockerfile: {file_name}

Requirements (CRITICAL ZERO-REGRESSION RULES):
1. Multi-Stage Architecture: If single-stage or compilable (React, Next.js, Go, Rust, Java), generate clean builder stage and minimal runtime stage.
2. Base Image Optimization: Use minimal, secure official images (Alpine, Debian Slim, or Distroless). Preserve exact major runtime versions (e.g. Node 18 -> node:18-alpine, Node 20 -> node:20-alpine) so application dependencies are never broken.
3. Operational Directives Preservation (DO NOT DROP):
   - You MUST retain or inject `EXPOSE {port}`.
   - You MUST retain or inject a robust `HEALTHCHECK` (e.g. testing `http://localhost:{port}{health_route}`).
4. Layer Cache Optimization: Copy lockfiles/manifests before running install/build commands.
5. Non-Root Security & File Permissions: Detect the exact runtime in the final stage (Nginx -> USER nginx, Node -> USER node, Dotnet -> USER app, PHP -> USER www-data, Python -> USER nobody, Java -> USER 10001, Go -> USER nonroot). If application creates directories (e.g. uploads), ensure proper ownership.
6. Standard Production ENVs: Add framework production flags (e.g. NODE_ENV=production, PYTHONUNBUFFERED=1).
7. Syntax Safety: NEVER corrupt or split multiline commands.
8. Signal Handling: Use JSON array format for CMD/ENTRYPOINT (e.g. CMD ["node", "src/app.js"]).
9. Return ONLY the raw Dockerfile code. Do NOT wrap in markdown backticks or explanations.

Original Dockerfile:
{content}
"""

    def _parse_batch_output(self, raw_output: str, expected_files: List[str]) -> Dict[str, str]:
        """Extracts individual files from <<<FILE: filename>>> ... <<<END_FILE>>> delimiters."""
        results = {}
        pattern = r"<<<FILE:\s*([^\n>]+)>>>\s*\n(.*?)\s*<<<END_FILE>>>"
        matches = re.findall(pattern, raw_output, re.DOTALL)
        
        for matched_name, code in matches:
            matched_clean = matched_name.strip()
            clean_code = self._clean_code_output(code)
            
            for exp in expected_files:
                if exp in matched_clean or matched_clean in exp or Path(exp).name == Path(matched_clean).name:
                    results[exp] = clean_code
                    break
        return results

    def _run_agy(self, prompt: str) -> Optional[str]:
        """Runs Antigravity CLI in non-interactive print mode."""
        try:
            agy_bin = shutil.which("agy") or os.path.expanduser(r"~\AppData\Local\agy\bin\agy.exe")
            res = subprocess.run(
                [agy_bin, "-p", prompt],
                capture_output=True,
                text=True,
                timeout=45,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _run_claude(self, prompt: str) -> Optional[str]:
        """Runs Claude CLI in non-interactive print mode."""
        try:
            claude_bin = "claude" if shutil.which("claude") else os.path.expanduser(r"~\.npm-global\claude.ps1")
            cmd = [claude_bin, "-p", prompt] if shutil.which("claude") else ["powershell", "-ExecutionPolicy", "Bypass", "-File", claude_bin, "-p", prompt]
            
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=45,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _run_ollama(self, prompt: str) -> Optional[str]:
        try:
            list_res = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=3)
            model = "qwen2.5-coder" if "qwen2.5-coder" in list_res.stdout else ("llama3" if "llama3" in list_res.stdout else "mistral")
            
            res = subprocess.run(
                ["ollama", "run", model, prompt],
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _run_llm(self, prompt: str) -> Optional[str]:
        try:
            res = subprocess.run(
                ["llm", prompt],
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _clean_code_output(self, raw: str) -> str:
        cleaned = raw.strip()
        code_match = re.search(r"```(?:dockerfile|yaml|yml|terraform|docker)?\s*\n(.*?)\n```", cleaned, re.DOTALL | re.IGNORECASE)
        if code_match:
            return code_match.group(1).strip() + "\n"
        
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```[a-zA-Z]*\n", "", cleaned)
            cleaned = re.sub(r"\n```$", "", cleaned)
        return cleaned.strip() + "\n"


_global_agent_bridge = AIAgentBridge()

def get_agent_bridge() -> AIAgentBridge:
    return _global_agent_bridge
