"""Core module for AI Recruiter Agency.

This module provides core functionality including:
- Base agent class with Ollama integration
- Logging utilities
- JSON parsing helpers
"""

from core.base_agent import BaseAgent
from core.logger import setup_logger, get_logger

__all__ = ["BaseAgent", "setup_logger", "get_logger"]
