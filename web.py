"""Web Interface for AI Recruiter Agency.

This module provides a Streamlit web interface for uploading resumes,
viewing analysis results, and managing job listings.

Usage:
    streamlit run web.py

Or with specific port:
    streamlit run web.py --server.port 8501
"""

import asyncio
import sys
from pathlib import Path

import streamlit as st
from streamlit_option_menu import option_menu

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from agents import OrchestratorAgent
from config import settings
from core.logger import setup_logger, get_logger
from database import JobDatabase

# Setup logging
setup_logger(log_to_file=True, log_to_console=False)
logger = get_logger(__name__)

# Page configuration
st.set_page_config(
    page_title="AI Recruiter Agency",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
<style>
    .main {
        padding: 2rem;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fff3cd;
        border: 1px solid #ffeeba;
        color: #856404;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #dee2e6;
    }
</style>
""",
    unsafe_allow_html=True,
)


def init_session_state():
    """Initialize Streamlit session state."""
    if "results" not in st.session_state:
        st.session_state.results = None
    if "processing" not in st.session_state:
        st.session_state.processing = False
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = OrchestratorAgent()
    if "db" not in st.session_state:
        st.session_state.db = JobDatabase()


def render_sidebar():
    """Render sidebar navigation."""
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/000000/resume.png", width=80)
        st.title("AI Recruiter")
        st.markdown("---")

        selected = option_menu(
            menu_title="Navigation",
            options=["Upload Resume", "View Results", "Job Database", "About"],
            icons=["cloud-upload", "clipboard-data", "briefcase", "info-circle"],
            menu_icon="cast",
            default_index=0,
        )

        st.markdown("---")
        st.markdown("### Status")

        if st.session_state.results:
            st.success("✅ Resume Processed")
        else:
            st.info("⏳ Waiting for upload")

        return selected


def render_upload_page():
    """Render resume upload page."""
    st.title("📄 Upload Resume")
    st.markdown("Upload a PDF resume to analyze and match with job positions.")

    uploaded_file = st.file_uploader(
        "Choose a PDF file", type=["pdf"], help="Upload a resume in PDF format"
    )

    if uploaded_file is not None:
        # Save uploaded file
        temp_path = Path(settings.paths.temp) / uploaded_file.name
        temp_path.parent.mkdir(parents=True, exist_ok=True)

        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getvalue())

        st.success(f"File uploaded: {uploaded_file.name}")

        # Process button
        if st.button("🚀 Analyze Resume", key="process_btn"):
            with st.spinner("Processing resume... This may take a minute."):
                try:
                    # Run pipeline
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    results = loop.run_until_complete(
                        st.session_state.orchestrator.process_application(
                            str(temp_path)
                        )
                    )
                    loop.close()

                    st.session_state.results = results

                    if results["status"] == "success":
                        st.success(
                            "✅ Analysis complete! View results in 'View Results' tab."
                        )
                    else:
                        st.error("❌ Processing failed. Check logs for details.")

                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    logger.exception("Error processing resume")


def render_results_page():
    """Render results view page."""
    st.title("📊 Analysis Results")

    if not st.session_state.results:
        st.info("👆 Upload a resume first to see results here.")
        return

    results = st.session_state.results

    # Check for errors
    if results["status"] != "success":
        st.error("Processing failed. Please try again.")
        if results.get("errors"):
            for error in results["errors"]:
                st.error(f"- {error}")
        return

    # Create tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "📋 Summary",
            "🔍 Analysis",
            "💼 Job Matches",
            "✅ Screening",
            "🎯 Recommendation",
        ]
    )

    with tab1:
        render_summary_tab(results)

    with tab2:
        render_analysis_tab(results)

    with tab3:
        render_matching_tab(results)

    with tab4:
        render_screening_tab(results)

    with tab5:
        render_recommendation_tab(results)


def render_summary_tab(results):
    """Render summary tab."""
    st.header("Executive Summary")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        candidate_name = (
            results["extraction"].get("structured_data", {}).get("name", "Unknown")
        )
        st.metric("Candidate", candidate_name)

    with col2:
        exp_level = results["analysis"].get("experience_level", "Unknown")
        st.metric("Experience Level", exp_level)

    with col3:
        years_exp = results["analysis"].get("years_of_experience", "Unknown")
        st.metric("Years Experience", years_exp)

    with col4:
        decision = results["recommendation"].get("decision", "Unknown")
        st.metric("Recommendation", decision)

    st.markdown("---")

    # Top match
    matches = results["matching"].get("job_matches", [])
    if matches:
        top_match = matches[0]
        st.subheader("🏆 Top Job Match")

        col1, col2 = st.columns([2, 1])
        with col1:
            st.markdown(f"**{top_match.get('title')}**")
            st.markdown(
                f"📍 {top_match.get('company')} - {top_match.get('location', 'Remote')}"
            )
            st.markdown(f"💰 {top_match.get('salary_range', 'Not specified')}")

        with col2:
            match_score = top_match.get("match_score", 0)
            st.metric("Match Score", f"{match_score:.0f}%")

    # Processing info
    st.markdown("---")
    st.caption(
        f"Processing time: {results['metadata'].get('processing_time_seconds', 0):.2f} seconds"
    )
    if results["metadata"].get("output_file"):
        st.caption(f"Results saved to: {results['metadata']['output_file']}")


def render_analysis_tab(results):
    """Render analysis tab."""
    st.header("Candidate Profile Analysis")

    analysis = results["analysis"]

    # Skills
    st.subheader("🛠️ Technical Skills")
    skills_analysis = analysis.get("skills_analysis", {})
    technical_skills = skills_analysis.get("technical_skills", [])

    if technical_skills:
        # Display as tags
        skill_cols = st.columns(4)
        for i, skill in enumerate(technical_skills[:20]):
            with skill_cols[i % 4]:
                st.markdown(
                    f"<span style='background-color: #e9ecef; padding: 0.3em 0.6em; border-radius: 0.3em; margin: 0.2em; display: inline-block;'>{skill}</span>",
                    unsafe_allow_html=True,
                )

    # Skill categories
    categories = skills_analysis.get("skill_categories", {})
    if categories:
        st.subheader("📊 Skill Categories")
        for category, skills in categories.items():
            if skills:
                with st.expander(
                    f"{category.replace('_', ' ').title()} ({len(skills)} skills)"
                ):
                    st.write(", ".join(skills))

    # Career info
    st.subheader("📈 Career Information")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Experience Level", analysis.get("experience_level", "Unknown"))
    with col2:
        st.metric("Years of Experience", analysis.get("years_of_experience", "Unknown"))
    with col3:
        st.metric("Education Level", analysis.get("education_level", "Unknown"))

    # Key achievements
    achievements = analysis.get("key_achievements", [])
    if achievements:
        st.subheader("🏆 Key Achievements")
        for achievement in achievements[:5]:
            st.markdown(f"- {achievement}")

    # Domain expertise
    domains = analysis.get("domain_expertise", [])
    if domains:
        st.subheader("🎯 Domain Expertise")
        st.write(", ".join(domains))


def render_matching_tab(results):
    """Render job matching tab."""
    st.header("Job Matching Results")

    matches = results["matching"].get("job_matches", [])
    total_matches = results["matching"].get("total_matches", 0)

    if not matches:
        st.warning("No matching jobs found.")
        return

    st.success(f"Found {total_matches} matching job(s)")

    # Display each match
    for i, match in enumerate(matches, 1):
        with st.expander(
            f"{i}. {match.get('title')} at {match.get('company')} - {match.get('match_score', 0):.0f}% match"
        ):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**Location:** {match.get('location', 'Remote')}")
                st.markdown(f"**Type:** {match.get('type', 'Full-time')}")
                st.markdown(
                    f"**Experience Level:** {match.get('experience_level', 'Not specified')}"
                )
                st.markdown(f"**Salary:** {match.get('salary_range', 'Not specified')}")

                if match.get("description"):
                    st.markdown(f"**Description:** {match.get('description')}")

            with col2:
                st.metric("Overall Match", f"{match.get('match_score', 0):.0f}%")
                st.metric("Skill Match", f"{match.get('skill_match_score', 0):.0f}%")
                st.metric(
                    "Experience Match", f"{match.get('experience_match_score', 0):.0f}%"
                )

            # Matched skills
            matched = match.get("matched_skills", [])
            if matched:
                st.markdown("**✅ Matched Skills:** " + ", ".join(matched))

            # Missing skills
            missing = match.get("missing_skills", [])
            if missing:
                st.markdown("**❌ Missing Skills:** " + ", ".join(missing))


def render_screening_tab(results):
    """Render screening tab."""
    st.header("Candidate Screening")

    screening = results["screening"]
    screening_report = screening.get("screening_report", {})

    # Overall score
    score = screening.get("screening_score", 0)

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Screening Score", f"{score}/100")
    with col2:
        rec = screening_report.get("recommendation", "Unknown")
        st.metric("Screening Recommendation", rec)

    # Assessment categories
    st.subheader("📊 Assessment Breakdown")

    categories = [
        ("Qualification Alignment", "qualification_alignment"),
        ("Experience Relevance", "experience_relevance"),
        ("Skill Depth", "skill_depth"),
        ("Career Progression", "career_progression"),
    ]

    cols = st.columns(2)
    for i, (label, key) in enumerate(categories):
        category = screening_report.get(key, {})
        cat_score = category.get("score", 0)
        cat_assessment = category.get("assessment", "No assessment available")

        with cols[i % 2]:
            st.markdown(f"**{label}:** {cat_score}/100")
            st.caption(cat_assessment)

    # Red flags
    red_flags = screening.get("red_flags", [])
    if red_flags:
        st.subheader("⚠️ Red Flags")
        for flag in red_flags:
            st.warning(flag)

    # Strengths
    strengths = screening.get("strengths", [])
    if strengths:
        st.subheader("✅ Strengths")
        for strength in strengths:
            st.success(strength)

    # Overall assessment
    assessment = screening_report.get("overall_assessment", "")
    if assessment:
        st.subheader("📝 Overall Assessment")
        st.markdown(assessment)


def render_recommendation_tab(results):
    """Render recommendation tab."""
    st.header("Final Recommendation")

    recommendation = results["recommendation"]
    final_rec = recommendation.get("final_recommendation", {})

    # Decision
    decision = final_rec.get("decision", "Unknown")
    confidence = recommendation.get("confidence_level", "Unknown")

    # Color-code decision
    if decision == "Strong Recommend":
        st.success(f"## 🌟 {decision}")
    elif decision == "Recommend":
        st.success(f"## ✅ {decision}")
    elif decision == "Consider":
        st.warning(f"## 🤔 {decision}")
    else:
        st.error(f"## ❌ {decision}")

    st.metric("Confidence Level", confidence)

    # Rationale
    rationale = final_rec.get("rationale", "")
    if rationale:
        st.subheader("📖 Rationale")
        st.markdown(rationale)

    # Key strengths and concerns
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("💪 Key Strengths")
        strengths = final_rec.get("key_strengths", [])
        if strengths:
            for strength in strengths:
                st.markdown(f"- {strength}")
        else:
            st.caption("No specific strengths identified")

    with col2:
        st.subheader("⚠️ Key Concerns")
        concerns = final_rec.get("key_concerns", [])
        if concerns:
            for concern in concerns:
                st.markdown(f"- {concern}")
        else:
            st.caption("No specific concerns identified")

    # Risk assessment
    risk = final_rec.get("risk_assessment", {})
    if risk:
        st.subheader("🎲 Risk Assessment")

        risk_level = risk.get("overall_risk", "Unknown")
        if risk_level == "Low":
            st.success(f"**Overall Risk:** {risk_level}")
        elif risk_level == "Medium":
            st.warning(f"**Overall Risk:** {risk_level}")
        else:
            st.error(f"**Overall Risk:** {risk_level}")

        for key, value in risk.items():
            if key != "overall_risk":
                st.markdown(f"- **{key.replace('_', ' ').title()}:** {value}")

    # Action items
    actions = final_rec.get("action_items", [])
    if actions:
        st.subheader("📋 Recommended Next Steps")
        for i, action in enumerate(actions, 1):
            st.markdown(f"{i}. {action}")

    # Interview focus areas
    focus_areas = final_rec.get("interview_focus_areas", [])
    if focus_areas:
        st.subheader("🎯 Interview Focus Areas")
        for area in focus_areas:
            st.markdown(f"- {area}")


def render_database_page():
    """Render job database page."""
    st.title("💼 Job Database")

    # Get all jobs
    try:
        jobs = st.session_state.db.get_all_jobs()

        if not jobs:
            st.info("No jobs in database yet.")
            return

        st.success(f"Total jobs in database: {len(jobs)}")

        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            exp_levels = list(set(j.get("experience_level", "Unknown") for j in jobs))
            selected_level = st.selectbox(
                "Filter by Experience Level", ["All"] + exp_levels
            )

        with col2:
            job_types = list(set(j.get("type", "Unknown") for j in jobs))
            selected_type = st.selectbox("Filter by Job Type", ["All"] + job_types)

        # Apply filters
        filtered_jobs = jobs
        if selected_level != "All":
            filtered_jobs = [
                j for j in filtered_jobs if j.get("experience_level") == selected_level
            ]
        if selected_type != "All":
            filtered_jobs = [j for j in filtered_jobs if j.get("type") == selected_type]

        # Display jobs
        st.markdown(f"Showing {len(filtered_jobs)} job(s)")

        for job in filtered_jobs:
            with st.expander(f"{job.get('title')} at {job.get('company')}"):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"**Location:** {job.get('location', 'Remote')}")
                    st.markdown(f"**Type:** {job.get('type', 'Full-time')}")
                    st.markdown(
                        f"**Experience:** {job.get('experience_level', 'Not specified')}"
                    )
                    st.markdown(
                        f"**Salary:** {job.get('salary_range', 'Not specified')}"
                    )

                    if job.get("description"):
                        st.markdown(f"**Description:** {job.get('description')}")

                with col2:
                    if job.get("requirements"):
                        req_count = len(job.get("requirements", []))
                        st.metric("Requirements", req_count)
                    if job.get("benefits"):
                        ben_count = len(job.get("benefits", []))
                        st.metric("Benefits", ben_count)

                # Requirements
                requirements = job.get("requirements", [])
                if requirements:
                    st.markdown("**Requirements:**")
                    st.markdown(", ".join(requirements))

                # Benefits
                benefits = job.get("benefits", [])
                if benefits:
                    st.markdown("**Benefits:**")
                    st.markdown(", ".join(benefits))

    except Exception as e:
        st.error(f"Error loading database: {str(e)}")


def render_about_page():
    """Render about page."""
    st.title("ℹ️ About AI Recruiter Agency")

    st.markdown("""
    ## Overview
    
    AI Recruiter Agency is an intelligent recruitment analysis system that uses
    AI agents to process resumes, analyze candidate profiles, match them with job
    positions, and provide hiring recommendations.
    
    ## How It Works
    
    The system uses a multi-agent pipeline:
    
    1. **Extractor Agent**: Extracts text and structured data from PDF resumes
    2. **Analyzer Agent**: Analyzes candidate skills, experience, and qualifications
    3. **Matcher Agent**: Matches candidates with job positions from the database
    4. **Screener Agent**: Screens candidates for fit and identifies red flags
    5. **Recommender Agent**: Generates final hiring recommendations
    
    ## Technology Stack
    
    - **LLM**: Ollama (OpenAI-compatible API)
    - **PDF Processing**: pdfminer.six
    - **Database**: SQLite
    - **Web UI**: Streamlit
    - **Language**: Python 3.8+
    
    ## Configuration
    
    The system can be configured via environment variables or `.env` file:
    
    - `OLLAMA_BASE_URL`: Ollama server URL
    - `OLLAMA_MODEL`: LLM model to use
    - `RUN_MODE`: cli, web, or api
    - `DATABASE_PATH`: SQLite database location
    
    ## Support
    
    For issues and questions, please refer to the README.md or project documentation.
    """)

    st.markdown("---")
    st.caption("AI Recruiter Agency v2.0.0")


def main():
    """Main entry point for web interface."""
    # Initialize session state
    init_session_state()

    # Render sidebar
    selected_page = render_sidebar()

    # Render selected page
    if selected_page == "Upload Resume":
        render_upload_page()
    elif selected_page == "View Results":
        render_results_page()
    elif selected_page == "Job Database":
        render_database_page()
    elif selected_page == "About":
        render_about_page()


if __name__ == "__main__":
    main()
