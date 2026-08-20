"""
AI Agent CLI Bridge for DevOps-God:
Orchestrates local AI coding agents (agy, claude, ollama, llm) to perform
deep semantic DevOps modernization and refactoring with zero manual API keys.
"""
import shutil
import subprocess
import os
import re
from typing import List, Optional, Tuple


class AIAgentBridge:
    def __init__(self):
        self.available_agents = self.detect_agents()

    def detect_agents(self) -> List[str]:
        """Detects which AI agent CLIs are installed and accessible on the host machine."""
        agents = []
        if shutil.which("agy"):
            agents.append("agy")
        if shutil.which("claude") or os.path.exists(os.path.expanduser(r"~\.npm-global\claude.ps1")):
            agents.append("claude")
        if shutil.which("ollama"):
            agents.append("ollama")
        if shutil.which("llm"):
            agents.append("llm")
        return agents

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

        if target_agent == "ollama":
            return self._run_ollama(prompt)
        elif target_agent == "claude":
            return self._run_claude(prompt)
        elif target_agent == "agy":
            return self._run_agy(prompt)
        elif target_agent == "llm":
            return self._run_llm(prompt)

        return None

    def _run_ollama(self, prompt: str) -> Optional[str]:
        """Runs local Ollama model (e.g. qwen2.5-coder or llama3) if available."""
        try:
            list_res = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=3)
            model = "qwen2.5-coder" if "qwen2.5-coder" in list_res.stdout else ("llama3" if "llama3" in list_res.stdout else "mistral")
            
            res = subprocess.run(
                ["ollama", "run", model, prompt],
                capture_output=True,
                text=True,
                timeout=10,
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
                timeout=10,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _run_agy(self, prompt: str) -> Optional[str]:
        """Runs Antigravity CLI in non-interactive batch prompt mode."""
        try:
            agy_bin = shutil.which("agy") or os.path.expanduser(r"~\AppData\Local\agy\bin\agy.exe")
            res = subprocess.run(
                [agy_bin, "prompt", prompt],
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _run_llm(self, prompt: str) -> Optional[str]:
        """Runs Simon Willison's llm CLI."""
        try:
            res = subprocess.run(
                ["llm", prompt],
                capture_output=True,
                text=True,
                timeout=60,
                encoding="utf-8",
                errors="ignore"
            )
            if res.returncode == 0 and res.stdout.strip():
                return self._clean_code_output(res.stdout)
        except Exception:
            pass
        return None

    def _clean_code_output(self, raw: str) -> str:
        """Strips markdown code blocks, preamble, and conversational text from AI output."""
        cleaned = raw.strip()
        # If wrapped in ```dockerfile ... ``` or ```yaml ... ```
        code_match = re.search(r"```(?:dockerfile|yaml|yml|terraform|docker)?\s*\n(.*?)\n```", cleaned, re.DOTALL | re.IGNORECASE)
        if code_match:
            return code_match.group(1).strip() + "\n"
        
        # Strip generic backticks
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```[a-zA-Z]*\n", "", cleaned)
            cleaned = re.sub(r"\n```$", "", cleaned)
        return cleaned.strip() + "\n"


_global_agent_bridge = AIAgentBridge()

def get_agent_bridge() -> AIAgentBridge:
    return _global_agent_bridge
