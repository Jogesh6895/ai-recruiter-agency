# AI Recruiter Agency - Agent Documentation

This document provides detailed information about the AI agents used in the recruitment pipeline.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [BaseAgent](#baseagent)
3. [ExtractorAgent](#extractoragent)
4. [AnalyzerAgent](#analyzeragent)
5. [MatcherAgent](#matcheragent)
6. [ScreenerAgent](#screeneragent)
7. [RecommenderAgent](#recommenderagent)
8. [OrchestratorAgent](#orchestratoragent)
9. [Data Flow](#data-flow)
10. [Error Handling](#error-handling)

---

## Architecture Overview

The AI Recruiter Agency uses a **multi-agent pipeline architecture** where each agent specializes in a specific task. The agents work sequentially, with each agent's output feeding into the next agent's input.

### Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    RECRUITMENT PIPELINE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Stage 1    ┌──────────────────┐                                │
│  Resume ───▶│ ExtractorAgent   │───▶ Structured Data            │
│  PDF        │                  │     + Raw Text                 │
│             └──────────────────┘                                │
│                                                                  │
│  Stage 2    ┌──────────────────┐                                │
│  Data ─────▶│ AnalyzerAgent    │───▶ Profile Analysis           │
│             │                  │     + Skills + Experience      │
│             └──────────────────┘                                │
│                                                                  │
│  Stage 3    ┌──────────────────┐                                │
│  Profile ──▶│ MatcherAgent     │───▶ Job Matches                │
│             │                  │     + Scores                   │
│             └──────────────────┘                                │
│                                                                  │
│  Stage 4    ┌──────────────────┐                                │
│  Matches ──▶│ ScreenerAgent    │───▶ Screening Report           │
│             │                  │     + Red Flags                │
│             └──────────────────┘                                │
│                                                                  │
│  Stage 5    ┌──────────────────┐                                │
│  Context ──▶│ RecommenderAgent │───▶ Final Recommendation       │
│             │                  │     + Decision                 │
│             └──────────────────┘                                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Key Features

- **Modular Design**: Each agent is independent and can be tested in isolation
- **Async Processing**: Agents use async/await for efficient I/O operations
- **Error Recovery**: Fallback logic when LLM calls fail
- **Configurable**: All parameters configurable via environment variables
- **Extensible**: Easy to add new agents or modify existing ones

---

## BaseAgent

**Location**: `core/base_agent.py`

**Purpose**: Abstract base class providing common functionality for all agents

### Responsibilities

- Ollama LLM client initialization and communication
- JSON response parsing with multiple fallback strategies
- Logging integration via LoggerMixin
- Configuration access
- Prompt building utilities

### Key Methods

#### `__init__(name: str)`
Initializes the agent with Ollama client configuration.

```python
class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__("MyAgent")
```

#### `async _query_ollama(prompt, **kwargs) -> str`
Sends a prompt to Ollama LLM and returns the response.

**Parameters**:
- `prompt`: The user prompt
- `temperature`: Sampling temperature (0.0 - 1.0)
- `max_tokens`: Maximum tokens in response
- `system_prompt`: Optional system context

**Returns**: LLM response text

**Raises**: `LLMError` if communication fails

#### `_parse_json_safely(text, default_value) -> Dict`
Safely parses JSON from text with multiple fallback strategies:
1. Direct JSON parsing
2. Extract from markdown code blocks
3. Extract from curly braces
4. Return default value

**Parameters**:
- `text`: Text potentially containing JSON
- `default_value`: Value to return if parsing fails

**Returns**: Parsed JSON dictionary

#### `_build_system_prompt(context: str) -> str`
Builds a system prompt for the agent role.

---

## ExtractorAgent

**Location**: `agents/extractor_agent.py`

**Purpose**: Extract text and structured data from PDF resumes

### Input

- File path to a PDF resume

### Output

```json
{
  "raw_text": "Full extracted text from PDF...",
  "structured_data": {
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1-555-1234",
    "location": "New York, NY",
    "summary": "Professional summary...",
    "skills": ["Python", "AWS", "Docker"],
    "experience": [...],
    "education": [...],
    "years_of_experience": 5
  },
  "extraction_status": "success",
  "file_path": "/path/to/resume.pdf"
}
```

### Process

1. **PDF Text Extraction**: Uses `pdfminer.six` to extract raw text
2. **Text Cleaning**: Removes excessive whitespace
3. **LLM Structuring**: Sends text to Ollama to extract structured information
4. **JSON Parsing**: Parses LLM response into structured format

### Error Handling

- Validates file existence and PDF format
- Raises `ExtractionError` for file issues
- Returns partial data with error flag if LLM parsing fails

### Usage Example

```python
from agents import ExtractorAgent

agent = ExtractorAgent()
result = await agent.process("/path/to/resume.pdf")

print(result["structured_data"]["name"])
print(f"Found {len(result['structured_data']['skills'])} skills")
```

---

## AnalyzerAgent

**Location**: `agents/analyzer_agent.py`

**Purpose**: Analyze candidate profile and extract insights

### Input

- Structured data from ExtractorAgent (candidate profile)

### Output

```json
{
  "skills_analysis": {
    "technical_skills": ["Python", "AWS", "Docker"],
    "soft_skills": ["Communication", "Leadership"],
    "primary_technologies": ["Python", "AWS"],
    "skill_categories": {
      "programming_languages": ["Python", "JavaScript"],
      "frameworks": ["Django", "React"],
      "databases": ["PostgreSQL", "MongoDB"],
      "cloud_platforms": ["AWS", "Azure"],
      "tools": ["Docker", "Kubernetes"]
    }
  },
  "years_of_experience": 5,
  "education_level": "Bachelor",
  "experience_level": "Mid-level",
  "key_achievements": [...],
  "domain_expertise": ["Web Development", "Cloud Infrastructure"],
  "career_trajectory": "Progressive",
  "leadership_experience": false,
  "management_potential": "Medium",
  "confidence_score": 0.85
}
```

### Analysis Categories

- **Technical Skills**: Programming languages, frameworks, tools
- **Soft Skills**: Communication, leadership, teamwork
- **Experience Level**: Entry/Junior/Mid-level/Senior/Lead
- **Career Trajectory**: Progressive/Stable/Variable
- **Domain Expertise**: Industry/domain specializations

### Process

1. **Data Formatting**: Formats candidate data for LLM prompt
2. **LLM Analysis**: Sends structured prompt for comprehensive analysis
3. **JSON Parsing**: Extracts analysis results
4. **Fallback Logic**: Provides basic analysis if LLM fails

### Error Handling

- Raises `AnalysisError` for critical failures
- Returns partial analysis with `_fallback` flag if LLM fails

---

## MatcherAgent

**Location**: `agents/matcher_agent.py`

**Purpose**: Match candidates with job positions from database

### Input

- Analysis result from AnalyzerAgent

### Output

```json
{
  "job_matches": [
    {
      "id": 1,
      "title": "Senior Software Engineer",
      "company": "TechCorp",
      "location": "Remote",
      "salary_range": "$120k - $160k",
      "match_score": 85.5,
      "skill_match_score": 90.0,
      "experience_match_score": 80.0,
      "matched_skills": ["Python", "AWS", "Docker"],
      "missing_skills": ["Kubernetes"],
      "requirements": [...],
      "match_details": {
        "skills_matched_count": 3,
        "total_requirements": 4,
        "skill_match_percentage": 75.0
      }
    }
  ],
  "total_matches": 3,
  "match_summary": {
    "average_score": 72.3,
    "highest_score": 85.5,
    "threshold_used": 30.0
  }
}
```

### Matching Algorithm

1. **Database Query**: Searches jobs by experience level
2. **Skill Matching**: Calculates overlap between candidate skills and job requirements
3. **Experience Matching**: Compares experience levels
4. **Score Calculation**: Weighted combination of skill and experience scores
5. **Threshold Filtering**: Only returns matches above minimum threshold (default: 30%)

### Scoring Formula

```
Overall Score = (Skill Match % × Skill Weight) + (Experience Match % × Experience Weight)

Default Weights:
- Skill Weight: 0.6 (60%)
- Experience Weight: 0.4 (40%)
```

### Configuration

- `MATCH_THRESHOLD`: Minimum match percentage (default: 30.0)
- `MAX_MATCHES`: Maximum results to return (default: 3)
- `SKILL_WEIGHT`: Weight for skills in scoring (default: 0.6)
- `EXPERIENCE_WEIGHT`: Weight for experience in scoring (default: 0.4)

---

## ScreenerAgent

**Location**: `agents/screener_agent.py`

**Purpose**: Conduct initial candidate screening and fit assessment

### Input

- Analysis result from AnalyzerAgent
- Job matches from MatcherAgent

### Output

```json
{
  "screening_report": {
    "overall_assessment": "Strong candidate with relevant experience...",
    "qualification_alignment": {
      "score": 85,
      "assessment": "Well-qualified for position"
    },
    "experience_relevance": {
      "score": 90,
      "assessment": "Highly relevant experience"
    },
    "skill_depth": {
      "score": 80,
      "assessment": "Good depth in key technologies"
    },
    "career_progression": {
      "score": 85,
      "assessment": "Steady career growth"
    },
    "red_flags": [],
    "strengths": [
      "Strong technical background",
      "Relevant industry experience"
    ],
    "gaps": [],
    "recommendation": "Fit",
    "confidence": "High",
    "next_steps": [
      "Proceed to technical interview"
    ]
  },
  "screening_score": 85,
  "red_flags": [],
  "strengths": [...]
}
```

### Screening Categories

- **Qualification Alignment**: Education and certifications match
- **Experience Relevance**: Work experience relevance to position
- **Skill Depth**: Depth and breadth of technical skills
- **Career Progression**: Quality of career trajectory
- **Red Flags**: Concerns like frequent job changes, gaps, etc.

### Scoring

- **Overall Score**: 0-100 based on category scores
- **Penalties**: 5 points per red flag
- **Bonuses**: 2 points per identified strength

### Recommendations

- **Strong Fit**: Score >= 80, no significant concerns
- **Fit**: Score >= 60, minor or no concerns
- **Consider**: Score >= 40, some gaps or concerns
- **Not a Fit**: Score < 40, significant issues

---

## RecommenderAgent

**Location**: `agents/recommender_agent.py`

**Purpose**: Generate final hiring recommendations

### Input

- Extraction result (raw data)
- Analysis result (profile insights)
- Job matches (matching positions)
- Screening result (fit assessment)

### Output

```json
{
  "final_recommendation": {
    "decision": "Recommend",
    "confidence": "High",
    "rationale": "Strong technical skills match with...",
    "key_strengths": [
      "5+ years Python experience",
      "AWS certification"
    ],
    "key_concerns": [],
    "risk_assessment": {
      "overall_risk": "Low",
      "hiring_risk": "Minimal risk",
      "retention_risk": "Standard",
      "performance_risk": "Low"
    },
    "best_fit_position": "Senior Software Engineer at TechCorp",
    "alternative_positions": ["Backend Engineer"],
    "action_items": [
      "Schedule technical interview",
      "Verify AWS certification"
    ],
    "interview_focus_areas": [
      "System design experience",
      "Team leadership"
    ],
    "timeline_recommendation": "Immediate"
  },
  "confidence_level": "High",
  "decision": "Recommend",
  "candidate_summary": {
    "name": "John Doe",
    "experience_level": "Senior",
    "years_of_experience": 5,
    "primary_skills": ["Python", "AWS", "Docker"]
  }
}
```

### Decisions

- **Strong Recommend**: Exceptional fit, high scores, no concerns
- **Recommend**: Good fit, meets requirements
- **Consider**: Adequate fit, needs evaluation
- **Do Not Recommend**: Significant gaps or issues

### Confidence Calculation

Based on:
- Analysis confidence score
- Screening confidence
- Job match quality
- Data completeness

---

## OrchestratorAgent

**Location**: `agents/orchestrator_agent.py`

**Purpose**: Coordinate the entire recruitment pipeline

### Responsibilities

- Manages all sub-agents
- Executes pipeline stages sequentially
- Handles errors and provides recovery
- Saves results to output directory
- Generates processing summary

### Pipeline Stages

1. **Extraction**: ExtractorAgent processes resume
2. **Analysis**: AnalyzerAgent profiles candidate
3. **Matching**: MatcherAgent finds job matches
4. **Screening**: ScreenerAgent evaluates fit
5. **Recommendation**: RecommenderAgent generates final recommendation

### Output Structure

```json
{
  "status": "success",
  "extraction": { ... },
  "analysis": { ... },
  "matching": { ... },
  "screening": { ... },
  "recommendation": { ... },
  "metadata": {
    "file_path": "...",
    "start_time": "...",
    "end_time": "...",
    "processing_time_seconds": 45.2,
    "output_file": "..."
  },
  "errors": []
}
```

### Usage

```python
from agents import OrchestratorAgent

orchestrator = OrchestratorAgent()
results = await orchestrator.process_application("resume.pdf")

# Check status
if results["status"] == "success":
    print("Processing complete!")
    print(orchestrator.get_pipeline_summary(results))
```

---

## Data Flow

### Stage-to-Stage Data Transfer

```
Stage 1: ExtractorAgent
├─ Input: file_path (PDF)
└─ Output: {raw_text, structured_data}
          ↓
Stage 2: AnalyzerAgent
├─ Input: structured_data
└─ Output: {skills_analysis, experience_level, ...}
          ↓
Stage 3: MatcherAgent
├─ Input: analysis_result
└─ Output: {job_matches, total_matches, ...}
          ↓
Stage 4: ScreenerAgent
├─ Input: analysis_result + job_matches
└─ Output: {screening_report, screening_score, ...}
          ↓
Stage 5: RecommenderAgent
├─ Input: extraction + analysis + matches + screening
└─ Output: {final_recommendation, confidence_level, ...}
```

### Data Contracts

Each agent expects specific input formats and guarantees specific output formats. See individual agent documentation above for details.

---

## Error Handling

### Exception Hierarchy

```
ResumeProcessingError (base)
├── ExtractionError
├── AnalysisError
├── MatchingError
├── ScreeningError
└── RecommendationError
```

### Error Recovery

1. **Stage Failure**: If a stage fails, subsequent stages may use fallback data
2. **LLM Failures**: All agents have fallback logic when LLM calls fail
3. **Partial Data**: Agents return available data even if some extraction fails
4. **Logging**: All errors are logged with context for debugging

### Fallback Strategy

Each agent implements `_fallback_*` methods that provide basic functionality when LLM calls fail:

```python
def _fallback_analysis(self, data):
    # Provide basic analysis without LLM
    return {
        "experience_level": self._infer_level(data),
        "years_of_experience": data.get("years_of_experience", 0),
        "_fallback": True
    }
```

---

## Agent Configuration

All agents respect configuration from `config/settings.py`:

- **Ollama Settings**: Model, temperature, max_tokens, timeout
- **Matching Settings**: Thresholds, weights, limits
- **Path Settings**: Input/output directories
- **Debug Settings**: Log levels, verbose mode

---

## Testing Agents

Agents can be tested in isolation:

```python
import asyncio
from agents import ExtractorAgent

async def test_extraction():
    agent = ExtractorAgent()
    result = await agent.process("test_resume.pdf")
    assert result["extraction_status"] == "success"
    assert "structured_data" in result

asyncio.run(test_extraction())
```

---

## Extending Agents

To add a new agent:

1. Create a new file in `agents/` directory
2. Inherit from `BaseAgent`
3. Implement the `process()` method
4. Add to `agents/__init__.py`
5. Update OrchestratorAgent to include new stage

Example:

```python
# agents/new_agent.py
from core.base_agent import BaseAgent

class NewAgent(BaseAgent):
    def __init__(self):
        super().__init__("NewAgent")
    
    async def process(self, input_data):
        # Implementation
        return {"result": "processed"}
```

---

For more information, see the main README.md file.
