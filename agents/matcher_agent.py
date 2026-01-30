"""Matcher Agent for job matching with scoring.

This agent matches candidates with job positions based on skills,
experience level, and other criteria from the job database.

Usage:
    from agents import MatcherAgent

    agent = MatcherAgent()
    result = await agent.process(analysis_result)

    for match in result["job_matches"]:
        print(f"{match['title']}: {match['match_score']}%")
"""

from typing import Any, Dict, List

from config import settings
from core.base_agent import BaseAgent
from database import JobDatabase
from exceptions import MatchingError


class MatcherAgent(BaseAgent):
    """Agent for matching candidates with job positions.

    This agent queries the job database and calculates match scores
    based on:
    - Skills overlap between candidate and job requirements
    - Experience level compatibility
    - Configurable thresholds and weights

    Attributes:
        name: Agent identifier ("MatcherAgent")
        db: JobDatabase instance for queries
        min_match_threshold: Minimum match percentage to include
        max_matches: Maximum number of matches to return

    Example:
        >>> agent = MatcherAgent()
        >>> analysis = {"skills_analysis": {"technical_skills": ["Python"]}, "experience_level": "Senior"}
        >>> result = await agent.process(analysis)
        >>> print(f"Found {len(result['job_matches'])} matches")
    """

    def __init__(self):
        """Initialize the MatcherAgent."""
        super().__init__("MatcherAgent")
        self.db = JobDatabase()
        self.min_match_threshold = settings.matching.min_match_threshold
        self.max_matches = settings.matching.max_matches
        self.skill_weight = settings.matching.skill_weight
        self.experience_weight = settings.matching.experience_weight

    async def process(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Match candidate with job positions.

        Args:
            analysis_result: Output from AnalyzerAgent containing skills_analysis,
                            experience_level, years_of_experience, etc.

        Returns:
            Dictionary containing:
            - job_matches: List of matching jobs with scores
            - total_matches: Total number of matches found
            - match_summary: Summary statistics
            - matching_status: Success/failure status

        Raises:
            MatchingError: If database query fails.

        Example:
            >>> result = await agent.process(analysis)
            >>> for match in result["job_matches"]:
            ...     print(f"{match['title']}: {match['match_score']}%")
        """
        self.logger.info("Starting job matching process")

        try:
            # Extract candidate information
            skills = self._extract_skills(analysis_result)
            experience_level = analysis_result.get("experience_level", "")
            years_exp = analysis_result.get("years_of_experience", 0)

            self.logger.info(
                f"Matching candidate with {len(skills)} skills, level: {experience_level}"
            )

            # Search for matching jobs
            jobs = self._search_jobs(skills, experience_level)

            # Calculate detailed match scores
            matches = self._calculate_matches(jobs, skills, experience_level, years_exp)

            # Filter by threshold and limit results
            filtered_matches = [
                m for m in matches if m["match_score"] >= self.min_match_threshold
            ][: self.max_matches]

            result = {
                "job_matches": filtered_matches,
                "total_matches": len(filtered_matches),
                "all_matches_count": len(matches),
                "match_summary": {
                    "average_score": sum(m["match_score"] for m in filtered_matches)
                    / len(filtered_matches)
                    if filtered_matches
                    else 0,
                    "highest_score": max(
                        (m["match_score"] for m in filtered_matches), default=0
                    ),
                    "threshold_used": self.min_match_threshold,
                },
                "matching_status": "success",
                "candidate_skills_matched": skills,
            }

            self.logger.info(
                f"Matching complete - found {len(filtered_matches)} matches above threshold"
            )
            return result

        except Exception as e:
            self.logger.error(f"Matching failed: {str(e)}")
            raise MatchingError(
                message=f"Job matching failed: {str(e)}",
                skills=self._extract_skills(analysis_result),
                experience_level=analysis_result.get("experience_level"),
                original_error=e,
            )

    def _extract_skills(self, analysis_result: Dict[str, Any]) -> List[str]:
        """Extract all candidate skills from analysis result.

        Args:
            analysis_result: Analysis output.

        Returns:
            List of skills.
        """
        skills_analysis = analysis_result.get("skills_analysis", {})
        all_skills = []

        # Add technical skills
        tech_skills = skills_analysis.get("technical_skills", [])
        all_skills.extend(tech_skills)

        # Add skills from categories
        categories = skills_analysis.get("skill_categories", {})
        for category_skills in categories.values():
            if isinstance(category_skills, list):
                all_skills.extend(category_skills)

        # Add primary technologies
        primary = skills_analysis.get("primary_technologies", [])
        all_skills.extend(primary)

        # Remove duplicates and return
        return list(set(skill.lower().strip() for skill in all_skills if skill))

    def _search_jobs(
        self, skills: List[str], experience_level: str
    ) -> List[Dict[str, Any]]:
        """Search jobs in database.

        Args:
            skills: Candidate skills.
            experience_level: Candidate experience level.

        Returns:
            List of job dictionaries.
        """
        try:
            # Get jobs matching experience level (or all if not specified)
            if experience_level:
                jobs = self.db.search_jobs(
                    skills=None,  # We'll do skill matching ourselves
                    experience_level=experience_level,
                    limit=50,  # Get more for filtering
                )
            else:
                # Get all jobs
                jobs = self.db.get_all_jobs()

            return jobs

        except Exception as e:
            self.logger.error(f"Database search failed: {str(e)}")
            return []

    def _calculate_matches(
        self,
        jobs: List[Dict[str, Any]],
        candidate_skills: List[str],
        experience_level: str,
        years_exp: int,
    ) -> List[Dict[str, Any]]:
        """Calculate detailed match scores for jobs.

        Args:
            jobs: List of job dictionaries.
            candidate_skills: List of candidate skills.
            experience_level: Candidate experience level.
            years_exp: Years of experience.

        Returns:
            Jobs with match scores and details.
        """
        matches = []
        candidate_skills_lower = [s.lower() for s in candidate_skills]

        for job in jobs:
            # Get job requirements
            requirements = job.get("requirements", [])
            if isinstance(requirements, str):
                # Try to parse if it's a JSON string
                import json

                try:
                    requirements = json.loads(requirements)
                except:
                    requirements = [requirements]

            if not requirements:
                continue

            # Calculate skill match
            matched_skills = []
            missing_skills = []

            for req in requirements:
                req_lower = req.lower()
                is_matched = any(
                    req_lower in cs or cs in req_lower for cs in candidate_skills_lower
                )
                if is_matched:
                    matched_skills.append(req)
                else:
                    missing_skills.append(req)

            skill_match_pct = (
                (len(matched_skills) / len(requirements)) * 100 if requirements else 0
            )

            # Calculate experience match
            exp_match_pct = self._calculate_experience_match(
                job.get("experience_level", ""), experience_level, years_exp
            )

            # Calculate overall score with weights
            overall_score = (
                skill_match_pct * self.skill_weight
                + exp_match_pct * self.experience_weight
            )

            match_details = {
                "id": job.get("id"),
                "title": job.get("title"),
                "company": job.get("company"),
                "location": job.get("location"),
                "type": job.get("type"),
                "salary_range": job.get("salary_range"),
                "experience_level": job.get("experience_level"),
                "description": job.get("description"),
                "requirements": requirements,
                "benefits": job.get("benefits", []),
                "match_score": round(overall_score, 1),
                "skill_match_score": round(skill_match_pct, 1),
                "experience_match_score": round(exp_match_pct, 1),
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "match_details": {
                    "skills_matched_count": len(matched_skills),
                    "total_requirements": len(requirements),
                    "skill_match_percentage": round(skill_match_pct, 1),
                },
            }

            matches.append(match_details)

        # Sort by match score descending
        matches.sort(key=lambda x: x["match_score"], reverse=True)

        return matches

    def _calculate_experience_match(
        self, job_exp_level: str, candidate_exp_level: str, years_exp: int
    ) -> float:
        """Calculate experience level match percentage.

        Args:
            job_exp_level: Job's required experience level.
            candidate_exp_level: Candidate's experience level.
            years_exp: Candidate's years of experience.

        Returns:
            Match percentage (0-100).
        """
        # Define level hierarchy
        levels = ["Entry", "Junior", "Mid-level", "Senior", "Lead"]

        job_idx = self._get_level_index(job_exp_level, levels)
        cand_idx = self._get_level_index(candidate_exp_level, levels)

        if job_idx == -1 or cand_idx == -1:
            # Can't compare, give neutral score
            return 70.0

        # Perfect match
        if job_idx == cand_idx:
            return 100.0

        # Overqualified (candidate has more experience)
        if cand_idx > job_idx:
            # Still good match, slight penalty for being overqualified
            diff = cand_idx - job_idx
            return max(85.0 - (diff * 10), 60.0)

        # Underqualified (candidate has less experience)
        diff = job_idx - cand_idx

        # Check years as fallback
        if years_exp >= 8 and job_exp_level in ["Senior", "Lead"]:
            return 90.0
        elif years_exp >= 5 and job_exp_level == "Mid-level":
            return 95.0
        elif years_exp >= 2 and job_exp_level == "Junior":
            return 100.0

        return max(70.0 - (diff * 15), 30.0)

    def _get_level_index(self, level: str, levels: List[str]) -> int:
        """Get index of experience level in hierarchy.

        Args:
            level: Experience level string.
            levels: List of level names in order.

        Returns:
            Index or -1 if not found.
        """
        level_lower = level.lower()
        for i, l in enumerate(levels):
            if level_lower in l.lower() or l.lower() in level_lower:
                return i
        return -1
