"""Configuration settings for AI Recruiter Agency.

This module provides centralized configuration management with support for:
- Environment variable loading via python-dotenv
- Runtime mode switching (CLI, WEB, API)
- Ollama connection settings
- Database configuration
- File paths and directories

Usage:
    from config.settings import settings

    # Access configuration
    model = settings.ollama.model
    db_path = settings.database.path

    # Check runtime mode
    if settings.mode == RunMode.CLI:
        # Run CLI interface
        pass
"""

import os
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class RunMode(Enum):
    """Enumeration of supported runtime modes.

    Attributes:
        CLI: Command-line interface mode
        WEB: Streamlit web interface mode
        API: REST API mode (future extension)
    """

    CLI = "cli"
    WEB = "web"
    API = "api"


@dataclass
class OllamaConfig:
    """Ollama LLM configuration settings.

    Attributes:
        base_url: Base URL for Ollama API (OpenAI-compatible endpoint)
        model: Model name to use for inference
        temperature: Sampling temperature (0.0 - 1.0)
        max_tokens: Maximum tokens per response
        timeout: Request timeout in seconds
    """

    base_url: str = field(
        default_factory=lambda: os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434/v1"
        )
    )
    model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.2"))
    temperature: float = field(
        default_factory=lambda: float(os.getenv("OLLAMA_TEMPERATURE", "0.7"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(os.getenv("OLLAMA_MAX_TOKENS", "2000"))
    )
    timeout: int = field(default_factory=lambda: int(os.getenv("OLLAMA_TIMEOUT", "60")))


@dataclass
class DatabaseConfig:
    """Database configuration settings.

    Attributes:
        path: Path to SQLite database file
        schema_path: Path to SQL schema file
        seed_data: Whether to seed database with sample jobs on init
    """

    path: str = field(
        default_factory=lambda: os.getenv("DATABASE_PATH", "database/jobs.sqlite")
    )
    schema_path: str = field(
        default_factory=lambda: os.getenv("DATABASE_SCHEMA_PATH", "database/schema.sql")
    )
    seed_data: bool = field(
        default_factory=lambda: os.getenv("DATABASE_SEED_DATA", "true").lower()
        == "true"
    )


@dataclass
class PathConfig:
    """File system path configuration.

    Attributes:
        input_data: Directory for input resumes and files
        output_data: Directory for output results
        logs: Directory for log files
        temp: Directory for temporary files
    """

    input_data: str = field(
        default_factory=lambda: os.getenv("INPUT_DATA_DIR", "input_data")
    )
    output_data: str = field(
        default_factory=lambda: os.getenv("OUTPUT_DATA_DIR", "output_data")
    )
    logs: str = field(default_factory=lambda: os.getenv("LOGS_DIR", "logs"))
    temp: str = field(default_factory=lambda: os.getenv("TEMP_DIR", "temp"))


@dataclass
class MatchingConfig:
    """Job matching configuration settings.

    Attributes:
        min_match_threshold: Minimum match percentage to include (0-100)
        max_matches: Maximum number of job matches to return
        skill_weight: Weight given to skills matching (0-1)
        experience_weight: Weight given to experience matching (0-1)
    """

    min_match_threshold: float = field(
        default_factory=lambda: float(os.getenv("MATCH_THRESHOLD", "30.0"))
    )
    max_matches: int = field(default_factory=lambda: int(os.getenv("MAX_MATCHES", "3")))
    skill_weight: float = field(
        default_factory=lambda: float(os.getenv("SKILL_WEIGHT", "0.6"))
    )
    experience_weight: float = field(
        default_factory=lambda: float(os.getenv("EXPERIENCE_WEIGHT", "0.4"))
    )


@dataclass
class Settings:
    """Main application settings container.

    This class aggregates all configuration settings and provides
    methods for initialization and validation.

    Attributes:
        mode: Runtime mode (CLI, WEB, or API)
        ollama: Ollama LLM configuration
        database: Database configuration
        paths: File system paths
        matching: Job matching configuration
        debug: Enable debug mode
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """

    mode: RunMode = field(default=RunMode.CLI)
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    paths: PathConfig = field(default_factory=PathConfig)
    matching: MatchingConfig = field(default_factory=MatchingConfig)
    debug: bool = field(
        default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true"
    )
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    def __post_init__(self):
        """Initialize and validate settings after creation."""
        self._ensure_directories()
        self._validate_settings()

    def _ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            self.paths.input_data,
            self.paths.output_data,
            self.paths.logs,
            self.paths.temp,
            Path(self.database.path).parent,
        ]

        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)

    def _validate_settings(self) -> None:
        """Validate configuration settings."""
        # Validate mode
        if isinstance(self.mode, str):
            try:
                self.mode = RunMode(self.mode.lower())
            except ValueError:
                raise ValueError(
                    f"Invalid run mode: {self.mode}. Must be one of: cli, web, api"
                )

        # Validate numeric ranges
        assert 0.0 <= self.ollama.temperature <= 1.0, (
            "Temperature must be between 0.0 and 1.0"
        )
        assert 0.0 <= self.matching.min_match_threshold <= 100.0, (
            "Match threshold must be between 0 and 100"
        )
        assert self.matching.max_matches > 0, "Max matches must be positive"

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from environment variables.

        Returns:
            Settings instance configured from environment
        """
        mode_str = os.getenv("RUN_MODE", "cli")
        mode = RunMode(mode_str.lower())

        return cls(
            mode=mode,
            ollama=OllamaConfig(),
            database=DatabaseConfig(),
            paths=PathConfig(),
            matching=MatchingConfig(),
        )

    def set_mode(self, mode: RunMode) -> None:
        """Set runtime mode dynamically.

        Args:
            mode: New runtime mode to use
        """
        self.mode = mode

    def get_full_path(self, relative_path: str) -> str:
        """Get full path relative to project root.

        Args:
            relative_path: Path relative to project root

        Returns:
            Absolute path
        """
        return str(Path(relative_path).resolve())


# Global settings instance
settings = Settings.from_env()
