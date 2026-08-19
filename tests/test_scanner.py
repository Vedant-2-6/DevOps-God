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
    
    # Mock subprocess.run for checkov
    def mock_subprocess_run(cmd, *args, **kwargs):
        mock_result = MagicMock()
        mock_result.returncode = 0
        if "checkov" in cmd:
            mock_result.stdout = '{"results": {"failed_checks": [{"check_id": "CKV_AWS_1", "check_name": "S3 Encryption", "file_path": "main.tf", "file_line_range": [10, 12], "guideline": "Fix it"}]}}'
        elif "tflint" in cmd:
            mock_result.stdout = '{"issues": [{"rule": {"name": "aws_s3_bucket", "severity": "error"}, "message": "Bucket is not encrypted", "range": {"filename": "main.tf", "start": {"line": 10}}}]}'
        else:
            mock_result.stdout = ''
        return mock_result
        
    mocker.patch('subprocess.run', side_effect=mock_subprocess_run)
    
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
