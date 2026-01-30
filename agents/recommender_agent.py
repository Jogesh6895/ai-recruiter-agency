"""Recommender Agent for generating final hiring recommendations.

This agent consolidates all analysis results and generates final hiring
recommendations with confidence levels and supporting rationale.

Usage:
    from agents import RecommenderAgent

    agent = RecommenderAgent()
    result = await agent.process(
        extracted_data=extraction,
        analysis_result=analysis,
        job_matches=matches,
        screening_result=screening
    )

    print(result["final_recommendation"]["decision"])
    print(result["final_recommendation"]["rationale"])
"""

from typing import Any, Dict, List

from core.base_agent import BaseAgent
from exceptions import RecommendationError


class RecommenderAgent(BaseAgent):
    """Agent for generating final hiring recommendations.

    This agent synthesizes all pipeline results to produce:
    - Final hiring decision (Strong Recommend/Recommend/Consider/Do Not Recommend)
    - Confidence level in the recommendation
    - Detailed rationale and supporting evidence
    - Next steps and action items
    - Risk assessment

    Attributes:
        name: Agent identifier ("RecommenderAgent")

    Example:
        >>> agent = RecommenderAgent()
        >>> result = await agent.process(extraction, analysis, matches, screening)
        >>> print(result["final_recommendation"]["decision"])
        'Strong Recommend'
    """

    def __init__(self):
        """Initialize the RecommenderAgent."""
        super().__init__("RecommenderAgent")

    async def process(
        self,
        extracted_data: Dict[str, Any],
        analysis_result: Dict[str, Any],
        job_matches: List[Dict[str, Any]],
        screening_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate final hiring recommendation.

        Args:
            extracted_data: Output from ExtractorAgent.
            analysis_result: Output from AnalyzerAgent.
            job_matches: Output from MatcherAgent.
            screening_result: Output from ScreenerAgent.

        Returns:
            Dictionary containing:
            - final_recommendation: Complete recommendation details
            - confidence_level: Overall confidence (High/Medium/Low)
            - decision: Final decision
            - rationale: Supporting rationale
            - risk_assessment: Risk analysis
            - action_items: Recommended next steps
            - recommendation_status: Success/failure status

        Raises:
            RecommendationError: If recommendation generation fails.

        Example:
            >>> result = await agent.process(extraction, analysis, matches, screening)
            >>> rec = result["final_recommendation"]
            >>> print(f"{rec['decision']} (Confidence: {rec['confidence']})")
        """
        self.logger.info("Generating final recommendation")

        try:
            # Use LLM to synthesize final recommendation
            recommendation = await self._generate_llm_recommendation(
                extracted_data, analysis_result, job_matches, screening_result
            )

            # Calculate confidence level
            confidence = self._calculate_confidence(
                analysis_result, screening_result, job_matches
            )

            result = {
                "final_recommendation": recommendation,
                "confidence_level": confidence,
                "decision": recommendation.get("decision", "Unable to Determine"),
                "rationale": recommendation.get("rationale", ""),
                "risk_assessment": recommendation.get("risk_assessment", {}),
                "action_items": recommendation.get("action_items", []),
                "candidate_summary": self._create_candidate_summary(
                    extracted_data, analysis_result
                ),
                "recommendation_status": "success",
            }

            self.logger.info(
                f"Recommendation generated: {result['decision']} ({confidence} confidence)"
            )
            return result

        except Exception as e:
            self.logger.error(f"Recommendation generation failed: {str(e)}")
            raise RecommendationError(
                message=f"Failed to generate recommendation: {str(e)}",
                workflow_context={
                    "extraction_success": bool(extracted_data),
                    "analysis_success": bool(analysis_result),
                    "matching_success": bool(job_matches),
                    "screening_success": bool(screening_result),
                },
                original_error=e,
            )

    async def _generate_llm_recommendation(
        self,
        extracted: Dict[str, Any],
        analysis: Dict[str, Any],
        matches: List[Dict[str, Any]],
        screening: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate recommendation using LLM synthesis.

        Args:
            extracted: Extracted data.
            analysis: Analysis result.
            matches: Job matches.
            screening: Screening result.

        Returns:
            Final recommendation.
        """
        system_prompt = self._build_system_prompt(
            "hiring decision recommendations and candidate evaluation synthesis"
        )

        # Get top match and screening info
        top_match = matches[0] if matches else {}
        screening_report = screening.get("screening_report", {})

        prompt = f"""Synthesize all candidate evaluation data and provide final hiring recommendation.

CANDIDATE OVERVIEW:
Name: {extracted.get("structured_data", {}).get("name", "Unknown")}
Experience Level: {analysis.get("experience_level", "Unknown")}
Years of Experience: {analysis.get("years_of_experience", "Unknown")}
Education: {analysis.get("education_level", "Unknown")}

TOP JOB MATCH:
Position: {top_match.get("title", "Unknown")} at {top_match.get("company", "Unknown")}
Match Score: {top_match.get("match_score", 0)}%
Experience Match: {top_match.get("experience_match_score", 0)}%
Skill Match: {top_match.get("skill_match_score", 0)}%

SCREENING RESULTS:
Screening Score: {screening.get("screening_score", 0)}/100
Screening Recommendation: {screening_report.get("recommendation", "Unknown")}
Confidence: {screening_report.get("confidence", "Unknown")}

ASSESSMENT SCORES:
Qualification Alignment: {screening_report.get("qualification_alignment", {}).get("score", "N/A")}
Experience Relevance: {screening_report.get("experience_relevance", {}).get("score", "N/A")}
Skill Depth: {screening_report.get("skill_depth", {}).get("score", "N/A")}
Career Progression: {screening_report.get("career_progression", {}).get("score", "N/A")}

Provide final recommendation in the following JSON format:
{{
    "decision": "Strong Recommend/Recommend/Consider/Do Not Recommend",
    "confidence": "High/Medium/Low",
    "rationale": "Detailed explanation of recommendation (3-5 sentences)",
    "key_strengths": [
        "Strength 1",
        "Strength 2"
    ],
    "key_concerns": [
        "Concern 1 (or empty if none)"
    ],
    "risk_assessment": {{
        "overall_risk": "Low/Medium/High",
        "hiring_risk": "Specific hiring risks",
        "retention_risk": "Retention risk assessment",
        "performance_risk": "Performance risk factors"
    }},
    "best_fit_position": "Title of best matching position",
    "alternative_positions": [
        "Other positions that might fit"
    ],
    "action_items": [
        "Specific next step 1",
        "Specific next step 2"
    ],
    "interview_focus_areas": [
        "Area to probe in interview 1",
        "Area to probe in interview 2"
    ],
    "timeline_recommendation": "Immediate/Short-term/Long-term pipeline"
}}

Decision Guidelines:
- Strong Recommend: Exceptional fit, high scores, no concerns
- Recommend: Good fit, meets requirements, minor or no concerns
- Consider: Adequate fit, some gaps or concerns that need evaluation
- Do Not Recommend: Significant gaps, low scores, multiple red flags

Consider:
- Match scores vs. requirements
- Screening assessment
- Career trajectory
- Skills depth and relevance
- Red flags and concerns
- Market context for role
- Team fit potential
- Growth potential
- Return ONLY valid JSON"""

        try:
            response = await self._query_ollama(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.4,
                max_tokens=1500,
            )

            recommendation = self._parse_json_safely(
                response,
                default_value=self._fallback_recommendation(
                    analysis, screening, matches
                ),
            )

            return recommendation

        except Exception as e:
            self.logger.warning(f"LLM recommendation failed, using fallback: {str(e)}")
            return self._fallback_recommendation(analysis, screening, matches)

    def _fallback_recommendation(
        self,
        analysis: Dict[str, Any],
        screening: Dict[str, Any],
        matches: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Provide basic recommendation when LLM fails.

        Args:
            analysis: Analysis result.
            screening: Screening result.
            matches: Job matches.

        Returns:
            Basic recommendation.
        """
        # Get screening recommendation
        screening_rec = screening.get("screening_report", {}).get(
            "recommendation", "Unknown"
        )
        screening_score = screening.get("screening_score", 0)

        # Get top match
        top_match = matches[0] if matches else {}
        match_score = top_match.get("match_score", 0)

        # Determine decision
        if screening_rec == "Strong Fit" or (
            screening_score >= 80 and match_score >= 75
        ):
            decision = "Strong Recommend"
            confidence = "High"
        elif screening_rec in ["Fit", "Strong Fit"] or (
            screening_score >= 60 and match_score >= 50
        ):
            decision = "Recommend"
            confidence = "Medium"
        elif screening_rec == "Consider" or screening_score >= 40:
            decision = "Consider"
            confidence = "Medium"
        else:
            decision = "Do Not Recommend"
            confidence = "Low"

        return {
            "decision": decision,
            "confidence": confidence,
            "rationale": f"Based on screening score of {screening_score}/100 and job match of {match_score}%. Screening recommendation: {screening_rec}.",
            "key_strengths": screening.get("strengths", [])[:3],
            "key_concerns": screening.get("red_flags", [])[:3],
            "risk_assessment": {
                "overall_risk": "Medium"
                if decision == "Consider"
                else (
                    "Low" if decision in ["Recommend", "Strong Recommend"] else "High"
                ),
                "hiring_risk": "Requires further evaluation"
                if decision == "Consider"
                else "Standard",
                "retention_risk": "Unknown",
                "performance_risk": "Unknown",
            },
            "best_fit_position": top_match.get("title", "Unknown"),
            "alternative_positions": [m.get("title") for m in matches[1:3]],
            "action_items": [
                "Review candidate profile in detail",
                "Conduct technical interview"
                if decision in ["Recommend", "Strong Recommend"]
                else "Assess fit during screening call",
            ],
            "interview_focus_areas": ["Technical skills", "Cultural fit"],
            "timeline_recommendation": "Immediate"
            if decision == "Strong Recommend"
            else "Short-term",
            "_fallback": True,
        }

    def _calculate_confidence(
        self,
        analysis: Dict[str, Any],
        screening: Dict[str, Any],
        matches: List[Dict[str, Any]],
    ) -> str:
        """Calculate overall confidence level.

        Args:
            analysis: Analysis result.
            screening: Screening result.
            matches: Job matches.

        Returns:
            Confidence level (High/Medium/Low).
        """
        factors = []

        # Check analysis confidence
        analysis_confidence = analysis.get("confidence_score", 0)
        factors.append(analysis_confidence)

        # Check screening confidence
        screening_conf = screening.get("screening_report", {}).get("confidence", "")
        if screening_conf == "High":
            factors.append(0.9)
        elif screening_conf == "Medium":
            factors.append(0.6)
        else:
            factors.append(0.3)

        # Check match quality
        if matches:
            avg_match = sum(m.get("match_score", 0) for m in matches) / len(matches)
            factors.append(avg_match / 100)

        # Calculate average confidence
        avg_confidence = sum(factors) / len(factors) if factors else 0.5

        # Determine level
        if avg_confidence >= 0.75:
            return "High"
        elif avg_confidence >= 0.5:
            return "Medium"
        else:
            return "Low"

    def _create_candidate_summary(
        self, extracted: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create a summary of candidate information.

        Args:
            extracted: Extracted data.
            analysis: Analysis result.

        Returns:
            Candidate summary.
        """
        structured = extracted.get("structured_data", {})

        return {
            "name": structured.get("name", "Unknown"),
            "email": structured.get("email", ""),
            "phone": structured.get("phone", ""),
            "location": structured.get("location", ""),
            "experience_level": analysis.get("experience_level", "Unknown"),
            "years_of_experience": analysis.get("years_of_experience", 0),
            "education_level": analysis.get("education_level", "Unknown"),
            "primary_skills": analysis.get("skills_analysis", {}).get(
                "technical_skills", []
            )[:10],
            "top_skills": analysis.get("skills_analysis", {}).get(
                "primary_technologies", []
            )[:5],
        }
