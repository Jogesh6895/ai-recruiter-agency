"""Orchestrator Agent for pipeline coordination.

This agent coordinates the entire recruitment pipeline by managing all
other agents and orchestrating the workflow from resume extraction to
final recommendation.

Usage:
    from agents import OrchestratorAgent

    orchestrator = OrchestratorAgent()
    result = await orchestrator.process_application("path/to/resume.pdf")

    # Access results from all stages
    print(result["extraction"]["structured_data"]["name"])
    print(result["recommendation"]["final_recommendation"]["decision"])
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from agents.analyzer_agent import AnalyzerAgent
from agents.extractor_agent import ExtractorAgent
from agents.matcher_agent import MatcherAgent
from agents.recommender_agent import RecommenderAgent
from agents.screener_agent import ScreenerAgent
from config import settings
from core.base_agent import BaseAgent
from core.logger import get_logger
from database import JobDatabase
from exceptions import ResumeProcessingError

logger = get_logger(__name__)


class OrchestratorAgent(BaseAgent):
    """Agent for orchestrating the recruitment pipeline.

    This agent manages the entire workflow:
    1. Extraction: Extract text and data from resume PDF
    2. Analysis: Analyze candidate profile
    3. Matching: Match with job positions
    4. Screening: Screen candidate for fit
    5. Recommendation: Generate final recommendation

    Attributes:
        name: Agent identifier ("OrchestratorAgent")
        extractor: ExtractorAgent instance
        analyzer: AnalyzerAgent instance
        matcher: MatcherAgent instance
        screener: ScreenerAgent instance
        recommender: RecommenderAgent instance
        db: JobDatabase instance

    Example:
        >>> orchestrator = OrchestratorAgent()
        >>> result = await orchestrator.process_application("resume.pdf")
        >>> print(result["status"])  # "success"
        >>> print(result["recommendation"]["decision"])
    """

    def __init__(self):
        """Initialize the OrchestratorAgent and all sub-agents."""
        super().__init__("OrchestratorAgent")

        # Initialize all sub-agents
        self.extractor = ExtractorAgent()
        self.analyzer = AnalyzerAgent()
        self.matcher = MatcherAgent()
        self.screener = ScreenerAgent()
        self.recommender = RecommenderAgent()

        # Initialize database
        self.db = JobDatabase()
        self.db.init_database()

        self.logger.info("OrchestratorAgent initialized with all sub-agents")

    async def process_application(self, file_path: str) -> Dict[str, Any]:
        """Process a resume through the entire pipeline.

        This method orchestrates the complete recruitment workflow,
        running each stage sequentially and aggregating results.

        Args:
            file_path: Path to the resume PDF file.

        Returns:
            Dictionary containing:
            - status: Overall pipeline status
            - extraction: Stage 1 results
            - analysis: Stage 2 results
            - matching: Stage 3 results
            - screening: Stage 4 results
            - recommendation: Stage 5 results
            - metadata: Processing metadata
            - errors: Any errors encountered

        Raises:
            ResumeProcessingError: If critical pipeline failure occurs.

        Example:
            >>> result = await orchestrator.process_application("resume.pdf")
            >>> if result["status"] == "success":
            ...     print(f"Processed: {result['extraction']['structured_data']['name']}")
        """
        self.logger.info(f"Starting pipeline processing for: {file_path}")

        start_time = datetime.now()
        results = {
            "status": "pending",
            "extraction": {},
            "analysis": {},
            "matching": {},
            "screening": {},
            "recommendation": {},
            "metadata": {
                "file_path": file_path,
                "start_time": start_time.isoformat(),
                "pipeline_version": "2.0.0",
            },
            "errors": [],
        }

        try:
            # Stage 1: Extraction
            self.logger.info("Stage 1: Resume Extraction")
            extraction_result = await self._run_extraction(file_path)
            results["extraction"] = extraction_result

            if extraction_result.get("extraction_status") != "success":
                raise ResumeProcessingError(
                    message="Resume extraction failed",
                    stage="extraction",
                    context={"file_path": file_path},
                )

            # Stage 2: Analysis
            self.logger.info("Stage 2: Profile Analysis")
            analysis_result = await self._run_analysis(extraction_result)
            results["analysis"] = analysis_result

            if not analysis_result:
                raise ResumeProcessingError(
                    message="Profile analysis failed",
                    stage="analysis",
                    context={
                        "candidate": extraction_result.get("structured_data", {}).get(
                            "name"
                        )
                    },
                )

            # Stage 3: Matching
            self.logger.info("Stage 3: Job Matching")
            matching_result = await self._run_matching(analysis_result)
            results["matching"] = matching_result

            # Stage 4: Screening
            self.logger.info("Stage 4: Candidate Screening")
            screening_result = await self._run_screening(
                analysis_result, matching_result.get("job_matches", [])
            )
            results["screening"] = screening_result

            # Stage 5: Recommendation
            self.logger.info("Stage 5: Recommendation Generation")
            recommendation_result = await self._run_recommendation(
                extraction_result,
                analysis_result,
                matching_result.get("job_matches", []),
                screening_result,
            )
            results["recommendation"] = recommendation_result

            # Mark as successful
            results["status"] = "success"

            # Calculate processing time
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()
            results["metadata"]["end_time"] = end_time.isoformat()
            results["metadata"]["processing_time_seconds"] = processing_time

            self.logger.info(f"Pipeline complete in {processing_time:.2f} seconds")

            # Save results to output directory if configured
            self._save_results(results)

        except ResumeProcessingError:
            results["status"] = "failed"
            raise
        except Exception as e:
            self.logger.error(f"Pipeline failed: {str(e)}")
            results["status"] = "failed"
            results["errors"].append(str(e))
            raise ResumeProcessingError(
                message=f"Pipeline processing failed: {str(e)}",
                stage="orchestration",
                original_error=e,
            )

        return results

    async def _run_extraction(self, file_path: str) -> Dict[str, Any]:
        """Run extraction stage.

        Args:
            file_path: Path to resume file.

        Returns:
            Extraction results.
        """
        try:
            return await self.extractor.process(file_path)
        except Exception as e:
            self.logger.error(f"Extraction stage failed: {str(e)}")
            return {
                "extraction_status": "failed",
                "error": str(e),
                "raw_text": "",
                "structured_data": {},
            }

    async def _run_analysis(self, extraction_result: Dict[str, Any]) -> Dict[str, Any]:
        """Run analysis stage.

        Args:
            extraction_result: Extraction output.

        Returns:
            Analysis results.
        """
        try:
            structured_data = extraction_result.get("structured_data", {})
            return await self.analyzer.process(structured_data)
        except Exception as e:
            self.logger.error(f"Analysis stage failed: {str(e)}")
            return {
                "analysis_status": "failed",
                "error": str(e),
            }

    async def _run_matching(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Run matching stage.

        Args:
            analysis_result: Analysis output.

        Returns:
            Matching results.
        """
        try:
            return await self.matcher.process(analysis_result)
        except Exception as e:
            self.logger.error(f"Matching stage failed: {str(e)}")
            return {
                "matching_status": "failed",
                "error": str(e),
                "job_matches": [],
                "total_matches": 0,
            }

    async def _run_screening(
        self, analysis_result: Dict[str, Any], job_matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Run screening stage.

        Args:
            analysis_result: Analysis output.
            job_matches: Job matches.

        Returns:
            Screening results.
        """
        try:
            return await self.screener.process(analysis_result, job_matches)
        except Exception as e:
            self.logger.error(f"Screening stage failed: {str(e)}")
            return {
                "screening_status": "failed",
                "error": str(e),
                "screening_score": 0,
                "screening_report": {},
            }

    async def _run_recommendation(
        self,
        extraction_result: Dict[str, Any],
        analysis_result: Dict[str, Any],
        job_matches: List[Dict[str, Any]],
        screening_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run recommendation stage.

        Args:
            extraction_result: Extraction output.
            analysis_result: Analysis output.
            job_matches: Job matches.
            screening_result: Screening output.

        Returns:
            Recommendation results.
        """
        try:
            return await self.recommender.process(
                extraction_result, analysis_result, job_matches, screening_result
            )
        except Exception as e:
            self.logger.error(f"Recommendation stage failed: {str(e)}")
            return {
                "recommendation_status": "failed",
                "error": str(e),
                "final_recommendation": {
                    "decision": "Unable to Determine",
                    "rationale": "Recommendation generation failed",
                },
            }

    def _save_results(self, results: Dict[str, Any]) -> None:
        """Save processing results to output directory.

        Args:
            results: Complete pipeline results.
        """
        try:
            output_dir = Path(settings.paths.output_data)
            output_dir.mkdir(parents=True, exist_ok=True)

            # Generate filename based on candidate name and timestamp
            candidate_name = (
                results["extraction"].get("structured_data", {}).get("name", "unknown")
            )
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = "".join(c if c.isalnum() else "_" for c in candidate_name)
            filename = f"{safe_name}_{timestamp}.json"

            output_path = output_dir / filename

            with open(output_path, "w") as f:
                json.dump(results, f, indent=2)

            self.logger.info(f"Results saved to: {output_path}")
            results["metadata"]["output_file"] = str(output_path)

        except Exception as e:
            self.logger.warning(f"Failed to save results: {str(e)}")

    def get_pipeline_summary(self, results: Dict[str, Any]) -> str:
        """Generate a human-readable summary of pipeline results.

        Args:
            results: Pipeline results.

        Returns:
            Summary string.
        """
        candidate_name = (
            results["extraction"].get("structured_data", {}).get("name", "Unknown")
        )
        decision = results["recommendation"].get("decision", "Unknown")
        confidence = results["recommendation"].get("confidence_level", "Unknown")
        top_match = "Unknown"

        matches = results["matching"].get("job_matches", [])
        if matches:
            top_match = f"{matches[0].get('title')} at {matches[0].get('company')} ({matches[0].get('match_score'):.0f}%)"

        summary = f"""
=== Recruitment Analysis Summary ===
Candidate: {candidate_name}
Status: {results["status"]}

Decision: {decision} (Confidence: {confidence})
Top Match: {top_match}

Experience Level: {results["analysis"].get("experience_level", "Unknown")}
Years of Experience: {results["analysis"].get("years_of_experience", "Unknown")}
Screening Score: {results["screening"].get("screening_score", 0)}/100

Total Jobs Matched: {results["matching"].get("total_matches", 0)}
Processing Time: {results["metadata"].get("processing_time_seconds", 0):.2f} seconds
=====================================
"""
        return summary
