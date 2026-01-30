"""Screener Agent for candidate screening.

This agent conducts initial candidate screening based on qualifications,
experience, and job requirements to identify potential fit issues or red flags.

Usage:
    from agents import ScreenerAgent

    agent = ScreenerAgent()
    result = await agent.process(
        analysis_result=analysis,
        job_matches=matches
    )

    print(result["screening_report"]["overall_assessment"])
    print(f"Score: {result['screening_score']}/100")
"""

from typing import Any, Dict, List

from core.base_agent import BaseAgent
from exceptions import ScreeningError


class ScreenerAgent(BaseAgent):
    """Agent for conducting initial candidate screening.

    This agent evaluates candidates based on:
    - Qualification alignment with job requirements
    - Experience relevance to position
    - Skill match depth and breadth
    - Cultural fit indicators
    - Red flags (gaps, frequent job changes, etc.)

    Attributes:
        name: Agent identifier ("ScreenerAgent")

    Example:
        >>> agent = ScreenerAgent()
        >>> result = await agent.process(analysis, matches)
        >>> print(result["screening_report"]["recommendation"])
    """

    def __init__(self):
        """Initialize the ScreenerAgent."""
        super().__init__("ScreenerAgent")

    async def process(
        self, analysis_result: Dict[str, Any], job_matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Screen candidate based on analysis and job matches.

        Args:
            analysis_result: Output from AnalyzerAgent.
            job_matches: List of job matches from MatcherAgent.

        Returns:
            Dictionary containing:
            - screening_report: Detailed screening evaluation
            - screening_score: Overall screening score (0-100)
            - red_flags: List of identified concerns
            - strengths: List of candidate strengths
            - recommendation: Screening recommendation
            - screening_status: Success/failure status

        Raises:
            ScreeningError: If screening fails.

        Example:
            >>> result = await agent.process(analysis, matches)
            >>> print(f"Screening Score: {result['screening_score']}")
            >>> for flag in result['red_flags']:
            ...     print(f"Flag: {flag}")
        """
        self.logger.info("Starting candidate screening")

        try:
            # Use LLM for comprehensive screening
            screening_report = await self._perform_llm_screening(
                analysis_result, job_matches
            )

            # Calculate screening score
            screening_score = self._calculate_screening_score(
                screening_report, job_matches
            )

            result = {
                "screening_report": screening_report,
                "screening_score": screening_score,
                "red_flags": screening_report.get("red_flags", []),
                "strengths": screening_report.get("strengths", []),
                "recommendation": screening_report.get(
                    "recommendation", "Unable to determine"
                ),
                "screening_status": "success",
                "screening_timestamp": self._get_timestamp(),
            }

            self.logger.info(
                f"Screening complete - Score: {screening_score}, Recommendation: {result['recommendation']}"
            )
            return result

        except Exception as e:
            self.logger.error(f"Screening failed: {str(e)}")
            raise ScreeningError(
                message=f"Candidate screening failed: {str(e)}",
                profile_data=analysis_result,
                original_error=e,
            )

    async def _perform_llm_screening(
        self, analysis: Dict[str, Any], matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform comprehensive screening using LLM.

        Args:
            analysis: Analysis result.
            matches: Job matches.

        Returns:
            Screening report.
        """
        system_prompt = self._build_system_prompt(
            "candidate screening and initial assessment for recruitment"
        )

        # Get top match for context
        top_match = matches[0] if matches else {}

        prompt = f"""Screen the following candidate based on their profile and job match.

Candidate Profile:
- Experience Level: {analysis.get("experience_level", "Unknown")}
- Years of Experience: {analysis.get("years_of_experience", "Unknown")}
- Skills: {", ".join(analysis.get("skills_analysis", {}).get("technical_skills", []))}
- Education: {analysis.get("education_level", "Unknown")}
- Leadership: {analysis.get("leadership_experience", False)}
- Management Potential: {analysis.get("management_potential", "Unknown")}

Top Job Match:
- Title: {top_match.get("title", "Unknown")}
- Company: {top_match.get("company", "Unknown")}
- Match Score: {top_match.get("match_score", 0)}%
- Required Skills: {", ".join(top_match.get("requirements", []))}

Provide screening report in the following JSON format:
{{
    "overall_assessment": "Brief overall evaluation (2-3 sentences)",
    "qualification_alignment": {{
        "score": 0-100,
        "assessment": "How well qualifications match requirements"
    }},
    "experience_relevance": {{
        "score": 0-100,
        "assessment": "How relevant experience is to position"
    }},
    "skill_depth": {{
        "score": 0-100,
        "assessment": "Depth and breadth of technical skills"
    }},
    "career_progression": {{
        "score": 0-100,
        "assessment": "Quality of career trajectory"
    }},
    "red_flags": [
        "Any concerns or red flags identified"
    ],
    "strengths": [
        "Key strengths and positive indicators"
    ],
    "gaps": [
        "Identified gaps or missing qualifications"
    ],
    "recommendation": "Strong Fit/Fit/Consider/Not a Fit",
    "confidence": "High/Medium/Low",
    "next_steps": [
        "Recommended next steps in hiring process"
    ]
}}

Evaluation Guidelines:
- Be objective and fair in assessment
- Consider both technical skills and soft skills
- Look for career progression patterns
- Identify any potential concerns honestly
- Consider cultural fit indicators
- Evaluate communication quality from resume
- Return ONLY valid JSON"""

        try:
            response = await self._query_ollama(
                prompt=prompt, system_prompt=system_prompt, temperature=0.4
            )

            screening = self._parse_json_safely(
                response, default_value=self._fallback_screening(analysis, matches)
            )

            return screening

        except Exception as e:
            self.logger.warning(f"LLM screening failed, using fallback: {str(e)}")
            return self._fallback_screening(analysis, matches)

    def _fallback_screening(
        self, analysis: Dict[str, Any], matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Provide basic screening when LLM fails.

        Args:
            analysis: Analysis result.
            matches: Job matches.

        Returns:
            Basic screening report.
        """
        # Determine recommendation based on match scores
        if matches:
            avg_score = sum(m.get("match_score", 0) for m in matches) / len(matches)
            top_score = max(m.get("match_score", 0) for m in matches)

            if top_score >= 80:
                recommendation = "Strong Fit"
            elif top_score >= 60:
                recommendation = "Fit"
            elif top_score >= 40:
                recommendation = "Consider"
            else:
                recommendation = "Not a Fit"
        else:
            avg_score = 0
            recommendation = "Unable to Assess"

        return {
            "overall_assessment": f"Candidate shows {analysis.get('experience_level', 'Unknown')} level experience with match scores averaging {avg_score:.1f}%.",
            "qualification_alignment": {
                "score": int(avg_score),
                "assessment": "Based on automated matching",
            },
            "experience_relevance": {
                "score": int(avg_score),
                "assessment": "Based on experience level match",
            },
            "skill_depth": {
                "score": 70,
                "assessment": "Unable to fully assess without detailed review",
            },
            "career_progression": {"score": 75, "assessment": "Requires manual review"},
            "red_flags": [],
            "strengths": [f"{analysis.get('experience_level', '')} level professional"],
            "gaps": [],
            "recommendation": recommendation,
            "confidence": "Low",
            "next_steps": ["Manual review recommended"],
            "_fallback": True,
        }

    def _calculate_screening_score(
        self, screening_report: Dict[str, Any], matches: List[Dict[str, Any]]
    ) -> int:
        """Calculate overall screening score.

        Args:
            screening_report: Screening report.
            matches: Job matches.

        Returns:
            Screening score (0-100).
        """
        scores = []

        # Add category scores
        for key in [
            "qualification_alignment",
            "experience_relevance",
            "skill_depth",
            "career_progression",
        ]:
            category = screening_report.get(key, {})
            if isinstance(category, dict):
                score = category.get("score", 0)
                scores.append(score)

        # If no category scores, use match scores
        if not scores and matches:
            scores = [m.get("match_score", 0) for m in matches]

        # Calculate average
        if scores:
            base_score = sum(scores) / len(scores)
        else:
            base_score = 50  # Neutral default

        # Adjust for red flags
        red_flags = screening_report.get("red_flags", [])
        if red_flags:
            base_score -= len(red_flags) * 5  # 5 point penalty per flag

        # Adjust for strengths
        strengths = screening_report.get("strengths", [])
        if strengths:
            base_score += len(strengths) * 2  # 2 point bonus per strength

        # Clamp to 0-100 range
        return max(0, min(100, int(base_score)))

    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime

        return datetime.now().isoformat()
