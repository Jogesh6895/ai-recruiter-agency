# AI Recruiter Agency

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Ollama](https://img.shields.io/badge/Ollama-LLM-000000?logo=ollama)](https://ollama.ai/)
[![SQLite](https://img.shields.io/badge/SQLite-07405E?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![OpenAI](https://img.shields.io/badge/OpenAI%20Compatible-412991?logo=openai&logoColor=white)](https://openai.com/)
[![AI Agents](https://img.shields.io/badge/AI%20Agents-Multi--Agent-brightgreen)](AGENTS.md)
[![PDF](https://img.shields.io/badge/PDF-Processing-red?logo=adobeacrobatreader)](https://pdfminersix.readthedocs.io/)
[![Async](https://img.shields.io/badge/Async-Python-blueviolet)](https://docs.python.org/3/library/asyncio.html)
[![Open Source](https://img.shields.io/badge/Open%20Source-%E2%9D%A4-brightgreen)](#-contributing)

An intelligent recruitment analysis system powered by AI agents. This system processes resumes, analyzes candidate profiles, matches them with job positions, and provides hiring recommendations using a multi-agent architecture.

## Overview

AI Recruiter Agency uses a pipeline of specialized AI agents to automate the recruitment screening process:

1. **Extractor Agent**: Extracts text and structured data from PDF resumes
2. **Analyzer Agent**: Analyzes candidate skills, experience, and qualifications
3. **Matcher Agent**: Matches candidates with job positions from the database
4. **Screener Agent**: Screens candidates for fit and identifies red flags
5. **Recommender Agent**: Generates final hiring recommendations
6. **Orchestrator Agent**: Coordinates the entire pipeline

## Features

- 📄 **PDF Resume Processing**: Automatically extract text from PDF resumes
- 🔍 **Profile Analysis**: AI-powered analysis of skills, experience, and qualifications
- 💼 **Job Matching**: Match candidates with relevant job positions
- ✅ **Automated Screening**: Initial screening with red flag detection
- 🎯 **Hiring Recommendations**: Data-driven recommendations with confidence scores
- 🖥️ **Multiple Interfaces**: CLI for batch processing, Web UI for interactive use
- ⚙️ **Configurable**: Environment-based configuration with sensible defaults
- 📊 **JSON Output**: Structured results saved to output directory
- 🔒 **Security First**: No secrets or credentials exposed in code

## Installation

### Prerequisites

- Python 3.8 or higher
- Ollama server running locally (or accessible via network)
- Required Python packages

### Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd ai_recruiter_agency
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Ollama**:
   - Install Ollama: https://ollama.ai
   - Pull the required model:
     ```bash
     ollama pull llama3.2
     ```
   - Ensure Ollama is running on `http://localhost:11434`

4. **Configure environment** (optional):
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

## Usage

### Quick Start

#### CLI Mode (Default)

Process a single resume:
```bash
python main.py --mode cli --resume input_data/resume.pdf
```

Batch process all resumes in a directory:
```bash
python main.py --mode cli --input-dir input_data/ --output-dir output_data/
```

With verbose output:
```bash
python main.py --resume resume.pdf --verbose
```

#### Web Mode

Launch the interactive web interface:
```bash
python main.py --mode web
```

Or directly with Streamlit:
```bash
streamlit run web.py
```

Access the web interface at: http://localhost:8501

### Directory Structure

```
ai_recruiter_agency/
├── agents/             # AI agent implementations
│   ├── __init__.py
│   ├── analyzer_agent.py
│   ├── extractor_agent.py
│   ├── matcher_agent.py
│   ├── orchestrator_agent.py
│   ├── recommender_agent.py
│   └── screener_agent.py
├── config/             # Configuration management
│   ├── __init__.py
│   └── settings.py
├── core/               # Core utilities and base classes
│   ├── __init__.py
│   ├── base_agent.py
│   └── logger.py
├── database/           # SQLite database and schema
│   ├── __init__.py
│   ├── database.py
│   └── schema.sql
├── exceptions/         # Custom exceptions
│   ├── __init__.py
│   └── custom_exceptions.py
├── input_data/          # Place PDF resumes here
├── output_data/         # Results are saved here
├── .env.example        # Example environment configuration
├── .gitignore         # Git ignore rules
├── cli.py              # CLI interface
├── LICENSE
├── main.py             # Main entry point
├── README.md           # This file
├── requirements.txt    # Python dependencies
└── web.py              # Web interface
```

### Input/Output

**Input**: Place PDF resume files in the `input_data/` directory.

**Output**: Results are saved as JSON files in `output_data/` with the naming pattern:
```
{candidate_name}_{timestamp}.json
```

## Configuration

Configuration is managed through environment variables or a `.env` file:

### Core Settings

```env
# Runtime Mode (cli, web, api)
RUN_MODE=cli

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2
OLLAMA_TEMPERATURE=0.7
OLLAMA_MAX_TOKENS=2000

# Database
DATABASE_PATH=database/jobs.sqlite
DATABASE_SEED_DATA=true

# Paths
INPUT_DATA_DIR=input_data
OUTPUT_DATA_DIR=output_data
LOGS_DIR=logs

# Matching
MATCH_THRESHOLD=30.0
MAX_MATCHES=3
```

### Using Environment Variables

You can also set configuration via environment variables:

```bash
export RUN_MODE=web
export OLLAMA_MODEL=llama3.2
python main.py
```

## Architecture

### Multi-Agent Pipeline

```
Resume PDF
    ↓
Extractor Agent (PDF → Text → Structured Data)
    ↓
Analyzer Agent (Profile Analysis)
    ↓
Matcher Agent (Job Database Query + Scoring)
    ↓
Screener Agent (Fit Assessment)
    ↓
Recommender Agent (Final Recommendation)
    ↓
JSON Results + Summary
```

### Key Components

- **Config** (`config/settings.py`): Centralized configuration with runtime mode switching
- **Core** (`core/`): Base agent class, Ollama client wrapper, logging utilities
- **Agents** (`agents/`): Specialized agents for each pipeline stage
- **Database** (`database/`): SQLite database for job listings with JSON support
- **Exceptions** (`exceptions/`): Comprehensive exception hierarchy

## API Reference

### OrchestratorAgent

Main interface for processing resumes:

```python
from agents import OrchestratorAgent

orchestrator = OrchestratorAgent()
results = await orchestrator.process_application("path/to/resume.pdf")

# Access results
print(results["extraction"]["structured_data"]["name"])
print(results["recommendation"]["decision"])
```

### JobDatabase

Manage job listings:

```python
from database import JobDatabase

db = JobDatabase()
db.init_database()

# Add job
job_id = db.add_job({
    "title": "Software Engineer",
    "company": "TechCorp",
    "requirements": ["Python", "AWS"]
})

# Search jobs
jobs = db.search_jobs(
    skills=["Python", "AWS"],
    experience_level="Senior",
    limit=5
)
```

## Development

### Running Tests

```bash
# TODO: Add test suite
pytest tests/
```

### Code Style

The project follows PEP 8 style guidelines with comprehensive docstrings.

### Logging

Logs are saved to `logs/` directory with timestamps:
```
logs/ai_recruiter_YYYYMMDD_HHMMSS.log
```

Configure log level via `LOG_LEVEL` environment variable.

## Troubleshooting

### Common Issues

**1. Ollama Connection Error**
```
Error: Failed to query Ollama
```
- Ensure Ollama is running: `ollama serve`
- Verify the model is pulled: `ollama list`
- Check OLLAMA_BASE_URL in configuration

**2. No PDF Files Found**
```
Warning: No PDF files found in input_data/
```
- Place PDF resumes in `input_data/` directory
- Check file extensions are `.pdf`

**3. Database Errors**
- Database will be auto-initialized on first run
- Check write permissions in project directory

### Debug Mode

Enable debug logging:
```bash
python main.py --resume resume.pdf --log-level DEBUG
```

## Security

- **No secrets in code**: All sensitive configuration via environment variables
- **No credential files**: `.gitignore` excludes common credential files
- **Public repository safe**: Safe to push to public repositories

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For issues and questions:
- Check the troubleshooting section above
- Review the AGENTS.md for detailed agent documentation
- Open an issue on the project repository

---

**AI Recruiter Agency v2.0.0** - Automating recruitment with AI agents 🤖
