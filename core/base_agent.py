"""Base agent class with Ollama LLM integration.

This module provides the BaseAgent class which serves as the foundation
for all specialized agents in the recruitment pipeline. It handles:
- Ollama API communication via OpenAI-compatible client
- JSON response parsing with error handling
- Logging and error tracking

Usage:
    from core.base_agent import BaseAgent

    class MyAgent(BaseAgent):
        def __init__(self):
            super().__init__("MyAgent")

        async def process(self, data):
            prompt = self._build_prompt(data)
            response = await self._query_ollama(prompt)
            return self._parse_json_safely(response)
"""

import json
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from openai import AsyncOpenAI

from config import settings
from core.logger import LoggerMixin
from exceptions import LLMError


class BaseAgent(ABC, LoggerMixin):
    """Abstract base class for all recruitment agents.

    This class provides common functionality for agents including:
    - Ollama LLM client initialization and communication
    - JSON parsing utilities with error recovery
    - Logging integration
    - Configuration access

    Attributes:
        name: Agent identifier name
        client: AsyncOpenAI client for Ollama API
        config: Ollama configuration from settings

    Example:
        class ExtractorAgent(BaseAgent):
            def __init__(self):
                super().__init__("ExtractorAgent")

            async def process(self, resume_path: str) -> Dict[str, Any]:
                text = self._extract_text(resume_path)
                prompt = f"Extract structured data from: {text}"
                response = await self._query_ollama(prompt)
                return self._parse_json_safely(response)
    """

    def __init__(self, name: str):
        """Initialize the base agent.

        Args:
            name: Agent identifier name for logging and identification.
        """
        self.name = name
        self.config = settings.ollama

        # Initialize OpenAI client for Ollama (OpenAI-compatible API)
        self.client = AsyncOpenAI(
            base_url=self.config.base_url,
            api_key="ollama",  # Required but not used by Ollama
        )

        self.logger.info(f"{name} initialized with model: {self.config.model}")

    async def _query_ollama(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Send a prompt to Ollama LLM and return the response.

        This method handles communication with the Ollama server using
        the OpenAI-compatible API. It includes error handling and timeout
        management.

        Args:
            prompt: The user prompt to send to the LLM.
            temperature: Sampling temperature (0.0 - 1.0).
                        Defaults to config.temperature.
            max_tokens: Maximum tokens in response.
                       Defaults to config.max_tokens.
            system_prompt: Optional system prompt for context setting.

        Returns:
            LLM response text.

        Raises:
            LLMError: If communication with Ollama fails.

        Example:
            >>> response = await agent._query_ollama(
            ...     "Extract skills from this resume",
            ...     temperature=0.5
            ... )
        """
        try:
            # Build messages
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Call Ollama API
            self.logger.debug(f"Sending prompt to Ollama (length: {len(prompt)} chars)")

            response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=temperature or self.config.temperature,
                max_tokens=max_tokens or self.config.max_tokens,
                timeout=self.config.timeout,
            )

            # Extract response text
            result = response.choices[0].message.content
            self.logger.debug(f"Received response (length: {len(result)} chars)")

            return result

        except Exception as e:
            self.logger.error(f"Ollama query failed: {str(e)}")
            raise LLMError(
                message=f"Failed to query Ollama: {str(e)}",
                prompt=prompt[:200] + "..." if len(prompt) > 200 else prompt,
                original_error=e,
            )

    def _parse_json_safely(
        self, text: str, default_value: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Safely parse JSON from text with multiple fallback strategies.

        This method attempts to extract and parse JSON from LLM responses
        which may contain markdown formatting, extra text, or malformed JSON.
        It tries multiple strategies in order:
        1. Direct JSON parsing
        2. Extract JSON from markdown code blocks
        3. Extract JSON from curly braces
        4. Return default value if all fail

        Args:
            text: Text potentially containing JSON.
            default_value: Value to return if parsing fails.
                          Defaults to empty dict with error info.

        Returns:
            Parsed JSON as dictionary, or default value if parsing fails.

        Example:
            >>> text = '```json\\n{"name": "John"}\\n```'
            >>> data = agent._parse_json_safely(text)
            >>> print(data["name"])
            'John'
        """
        if default_value is None:
            default_value = {"_parse_error": True, "_original_text": text[:500]}

        if not text or not text.strip():
            self.logger.warning("Empty text provided for JSON parsing")
            return default_value

        # Strategy 1: Try direct parsing
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            pass

        # Strategy 2: Extract from markdown code blocks
        try:
            # Match JSON in ```json blocks
            json_match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1).strip()
                return json.loads(json_str)
        except (json.JSONDecodeError, AttributeError):
            pass

        # Strategy 3: Extract JSON from curly braces
        try:
            # Find content between first { and last }
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and start < end:
                json_str = text[start : end + 1]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        # Strategy 4: Try to find array JSON
        try:
            start = text.find("[")
            end = text.rfind("]")
            if start != -1 and end != -1 and start < end:
                json_str = text[start : end + 1]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        # All strategies failed
        self.logger.warning(f"Failed to parse JSON from text: {text[:200]}...")
        return default_value

    def _build_system_prompt(self, context: str) -> str:
        """Build a system prompt for the agent.

        Args:
            context: Specific context for this agent's role.

        Returns:
            Formatted system prompt string.
        """
        return f"""You are an AI recruitment assistant specialized in {context}.
Your task is to analyze candidate information and provide structured output in JSON format.
Always respond with valid JSON only, no markdown formatting or additional text.
Be thorough, accurate, and professional in your analysis."""

    @abstractmethod
    async def process(self, *args, **kwargs) -> Dict[str, Any]:
        """Main processing method to be implemented by subclasses.

        This abstract method defines the interface that all agents must implement.
        Each agent performs its specific task in the recruitment pipeline.

        Args:
            *args: Variable positional arguments.
            **kwargs: Variable keyword arguments.

        Returns:
            Dictionary containing the agent's output.

        Raises:
            NotImplementedError: If not implemented by subclass.
        """
        pass

    def _truncate_text(self, text: str, max_length: int = 4000) -> str:
        """Truncate text to maximum length with ellipsis.

        Args:
            text: Text to truncate.
            max_length: Maximum allowed length.

        Returns:
            Truncated text if needed.
        """
        if len(text) <= max_length:
            return text
        return text[:max_length] + "\n... [truncated]"

    def _format_list_for_prompt(self, items: list, separator: str = ", ") -> str:
        """Format a list of items for inclusion in a prompt.

        Args:
            items: List of items to format.
            separator: Separator between items.

        Returns:
            Formatted string.
        """
        if not items:
            return "None"
        return separator.join(str(item) for item in items)
