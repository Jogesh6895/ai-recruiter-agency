"""Main entry point for AI Recruiter Agency.

This module provides runtime mode switching between CLI, Web, and API modes.
The mode can be specified via:
1. Command-line argument (--mode)
2. Environment variable (RUN_MODE)
3. Configuration file (settings)

Usage:
    # CLI mode (default)
    python main.py
    python main.py --mode cli --resume resume.pdf

    # Web mode
    python main.py --mode web

    # API mode (future)
    python main.py --mode api

Modes:
    cli:  Command-line interface for batch processing
    web:  Streamlit web interface for interactive use
    api:  REST API server (future implementation)
"""

import argparse
import subprocess
import sys
from pathlib import Path


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="ai-recruiter",
        description="AI Recruiter Agency - Multi-mode recruitment analysis system",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Runtime Modes:
  cli     Command-line interface for processing resumes
  web     Streamlit web interface (interactive)
  api     REST API server (future implementation)

Examples:
  # Run CLI mode
  python main.py --mode cli --resume input_data/resume.pdf
  
  # Run Web mode
  python main.py --mode web
  
  # Run with custom config
  python main.py --mode cli --resume resume.pdf --log-level DEBUG
        """,
    )

    parser.add_argument(
        "--mode",
        "-m",
        type=str,
        choices=["cli", "web", "api"],
        default=None,
        help="Runtime mode (cli, web, api). Defaults to RUN_MODE env var or cli",
    )

    # CLI-specific arguments (passed through)
    parser.add_argument(
        "--resume", "-r", type=str, help="Path to resume PDF (CLI mode)"
    )

    parser.add_argument(
        "--input-dir",
        "-i",
        type=str,
        help="Input directory for batch processing (CLI mode)",
    )

    parser.add_argument(
        "--output-dir", "-o", type=str, help="Output directory for results"
    )

    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )

    parser.add_argument(
        "--quiet", "-q", action="store_true", help="Suppress non-essential output"
    )

    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Set logging level",
    )

    # Web-specific arguments
    parser.add_argument(
        "--port", "-p", type=int, default=8501, help="Port for web server (Web mode)"
    )

    return parser.parse_args()


def run_cli_mode(args):
    """Run CLI mode by invoking cli.py."""
    print("Starting AI Recruiter Agency in CLI mode...")

    # Build command
    cmd = [sys.executable, "cli.py"]

    if args.resume:
        cmd.extend(["--resume", args.resume])
    elif args.input_dir:
        cmd.extend(["--input-dir", args.input_dir])

    if args.output_dir:
        cmd.extend(["--output-dir", args.output_dir])

    if args.verbose:
        cmd.append("--verbose")

    if args.quiet:
        cmd.append("--quiet")

    cmd.extend(["--log-level", args.log_level])

    # Execute CLI
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode
    except subprocess.CalledProcessError as e:
        print(f"CLI execution failed with code: {e.returncode}")
        return e.returncode
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130


def run_web_mode(args):
    """Run Web mode by invoking Streamlit."""
    print(f"Starting AI Recruiter Agency in Web mode on port {args.port}...")

    # Build Streamlit command
    cmd = [
        "streamlit",
        "run",
        "web.py",
        "--server.port",
        str(args.port),
        "--server.address",
        "localhost",
        "--browser.serverAddress",
        "localhost",
        "--browser.gatherUsageStats",
        "false",
    ]

    # Execute Streamlit
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode
    except subprocess.CalledProcessError as e:
        print(f"Web server failed with code: {e.returncode}")
        return e.returncode
    except KeyboardInterrupt:
        print("\nServer stopped by user")
        return 130
    except FileNotFoundError:
        print("Error: Streamlit not found. Install with: pip install streamlit")
        return 1


def run_api_mode(args):
    """Run API mode (future implementation)."""
    print("API mode is not yet implemented.")
    print("This will provide a REST API for programmatic access.")
    return 1


def main():
    """Main entry point with mode selection."""
    args = parse_arguments()

    # Determine mode
    mode = args.mode

    # Check environment variable if mode not specified
    if not mode:
        import os

        mode = os.getenv("RUN_MODE", "cli").lower()

    print(f"AI Recruiter Agency v2.0.0")
    print(f"Runtime Mode: {mode.upper()}")
    print("=" * 60)

    # Route to appropriate mode
    if mode == "cli":
        return run_cli_mode(args)
    elif mode == "web":
        return run_web_mode(args)
    elif mode == "api":
        return run_api_mode(args)
    else:
        print(f"Error: Unknown mode '{mode}'")
        print("Valid modes: cli, web, api")
        return 1


if __name__ == "__main__":
    sys.exit(main())
