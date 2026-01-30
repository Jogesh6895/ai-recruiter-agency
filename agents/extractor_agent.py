"""Extractor Agent for resume text extraction.

This agent handles the extraction of text and structured data from PDF resumes.
It uses pdfminer for PDF parsing and Ollama LLM for structured data extraction.

Usage:
    from agents import ExtractorAgent

    agent = ExtractorAgent()
    result = await agent.process("path/to/resume.pdf")

    print(result["raw_text"][:500])  # First 500 chars
    print(result["structured_data"]["name"])  # Extracted name
"""

from pathlib import Path
from typing import Any, Dict

from pdfminer.high_level import extract_text

from core.base_agent import BaseAgent
from exceptions import ExtractionError


class ExtractorAgent(BaseAgent):
    """Agent for extracting text and data from PDF resumes.

    This agent performs two main tasks:
    1. Extracts raw text from PDF files using pdfminer
    2. Uses LLM to parse the text into structured candidate data

    Attributes:
        name: Agent identifier ("ExtractorAgent")

    Example:
        >>> agent = ExtractorAgent()
        >>> result = await agent.process("resume.pdf")
        >>> print(f"Extracted {len(result['raw_text'])} characters")
        >>> print(f"Candidate: {result['structured_data']['name']}")
    """

    def __init__(self):
        """Initialize the ExtractorAgent."""
        super().__init__("ExtractorAgent")

    async def process(self, file_path: str) -> Dict[str, Any]:
        """Extract text and structured data from a resume file.

        Args:
            file_path: Path to the PDF resume file.

        Returns:
            Dictionary containing:
            - raw_text: Extracted text content
            - structured_data: Parsed candidate information
            - extraction_status: Success/failure status

        Raises:
            ExtractionError: If PDF parsing fails or file not found.

        Example:
            >>> result = await agent.process("/path/to/resume.pdf")
            >>> print(result["extraction_status"])  # "success"
        """
        self.logger.info(f"Processing resume: {file_path}")

        try:
            # Validate file exists
            path = Path(file_path)
            if not path.exists():
                raise ExtractionError(
                    message=f"File not found: {file_path}", file_path=file_path
                )

            if not path.suffix.lower() == ".pdf":
                raise ExtractionError(
                    message=f"File must be a PDF: {file_path}", file_path=file_path
                )

            # Extract raw text from PDF
            raw_text = self._extract_text_from_pdf(file_path)

            if not raw_text.strip():
                raise ExtractionError(
                    message="PDF extracted empty text", file_path=file_path
                )

            self.logger.info(f"Extracted {len(raw_text)} characters from PDF")

            # Use LLM to extract structured data
            structured_data = await self._extract_structured_data(raw_text)

            return {
                "raw_text": raw_text,
                "structured_data": structured_data,
                "extraction_status": "success",
                "file_path": file_path,
            }

        except ExtractionError:
            raise
        except Exception as e:
            self.logger.error(f"Extraction failed: {str(e)}")
            raise ExtractionError(
                message=f"Failed to extract resume: {str(e)}",
                file_path=file_path,
                original_error=e,
            )

    def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract raw text from PDF file using pdfminer.

        Args:
            file_path: Path to PDF file.

        Returns:
            Extracted text content.

        Raises:
            ExtractionError: If PDF extraction fails.
        """
        try:
            text = extract_text(file_path)
            # Clean up excessive whitespace
            text = " ".join(text.split())
            return text
        except Exception as e:
            self.logger.error(f"PDF extraction failed: {str(e)}")
            raise ExtractionError(
                message=f"PDF extraction failed: {str(e)}",
                file_path=file_path,
                original_error=e,
            )

    async def _extract_structured_data(self, raw_text: str) -> Dict[str, Any]:
        """Use LLM to extract structured data from resume text.

        Args:
            raw_text: Raw text extracted from PDF.

        Returns:
            Dictionary with structured candidate information.
        """
        system_prompt = self._build_system_prompt(
            "resume parsing and candidate information extraction"
        )

        prompt = f"""Extract structured information from the following resume text.

Resume Text:
{self._truncate_text(raw_text, 3000)}

Extract the following information and return as JSON:
{{
    "name": "candidate full name",
    "email": "email address",
    "phone": "phone number",
    "location": "city, state/country",
    "summary": "brief professional summary",
    "skills": ["skill1", "skill2", ...],
    "experience": [
        {{
            "title": "job title",
            "company": "company name",
            "duration": "start date - end date",
            "description": "brief description"
        }}
    ],
    "education": [
        {{
            "degree": "degree name",
            "institution": "school name",
            "year": "graduation year"
        }}
    ],
    "certifications": ["cert1", "cert2"],
    "languages": ["language1", "language2"],
    "years_of_experience": number (total years),
    "linkedin": "linkedin url if present",
    "portfolio": "portfolio/website url if present"
}}

Important:
- Return ONLY valid JSON, no markdown or additional text
- Use empty strings or empty arrays for missing information
- Extract all technical skills mentioned
- Calculate total years of experience from work history"""

        try:
            response = await self._query_ollama(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.3,  # Lower temperature for structured extraction
            )

            structured_data = self._parse_json_safely(
                response,
                default_value={
                    "name": "Unknown",
                    "email": "",
                    "skills": [],
                    "experience": [],
                    "education": [],
                    "_parse_error": True,
                },
            )

            self.logger.info(
                f"Extracted data for: {structured_data.get('name', 'Unknown')}"
            )
            return structured_data

        except Exception as e:
            self.logger.error(f"Structured data extraction failed: {str(e)}")
            return {
                "name": "Unknown",
                "email": "",
                "skills": [],
                "experience": [],
                "education": [],
                "_extraction_error": str(e),
            }
