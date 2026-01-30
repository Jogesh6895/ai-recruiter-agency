"""CLI Interface for AI Recruiter Agency.

This module provides a command-line interface for processing resumes
and viewing results. Supports single file processing and batch processing.

Usage:
    # Process single resume
    python cli.py --resume /path/to/resume.pdf

    # Process all resumes in directory
    python cli.py --input-dir input_data/ --output-dir output_data/

    # With verbose output
    python cli.py --resume resume.pdf --verbose
"""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import List

from agents import OrchestratorAgent
from config import settings
from core.logger import setup_logger, get_logger
from exceptions import ResumeProcessingError

logger = get_logger(__name__)


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="ai-recruiter",
        description="AI Recruiter Agency - Automated resume analysis and job matching",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single resume
  python cli.py --resume input_data/resume.pdf
  
  # Batch process all PDFs in a directory
  python cli.py --input-dir input_data/ --output-dir output_data/
  
  # Show detailed output
  python cli.py --resume resume.pdf --verbose
  
  # Save results to specific directory
  python cli.py --resume resume.pdf --output-dir ./my_results/
        """,
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--resume", "-r", type=str, help="Path to a single resume PDF file"
    )
    input_group.add_argument(
        "--input-dir",
        "-i",
        type=str,
        help="Directory containing resume PDF files to process",
    )

    # Output options
    parser.add_argument(
        "--output-dir",
        "-o",
        type=str,
        default=settings.paths.output_data,
        help="Directory to save processing results (default: output_data/)",
    )

    # Display options
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output with detailed results",
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Suppress non-essential output (show only errors and results)",
    )

    # Processing options
    parser.add_argument(
        "--max-files",
        "-m",
        type=int,
        default=None,
        help="Maximum number of files to process (for batch mode)",
    )

    # Configuration options
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default=settings.log_level,
        help="Set logging level (default: INFO)",
    )

    return parser


def validate_resume_path(path: str) -> bool:
    """Validate resume file path.

    Args:
        path: Path to validate.

    Returns:
        True if valid, False otherwise.
    """
    file_path = Path(path)

    if not file_path.exists():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return False

    if not file_path.is_file():
        print(f"Error: Not a file: {path}", file=sys.stderr)
        return False

    if file_path.suffix.lower() != ".pdf":
        print(f"Error: File must be a PDF: {path}", file=sys.stderr)
        return False

    return True


def get_resume_files(input_dir: str, max_files: int = None) -> List[str]:
    """Get list of PDF resume files from directory.

    Args:
        input_dir: Directory to search.
        max_files: Maximum number of files to return.

    Returns:
        List of file paths.
    """
    directory = Path(input_dir)

    if not directory.exists():
        print(f"Error: Directory not found: {input_dir}", file=sys.stderr)
        return []

    if not directory.is_dir():
        print(f"Error: Not a directory: {input_dir}", file=sys.stderr)
        return []

    # Find all PDF files
    pdf_files = list(directory.glob("*.pdf"))

    if not pdf_files:
        print(f"Warning: No PDF files found in {input_dir}", file=sys.stderr)
        return []

    # Sort by name for consistent ordering
    pdf_files.sort()

    # Apply limit if specified
    if max_files and len(pdf_files) > max_files:
        pdf_files = pdf_files[:max_files]
        print(f"Note: Processing first {max_files} files only")

    return [str(f) for f in pdf_files]


async def process_single_resume(
    file_path: str, orchestrator: OrchestratorAgent, verbose: bool = False
) -> bool:
    """Process a single resume file.

    Args:
        file_path: Path to resume PDF.
        orchestrator: OrchestratorAgent instance.
        verbose: Whether to show detailed output.

    Returns:
        True if successful, False otherwise.
    """
    print(f"\nProcessing: {file_path}")
    print("-" * 60)

    try:
        # Run pipeline
        results = await orchestrator.process_application(file_path)

        if results["status"] != "success":
            print(f"Error: Processing failed")
            if results.get("errors"):
                for error in results["errors"]:
                    print(f"  - {error}")
            return False

        # Display results
        candidate_name = (
            results["extraction"].get("structured_data", {}).get("name", "Unknown")
        )
        decision = results["recommendation"].get("decision", "Unknown")
        confidence = results["recommendation"].get("confidence_level", "Unknown")

        print(f"Candidate: {candidate_name}")
        print(f"Decision: {decision} (Confidence: {confidence})")

        # Show top match
        matches = results["matching"].get("job_matches", [])
        if matches:
            top_match = matches[0]
            print(f"Top Match: {top_match.get('title')} at {top_match.get('company')}")
            print(f"Match Score: {top_match.get('match_score', 0):.0f}%")

        # Show screening score
        screening_score = results["screening"].get("screening_score", 0)
        print(f"Screening Score: {screening_score}/100")

        # Verbose output
        if verbose:
            print("\n--- Detailed Results ---")
            print(
                f"Experience Level: {results['analysis'].get('experience_level', 'Unknown')}"
            )
            print(
                f"Years of Experience: {results['analysis'].get('years_of_experience', 'Unknown')}"
            )

            # Show skills
            skills = (
                results["analysis"]
                .get("skills_analysis", {})
                .get("technical_skills", [])
            )
            if skills:
                print(f"\nTop Skills: {', '.join(skills[:10])}")

            # Show all matches
            if len(matches) > 1:
                print(f"\nAll Matches ({len(matches)}):")
                for i, match in enumerate(matches, 1):
                    print(
                        f"  {i}. {match.get('title')} - {match.get('match_score', 0):.0f}%"
                    )

            # Show recommendation rationale
            rationale = results["recommendation"].get("rationale", "")
            if rationale:
                print(f"\nRationale: {rationale}")

            # Show output file
            output_file = results["metadata"].get("output_file")
            if output_file:
                print(f"\nResults saved to: {output_file}")

        print("-" * 60)
        return True

    except ResumeProcessingError as e:
        print(f"Error: {e.message}")
        return False
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        logger.exception("Unexpected error processing resume")
        return False


async def main():
    """Main entry point for CLI."""
    # Parse arguments
    parser = create_parser()
    args = parser.parse_args()

    # Setup logging
    setup_logger(log_level=args.log_level, log_to_console=not args.quiet)

    # Update output directory if specified
    if args.output_dir:
        settings.paths.output_data = args.output_dir

    # Get list of files to process
    resume_files = []

    if args.resume:
        if validate_resume_path(args.resume):
            resume_files = [args.resume]
    elif args.input_dir:
        resume_files = get_resume_files(args.input_dir, args.max_files)

    if not resume_files:
        print("No valid resume files to process. Exiting.", file=sys.stderr)
        sys.exit(1)

    print(f"AI Recruiter Agency - Processing {len(resume_files)} resume(s)")
    print("=" * 60)

    # Initialize orchestrator
    orchestrator = OrchestratorAgent()

    # Process files
    success_count = 0
    failure_count = 0

    for file_path in resume_files:
        success = await process_single_resume(
            file_path, orchestrator, verbose=args.verbose
        )

        if success:
            success_count += 1
        else:
            failure_count += 1

    # Summary
    print("\n" + "=" * 60)
    print("Processing Complete")
    print(f"Successful: {success_count}")
    print(f"Failed: {failure_count}")

    if failure_count > 0:
        sys.exit(1)
    else:
        print("All resumes processed successfully!")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
