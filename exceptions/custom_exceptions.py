"""Custom exception hierarchy for AI Recruiter Agency.

This module provides a comprehensive exception hierarchy for handling
errors throughout the recruitment pipeline. Each stage has its own
specific exception type for better error tracking and debugging.

Exception Hierarchy:
    ResumeProcessingError (base)
    ├── ExtractionError
    ├── AnalysisError
    ├── MatchingError
    ├── ScreeningError
    └── RecommendationError

Usage:
    from exceptions import ExtractionError, AnalysisError

    try:
        extractor.extract(resume_path)
    except ExtractionError as e:
        logger.error(f"Extraction failed: {e.message}")
        raise
"""

from typing import Optional, Dict, Any


class ResumeProcessingError(Exception):
    """Base exception for all resume processing errors.

    This is the root exception class for the recruitment pipeline.
    All other exceptions inherit from this class.

    Attributes:
        message: Human-readable error description
        stage: Processing stage where error occurred
        context: Additional context about the error
        original_error: Original exception that caused this error
    """

    def __init__(
        self,
        message: str,
        stage: str = "unknown",
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the exception.

        Args:
            message: Human-readable error description
            stage: Processing stage where error occurred
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.stage = stage
        self.context = context or {}
        self.original_error = original_error

    def __str__(self) -> str:
        """Return string representation of the exception."""
        error_msg = f"[{self.stage}] {self.message}"
        if self.original_error:
            error_msg += f" (Caused by: {type(self.original_error).__name__}: {self.original_error})"
        return error_msg

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for serialization.

        Returns:
            Dictionary representation of the exception
        """
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "stage": self.stage,
            "context": self.context,
            "original_error": str(self.original_error) if self.original_error else None,
        }


class ExtractionError(ResumeProcessingError):
    """Exception raised during resume text extraction.

    This exception is raised when:
    - PDF parsing fails
    - Text extraction returns empty or invalid content
    - Structured data extraction from LLM fails

    Attributes:
        file_path: Path to the resume file that failed extraction
    """

    def __init__(
        self,
        message: str,
        file_path: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the extraction error.

        Args:
            message: Human-readable error description
            file_path: Path to the resume file that failed extraction
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(
            message=message,
            stage="extraction",
            context=context,
            original_error=original_error,
        )
        self.file_path = file_path
        if file_path:
            self.context["file_path"] = file_path


class AnalysisError(ResumeProcessingError):
    """Exception raised during candidate profile analysis.

    This exception is raised when:
    - LLM analysis returns invalid or incomplete data
    - Skills extraction fails
    - Experience parsing fails

    Attributes:
        raw_text: The raw resume text that was being analyzed
    """

    def __init__(
        self,
        message: str,
        raw_text: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the analysis error.

        Args:
            message: Human-readable error description
            raw_text: The raw resume text that was being analyzed
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(
            message=message,
            stage="analysis",
            context=context,
            original_error=original_error,
        )
        self.raw_text = raw_text
        if raw_text:
            # Store only first 500 chars to avoid huge context
            self.context["raw_text_preview"] = (
                raw_text[:500] + "..." if len(raw_text) > 500 else raw_text
            )


class MatchingError(ResumeProcessingError):
    """Exception raised during job matching.

    This exception is raised when:
    - Database query fails
    - Match score calculation fails
    - Invalid job data is encountered

    Attributes:
        skills: Skills that were being matched
        experience_level: Experience level that was being matched
    """

    def __init__(
        self,
        message: str,
        skills: Optional[list] = None,
        experience_level: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the matching error.

        Args:
            message: Human-readable error description
            skills: Skills that were being matched
            experience_level: Experience level that was being matched
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(
            message=message,
            stage="matching",
            context=context,
            original_error=original_error,
        )
        self.skills = skills
        self.experience_level = experience_level
        if skills:
            self.context["skills"] = skills
        if experience_level:
            self.context["experience_level"] = experience_level


class ScreeningError(ResumeProcessingError):
    """Exception raised during candidate screening.

    This exception is raised when:
    - LLM screening evaluation fails
    - Invalid screening report is generated

    Attributes:
        profile_data: Candidate profile data that was being screened
    """

    def __init__(
        self,
        message: str,
        profile_data: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the screening error.

        Args:
            message: Human-readable error description
            profile_data: Candidate profile data that was being screened
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(
            message=message,
            stage="screening",
            context=context,
            original_error=original_error,
        )
        self.profile_data = profile_data
        if profile_data:
            self.context["profile_keys"] = list(profile_data.keys())


class RecommendationError(ResumeProcessingError):
    """Exception raised during recommendation generation.

    This exception is raised when:
    - Final recommendation synthesis fails
    - LLM recommendation generation fails

    Attributes:
        workflow_context: Full context from all previous stages
    """

    def __init__(
        self,
        message: str,
        workflow_context: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the recommendation error.

        Args:
            message: Human-readable error description
            workflow_context: Full context from all previous stages
            context: Additional context about the error
            original_error: Original exception that caused this error
        """
        super().__init__(
            message=message,
            stage="recommendation",
            context=context,
            original_error=original_error,
        )
        self.workflow_context = workflow_context
        if workflow_context:
            self.context["available_stages"] = list(workflow_context.keys())


class ConfigurationError(Exception):
    """Exception raised for configuration errors.

    This exception is raised when:
    - Required environment variables are missing
    - Configuration values are invalid
    - File paths don't exist
    """

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the configuration error.

        Args:
            message: Human-readable error description
            config_key: The configuration key that caused the error
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.config_key = config_key
        self.original_error = original_error

    def __str__(self) -> str:
        """Return string representation of the exception."""
        error_msg = f"Configuration Error: {self.args[0]}"
        if self.config_key:
            error_msg += f" [Key: {self.config_key}]"
        if self.original_error:
            error_msg += f" (Caused by: {type(self.original_error).__name__})"
        return error_msg


class LLMError(Exception):
    """Exception raised for LLM/Ollama communication errors.

    This exception is raised when:
    - Ollama server is unreachable
    - LLM request times out
    - LLM returns invalid response

    Attributes:
        prompt: The prompt that was sent to LLM (truncated)
        status_code: HTTP status code if applicable
    """

    def __init__(
        self,
        message: str,
        prompt: Optional[str] = None,
        status_code: Optional[int] = None,
        original_error: Optional[Exception] = None,
    ):
        """Initialize the LLM error.

        Args:
            message: Human-readable error description
            prompt: The prompt that was sent to LLM
            status_code: HTTP status code if applicable
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.prompt = prompt
        self.status_code = status_code
        self.original_error = original_error

    def __str__(self) -> str:
        """Return string representation of the exception."""
        error_msg = f"LLM Error: {self.args[0]}"
        if self.status_code:
            error_msg += f" [Status: {self.status_code}]"
        if self.original_error:
            error_msg += f" (Caused by: {type(self.original_error).__name__})"
        return error_msg


# Export all exceptions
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
