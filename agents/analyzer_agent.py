"""Analyzer Agent for candidate profile analysis.

This agent analyzes extracted resume data to provide insights about
candidate skills, experience level, and qualifications.

Usage:
    from agents import AnalyzerAgent

    agent = AnalyzerAgent()
    result = await agent.process(extracted_data)

    print(result["experience_level"])  # "Senior"
    print(result["skills_analysis"]["technical_skills"])
"""

from typing import Any, Dict, List

from core.base_agent import BaseAgent
from exceptions import AnalysisError


class AnalyzerAgent(BaseAgent):
    """Agent for analyzing candidate profiles and extracting insights.

    This agent takes structured resume data and provides detailed analysis:
    - Technical skills categorization
    - Years of experience calculation
    - Education level assessment
    - Experience level classification
    - Key achievements identification
    - Domain expertise analysis

    Attributes:
        name: Agent identifier ("AnalyzerAgent")

    Example:
        >>> agent = AnalyzerAgent()
        >>> data = {"name": "John", "skills": ["Python", "AWS"], "experience": [...]}
        >>> result = await agent.process(data)
        >>> print(result["experience_level"])  # "Senior"
    """

    def __init__(self):
        """Initialize the AnalyzerAgent."""
        super().__init__("AnalyzerAgent")

    async def process(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze candidate profile and extract insights.

        Args:
            extracted_data: Structured data from ExtractorAgent containing
                           name, skills, experience, education, etc.

        Returns:
            Dictionary containing:
            - skills_analysis: Categorized technical skills
            - years_of_experience: Total years
            - education_level: Highest education level
            - experience_level: Junior/Mid-level/Senior
            - key_achievements: Notable accomplishments
            - domain_expertise: Primary domains
            - confidence_score: Analysis confidence (0-1)

        Raises:
            AnalysisError: If analysis fails.

        Example:
            >>> result = await agent.process(extracted_data)
            >>> print(f"Experience: {result['years_of_experience']} years")
            >>> print(f"Level: {result['experience_level']}")
        """
        self.logger.info(
            f"Analyzing profile for: {extracted_data.get('name', 'Unknown')}"
        )

        try:
            # Use LLM for comprehensive analysis
            analysis_result = await self._perform_llm_analysis(extracted_data)

            # Add confidence score
            analysis_result["confidence_score"] = (
                0.85 if not analysis_result.get("_parse_error") else 0.5
            )

            self.logger.info(
                f"Analysis complete - Level: {analysis_result.get('experience_level')}"
            )
            return analysis_result

        except Exception as e:
            self.logger.error(f"Analysis failed: {str(e)}")
            raise AnalysisError(
                message=f"Profile analysis failed: {str(e)}",
                raw_text=str(extracted_data),
                original_error=e,
            )

    async def _perform_llm_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive analysis using LLM.

        Args:
            data: Structured resume data.

        Returns:
            Detailed analysis results.
        """
        system_prompt = self._build_system_prompt(
            "candidate profile analysis and career assessment"
        )

        # Format input data for the prompt
        skills = self._format_list_for_prompt(data.get("skills", []))
        experience = data.get("experience", [])
        education = data.get("education", [])

        prompt = f"""Analyze the following candidate profile and provide structured insights.

Candidate Information:
- Name: {data.get("name", "Unknown")}
- Skills: {skills}
- Years of Experience: {data.get("years_of_experience", "Unknown")}

Work Experience:
{self._format_experience(experience)}

Education:
{self._format_education(education)}

Provide analysis in the following JSON format:
{{
    "skills_analysis": {{
        "technical_skills": ["skill1", "skill2"],
        "soft_skills": ["skill1", "skill2"],
        "primary_technologies": ["tech1", "tech2"],
        "skill_categories": {{
            "programming_languages": ["lang1"],
            "frameworks": ["framework1"],
            "databases": ["db1"],
            "cloud_platforms": ["cloud1"],
            "tools": ["tool1"]
        }}
    }},
    "years_of_experience": number,
    "education_level": "High School/Bachelor/Master/PhD/Other",
    "experience_level": "Entry/Junior/Mid-level/Senior/Lead",
    "key_achievements": ["achievement1", "achievement2"],
    "domain_expertise": ["domain1", "domain2"],
    "career_trajectory": "Stable/Progressive/Variable",
    "leadership_experience": true/false,
    "management_potential": "Low/Medium/High"
}}

Guidelines:
- Classify experience level based on years and responsibilities
- Categorize all technical skills into appropriate groups
- Identify leadership indicators (team lead, management, mentoring)
- Assess career progression patterns
- Consider both depth (expertise) and breadth (variety) of skills
- Return ONLY valid JSON"""

        try:
            response = await self._query_ollama(
                prompt=prompt, system_prompt=system_prompt, temperature=0.4
            )

            analysis = self._parse_json_safely(
                response, default_value=self._fallback_analysis(data)
            )

            return analysis

        except Exception as e:
            self.logger.warning(f"LLM analysis failed, using fallback: {str(e)}")
            return self._fallback_analysis(data)

    def _fallback_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Provide basic analysis when LLM fails.

        Args:
            data: Structured resume data.

        Returns:
            Basic analysis results.
        """
        skills = data.get("skills", [])
        years = data.get("years_of_experience", 0)

        # Determine experience level based on years
        if years < 2:
            exp_level = "Entry"
        elif years < 5:
            exp_level = "Junior"
        elif years < 8:
            exp_level = "Mid-level"
        else:
            exp_level = "Senior"

        return {
            "skills_analysis": {
                "technical_skills": skills,
                "soft_skills": [],
                "primary_technologies": skills[:5] if skills else [],
                "skill_categories": {
                    "programming_languages": [],
                    "frameworks": [],
                    "databases": [],
                    "cloud_platforms": [],
                    "tools": [],
                },
            },
            "years_of_experience": years,
            "education_level": "Unknown",
            "experience_level": exp_level,
            "key_achievements": [],
            "domain_expertise": [],
            "career_trajectory": "Unknown",
            "leadership_experience": False,
            "management_potential": "Unknown",
            "_fallback": True,
        }

    def _format_experience(self, experience: List[Dict]) -> str:
        """Format work experience for prompt.

        Args:
            experience: List of experience dictionaries.

        Returns:
            Formatted string.
        """
        if not experience:
            return "No experience data available"

        formatted = []
        for i, exp in enumerate(experience[:5], 1):  # Limit to 5 entries
            formatted.append(
                f"{i}. {exp.get('title', 'Unknown')} at {exp.get('company', 'Unknown')} "
                f"({exp.get('duration', 'Unknown')})"
            )
        return "\n".join(formatted)

    def _format_education(self, education: List[Dict]) -> str:
        """Format education for prompt.

        Args:
            education: List of education dictionaries.

        Returns:
            Formatted string.
        """
        if not education:
            return "No education data available"

        formatted = []
        for i, edu in enumerate(education[:3], 1):  # Limit to 3 entries
            formatted.append(
                f"{i}. {edu.get('degree', 'Unknown')} from {edu.get('institution', 'Unknown')} "
                f"({edu.get('year', 'Unknown')})"
            )
        return "\n".join(formatted)
