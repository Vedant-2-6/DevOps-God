import pytest
from unittest.mock import patch, MagicMock
from core.modernizer.agent_bridge import AIAgentBridge

def test_agent_bridge_detects_installed_agents():
    with patch("shutil.which", side_effect=lambda cmd: "/usr/bin/" + cmd if cmd in ["agy", "claude"] else None):
        bridge = AIAgentBridge()
        agents = bridge.detect_agents()
        assert "agy" in agents
        assert "claude" in agents

def test_agent_bridge_cleans_markdown_output():
    bridge = AIAgentBridge()
    raw = """Here is the modernized Dockerfile:
```dockerfile
FROM python:3.12-slim
WORKDIR /app
USER nobody
CMD ["python", "main.py"]
```
I hope this helps!
"""
    cleaned = bridge._clean_code_output(raw)
    assert "FROM python:3.12-slim" in cleaned
    assert "USER nobody" in cleaned
    assert "Here is the modernized" not in cleaned
    assert "I hope this helps" not in cleaned

def test_agent_bridge_execution_fallback():
    bridge = AIAgentBridge()
    # Test unknown agent returns None
    result = bridge.refactor_with_agent("test prompt", agent="nonexistent-agent")
    assert result is None

def test_agent_bridge_batch_parsing():
    bridge = AIAgentBridge()
    batch_raw = """Here is your batch modernized Dockerfiles:

<<<FILE: Dockerfile.frontend>>>
FROM nginx:alpine
USER nginx
CMD ["nginx", "-g", "daemon off;"]
<<<END_FILE>>>

<<<FILE: Dockerfile.backend>>>
FROM node:20-alpine
USER node
CMD ["node", "src/app.js"]
<<<END_FILE>>>
"""
    parsed = bridge._parse_batch_output(batch_raw, ["Dockerfile.frontend", "Dockerfile.backend"])
    assert "Dockerfile.frontend" in parsed
    assert "USER nginx" in parsed["Dockerfile.frontend"]
    assert "Dockerfile.backend" in parsed
    assert "USER node" in parsed["Dockerfile.backend"]
