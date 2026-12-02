"""
utils/logger.py
----------------
Single shared logger instance (loguru) used across every backend module.
Centralizing this avoids duplicated logging.basicConfig() calls and gives
consistent, readable log output during the demo / viva.
"""

import sys
from loguru import logger

from config import settings

logger.remove()
logger.add(
    sys.stdout,
    level=settings.log_level,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | "
           "<cyan>{module}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
)

__all__ = ["logger"]
