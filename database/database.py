"""SQLite database management for job listings.

This module provides the JobDatabase class for managing job listings
in a SQLite database. It supports:
- Database initialization with schema
- CRUD operations for jobs
- JSON serialization for complex fields
- Skill-based job search

Usage:
    from database import JobDatabase

    db = JobDatabase()
    db.init_database()

    # Add a job
    job_id = db.add_job({
        "title": "Software Engineer",
        "company": "TechCorp",
        "skills": ["Python", "JavaScript"],
        ...
    })

    # Search jobs
    jobs = db.search_jobs(skills=["Python"], experience_level="Senior")
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import settings
from core.logger import get_logger

logger = get_logger(__name__)


class JobDatabase:
    """SQLite database manager for job listings.

    This class provides methods for managing job listings in a SQLite
    database. It handles connection management, schema initialization,
    and CRUD operations with JSON serialization support.

    Attributes:
        db_path: Path to SQLite database file
        schema_path: Path to SQL schema file
        connection: SQLite connection object

    Example:
        >>> db = JobDatabase()
        >>> db.init_database()
        >>> jobs = db.get_all_jobs()
        >>> print(f"Found {len(jobs)} jobs")
    """

    def __init__(
        self, db_path: Optional[str] = None, schema_path: Optional[str] = None
    ):
        """Initialize database manager.

        Args:
            db_path: Path to SQLite database. Defaults to settings.database.path.
            schema_path: Path to schema SQL file. Defaults to settings.database.schema_path.
        """
        self.db_path = db_path or settings.database.path
        self.schema_path = schema_path or settings.database.schema_path
        self.connection: Optional[sqlite3.Connection] = None

        # Ensure directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"JobDatabase initialized with db_path: {self.db_path}")

    def connect(self) -> sqlite3.Connection:
        """Establish database connection.

        Returns:
            SQLite connection object.

        Raises:
            sqlite3.Error: If connection fails.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            self.connection = conn
            return conn
        except sqlite3.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.debug("Database connection closed")

    def init_database(self) -> None:
        """Initialize database with schema.

        This method creates the database file if it doesn't exist
        and applies the schema from the schema file.
        """
        try:
            conn = self.connect()

            # Check if schema file exists
            schema_file = Path(self.schema_path)
            if schema_file.exists():
                with open(schema_file, "r") as f:
                    schema_sql = f.read()
                conn.executescript(schema_sql)
                logger.info("Database schema applied successfully")
            else:
                # Create default schema
                self._create_default_schema(conn)
                logger.info("Default database schema created")

            conn.commit()

            # Seed with sample data if enabled
            if settings.database.seed_data:
                self._seed_sample_data(conn)

        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
        finally:
            self.close()

    def _create_default_schema(self, conn: sqlite3.Connection) -> None:
        """Create default database schema.

        Args:
            conn: Active database connection.
        """
        schema = """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            type TEXT,
            experience_level TEXT,
            salary_range TEXT,
            description TEXT,
            requirements TEXT,
            benefits TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_jobs_experience ON jobs(experience_level);
        CREATE INDEX IF NOT EXISTS idx_jobs_type ON jobs(type);
        """
        conn.executescript(schema)

    def _seed_sample_data(self, conn: sqlite3.Connection) -> None:
        """Seed database with sample job listings.

        Args:
            conn: Active database connection.
        """
        # Check if data already exists
        cursor = conn.execute("SELECT COUNT(*) FROM jobs")
        count = cursor.fetchone()[0]

        if count > 0:
            logger.debug(f"Database already contains {count} jobs, skipping seed")
            return

        sample_jobs = [
            {
                "title": "Senior Software Engineer",
                "company": "TechCorp",
                "location": "Remote",
                "type": "Full-time",
                "experience_level": "Senior",
                "salary_range": "$120k - $160k",
                "description": "Lead development of scalable web applications",
                "requirements": json.dumps(
                    ["Python", "JavaScript", "AWS", "Docker", "Kubernetes"]
                ),
                "benefits": json.dumps(
                    ["Health Insurance", "401k", "Remote Work", "Flexible Hours"]
                ),
            },
            {
                "title": "Data Scientist",
                "company": "DataCo",
                "location": "New York, NY",
                "type": "Full-time",
                "experience_level": "Mid-level",
                "salary_range": "$100k - $140k",
                "description": "Analyze complex datasets and build ML models",
                "requirements": json.dumps(
                    ["Python", "SQL", "Machine Learning", "Statistics", "TensorFlow"]
                ),
                "benefits": json.dumps(
                    ["Health Insurance", "Stock Options", "Professional Development"]
                ),
            },
            {
                "title": "Frontend Developer",
                "company": "WebTech",
                "location": "Remote",
                "type": "Full-time",
                "experience_level": "Mid-level",
                "salary_range": "$90k - $120k",
                "description": "Build modern React applications",
                "requirements": json.dumps(
                    ["JavaScript", "React", "TypeScript", "CSS", "HTML"]
                ),
                "benefits": json.dumps(
                    ["Remote Work", "Conference Budget", "Health Insurance"]
                ),
            },
            {
                "title": "DevOps Engineer",
                "company": "CloudSys",
                "location": "San Francisco, CA",
                "type": "Full-time",
                "experience_level": "Senior",
                "salary_range": "$130k - $170k",
                "description": "Manage cloud infrastructure and CI/CD pipelines",
                "requirements": json.dumps(
                    ["AWS", "Azure", "Docker", "Kubernetes", "Terraform", "Jenkins"]
                ),
                "benefits": json.dumps(
                    ["Health Insurance", "401k", "Gym Membership", "Remote Work"]
                ),
            },
            {
                "title": "Product Manager",
                "company": "ProductHub",
                "location": "Austin, TX",
                "type": "Full-time",
                "experience_level": "Senior",
                "salary_range": "$110k - $150k",
                "description": "Lead product strategy and roadmap",
                "requirements": json.dumps(
                    [
                        "Product Strategy",
                        "Agile",
                        "Data Analysis",
                        "Communication",
                        "Leadership",
                    ]
                ),
                "benefits": json.dumps(
                    ["Health Insurance", "Stock Options", "Flexible PTO"]
                ),
            },
            {
                "title": "UX Designer",
                "company": "DesignCo",
                "location": "Seattle, WA",
                "type": "Full-time",
                "experience_level": "Mid-level",
                "salary_range": "$85k - $115k",
                "description": "Design intuitive user experiences",
                "requirements": json.dumps(
                    [
                        "Figma",
                        "Adobe XD",
                        "User Research",
                        "Prototyping",
                        "Design Systems",
                    ]
                ),
                "benefits": json.dumps(
                    ["Health Insurance", "Creative Tools Budget", "Remote Work"]
                ),
            },
            {
                "title": "Backend Engineer",
                "company": "ServerTech",
                "location": "Remote",
                "type": "Full-time",
                "experience_level": "Mid-level",
                "salary_range": "$100k - $135k",
                "description": "Build scalable backend services",
                "requirements": json.dumps(
                    ["Python", "Java", "Go", "PostgreSQL", "Redis", "gRPC"]
                ),
                "benefits": json.dumps(
                    ["Remote Work", "Home Office Budget", "Health Insurance"]
                ),
            },
            {
                "title": "Machine Learning Engineer",
                "company": "AI Labs",
                "location": "Boston, MA",
                "type": "Full-time",
                "experience_level": "Senior",
                "salary_range": "$140k - $180k",
                "description": "Deploy and scale ML models in production",
                "requirements": json.dumps(
                    ["Python", "TensorFlow", "PyTorch", "MLOps", "Kubernetes", "AWS"]
                ),
                "benefits": json.dumps(
                    [
                        "Health Insurance",
                        "Research Budget",
                        "Conference Travel",
                        "Stock Options",
                    ]
                ),
            },
            {
                "title": "Full Stack Developer",
                "company": "StartupXYZ",
                "location": "Denver, CO",
                "type": "Full-time",
                "experience_level": "Mid-level",
                "salary_range": "$95k - $125k",
                "description": "Build end-to-end features for fast-growing startup",
                "requirements": json.dumps(
                    ["JavaScript", "React", "Node.js", "MongoDB", "AWS"]
                ),
                "benefits": json.dumps(
                    ["Equity", "Flexible Hours", "Remote Work", "Health Insurance"]
                ),
            },
            {
                "title": "Security Engineer",
                "company": "SecureNet",
                "location": "Remote",
                "type": "Full-time",
                "experience_level": "Senior",
                "salary_range": "$125k - $165k",
                "description": "Ensure security of cloud infrastructure",
                "requirements": json.dumps(
                    ["Security", "AWS", "Penetration Testing", "Compliance", "SIEM"]
                ),
                "benefits": json.dumps(
                    ["Remote Work", "Security Cert Budget", "Health Insurance", "401k"]
                ),
            },
        ]

        for job in sample_jobs:
            self._insert_job(conn, job)

        logger.info(f"Seeded database with {len(sample_jobs)} sample jobs")

    def _insert_job(self, conn: sqlite3.Connection, job: Dict[str, Any]) -> int:
        """Insert a single job into database.

        Args:
            conn: Active database connection.
            job: Job data dictionary.

        Returns:
            ID of the inserted job.
        """
        columns = list(job.keys())
        placeholders = ", ".join(["?" for _ in columns])
        columns_str = ", ".join(columns)

        sql = f"INSERT INTO jobs ({columns_str}) VALUES ({placeholders})"
        cursor = conn.execute(sql, list(job.values()))
        return cursor.lastrowid

    def add_job(self, job_data: Dict[str, Any]) -> int:
        """Add a new job to the database.

        Args:
            job_data: Dictionary containing job information.
                Required fields: title, company
                Optional fields: location, type, experience_level, salary_range,
                                 description, requirements (list), benefits (list)

        Returns:
            ID of the newly created job.

        Example:
            >>> job_id = db.add_job({
            ...     "title": "Python Developer",
            ...     "company": "TechCo",
            ...     "requirements": ["Python", "Django"]
            ... })
        """
        try:
            conn = self.connect()

            # Convert lists to JSON strings
            if "requirements" in job_data and isinstance(
                job_data["requirements"], list
            ):
                job_data["requirements"] = json.dumps(job_data["requirements"])
            if "benefits" in job_data and isinstance(job_data["benefits"], list):
                job_data["benefits"] = json.dumps(job_data["benefits"])

            job_id = self._insert_job(conn, job_data)
            conn.commit()

            logger.info(f"Added job '{job_data.get('title')}' with ID {job_id}")
            return job_id

        except Exception as e:
            logger.error(f"Failed to add job: {e}")
            raise
        finally:
            self.close()

    def get_all_jobs(self) -> List[Dict[str, Any]]:
        """Retrieve all jobs from database.

        Returns:
            List of job dictionaries.
        """
        try:
            conn = self.connect()
            cursor = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC")
            rows = cursor.fetchall()

            jobs = []
            for row in rows:
                job = dict(row)
                # Parse JSON fields
                if job.get("requirements"):
                    try:
                        job["requirements"] = json.loads(job["requirements"])
                    except json.JSONDecodeError:
                        job["requirements"] = []
                if job.get("benefits"):
                    try:
                        job["benefits"] = json.loads(job["benefits"])
                    except json.JSONDecodeError:
                        job["benefits"] = []
                jobs.append(job)

            return jobs

        except Exception as e:
            logger.error(f"Failed to retrieve jobs: {e}")
            raise
        finally:
            self.close()

    def search_jobs(
        self,
        skills: Optional[List[str]] = None,
        experience_level: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Search jobs based on skills and experience level.

        Args:
            skills: List of skills to match.
            experience_level: Experience level to filter by (Junior, Mid-level, Senior).
            limit: Maximum number of results to return.

        Returns:
            List of matching job dictionaries.

        Example:
            >>> jobs = db.search_jobs(
            ...     skills=["Python", "AWS"],
            ...     experience_level="Senior",
            ...     limit=5
            ... )
        """
        try:
            conn = self.connect()

            # Build query
            query = "SELECT * FROM jobs WHERE 1=1"
            params = []

            if experience_level:
                query += " AND experience_level = ?"
                params.append(experience_level)

            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

            jobs = []
            for row in rows:
                job = dict(row)
                # Parse JSON fields
                if job.get("requirements"):
                    try:
                        job["requirements"] = json.loads(job["requirements"])
                    except json.JSONDecodeError:
                        job["requirements"] = []
                if job.get("benefits"):
                    try:
                        job["benefits"] = json.loads(job["benefits"])
                    except json.JSONDecodeError:
                        job["benefits"] = []
                jobs.append(job)

            # If skills provided, calculate match scores and sort
            if skills:
                jobs = self._calculate_match_scores(jobs, skills)
                jobs.sort(key=lambda x: x.get("match_score", 0), reverse=True)

            logger.debug(f"Found {len(jobs)} jobs matching criteria")
            return jobs[:limit]

        except Exception as e:
            logger.error(f"Failed to search jobs: {e}")
            raise
        finally:
            self.close()

    def _calculate_match_scores(
        self, jobs: List[Dict[str, Any]], candidate_skills: List[str]
    ) -> List[Dict[str, Any]]:
        """Calculate match scores for jobs based on candidate skills.

        Args:
            jobs: List of job dictionaries.
            candidate_skills: List of candidate skills.

        Returns:
            Jobs with match_score field added.
        """
        candidate_skills_lower = [s.lower() for s in candidate_skills]

        for job in jobs:
            job_requirements = job.get("requirements", [])
            if not job_requirements:
                job["match_score"] = 0.0
                continue

            # Calculate overlap
            matched = 0
            for req in job_requirements:
                req_lower = req.lower()
                if any(
                    req_lower in cs or cs in req_lower for cs in candidate_skills_lower
                ):
                    matched += 1

            score = (matched / len(job_requirements)) * 100
            job["match_score"] = round(score, 1)

        return jobs

    def get_job_by_id(self, job_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific job by ID.

        Args:
            job_id: Job ID to retrieve.

        Returns:
            Job dictionary or None if not found.
        """
        try:
            conn = self.connect()
            cursor = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()

            if row:
                job = dict(row)
                # Parse JSON fields
                if job.get("requirements"):
                    try:
                        job["requirements"] = json.loads(job["requirements"])
                    except json.JSONDecodeError:
                        job["requirements"] = []
                if job.get("benefits"):
                    try:
                        job["benefits"] = json.loads(job["benefits"])
                    except json.JSONDecodeError:
                        job["benefits"] = []
                return job
            return None

        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            raise
        finally:
            self.close()

    def update_job(self, job_id: int, job_data: Dict[str, Any]) -> bool:
        """Update an existing job.

        Args:
            job_id: ID of job to update.
            job_data: Dictionary with updated job data.

        Returns:
            True if update successful, False otherwise.
        """
        try:
            conn = self.connect()

            # Convert lists to JSON strings
            if "requirements" in job_data and isinstance(
                job_data["requirements"], list
            ):
                job_data["requirements"] = json.dumps(job_data["requirements"])
            if "benefits" in job_data and isinstance(job_data["benefits"], list):
                job_data["benefits"] = json.dumps(job_data["benefits"])

            # Add updated_at timestamp
            job_data["updated_at"] = datetime.now().isoformat()

            # Build update query
            columns = list(job_data.keys())
            set_clause = ", ".join([f"{col} = ?" for col in columns])
            values = list(job_data.values()) + [job_id]

            sql = f"UPDATE jobs SET {set_clause} WHERE id = ?"
            cursor = conn.execute(sql, values)
            conn.commit()

            success = cursor.rowcount > 0
            if success:
                logger.info(f"Updated job {job_id}")
            else:
                logger.warning(f"Job {job_id} not found for update")

            return success

        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            raise
        finally:
            self.close()

    def delete_job(self, job_id: int) -> bool:
        """Delete a job from the database.

        Args:
            job_id: ID of job to delete.

        Returns:
            True if deletion successful, False otherwise.
        """
        try:
            conn = self.connect()
            cursor = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            conn.commit()

            success = cursor.rowcount > 0
            if success:
                logger.info(f"Deleted job {job_id}")
            else:
                logger.warning(f"Job {job_id} not found for deletion")

            return success

        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            raise
        finally:
            self.close()
