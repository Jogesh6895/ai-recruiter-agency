"""Exceptions module for AI Recruiter Agency.

This module exports all custom exceptions used throughout the application.
"""

from exceptions.custom_exceptions import (
    ResumeProcessingError,
    ExtractionError,
    AnalysisError,
    MatchingError,
    ScreeningError,
    RecommendationError,
    ConfigurationError,
    LLMError,
)

__all__ = [
    "ResumeProcessingError",
    "ExtractionError",
    "AnalysisError",
    "MatchingError",
    "ScreeningError",
    "RecommendationError",
    "ConfigurationError",
    "LLMError",
]
