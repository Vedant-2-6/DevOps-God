import logging
import sys
from core.config import settings

def setup_audit_logger() -> logging.Logger:
    logger = logging.getLogger("DevOpsGodAudit")
    if logger.hasHandlers():
        return logger
        
    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # File Handler
    file_handler = logging.FileHandler(settings.audit_log_path)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler for debugging (optional, rich is used elsewhere)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

audit_logger = setup_audit_logger()
