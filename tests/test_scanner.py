import pytest
import os
from unittest.mock import MagicMock
from core.security.scanner import SecurityScanner, SecurityFinding

def test_scanner_offline_mode(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "0"})
    scanner = SecurityScanner()
    report = scanner.scan()
    
    # Offline mode should return the 3 mock findings
    assert len(report.findings) == 3
    assert report.total_scanned_files == 48
    assert report.findings[0].id == "SEC-001"

def test_scanner_live_mode_with_tools(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "1"})
    
    # Mock shutil.which so it thinks tools exist
    mocker.patch('shutil.which', return_value="/usr/bin/mock")
    
    # Mock asyncio subprocess
    async def mock_subprocess_exec(*args, **kwargs):
        cmd = args[0]
        mock_process = MagicMock()
        async def mock_communicate():
            if "checkov" in cmd:
                return (b'{"results": {"failed_checks": [{"check_id": "CKV_AWS_1", "check_name": "S3 Encryption", "file_path": "main.tf", "file_line_range": [10, 12], "guideline": "Fix it"}]}}', b'')
            elif "tflint" in cmd:
                return (b'{"issues": [{"rule": {"name": "aws_s3_bucket", "severity": "error"}, "message": "Bucket is not encrypted", "range": {"filename": "main.tf", "start": {"line": 10}}}]}', b'')
            return (b'', b'')
            
        mock_process.communicate = mock_communicate
        return mock_process

    mocker.patch('asyncio.create_subprocess_exec', side_effect=mock_subprocess_exec)

    scanner = SecurityScanner()
    report = scanner.scan()

    # It should parse the checkov and tflint mock JSON outputs
    assert len(report.findings) == 2
    
    finding_ids = [f.id for f in report.findings]
    assert "CKV_AWS_1" in finding_ids
    assert "aws_s3_bucket" in finding_ids
    
def test_scanner_live_mode_tools_missing(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "1"})
    mocker.patch('subprocess.run', side_effect=FileNotFoundError)
    
    scanner = SecurityScanner()
    report = scanner.scan()
    
    # Should gracefully fallback to the 3 mock findings
    assert len(report.findings) == 3
    assert report.findings[0].id == "SEC-001"
