"""Job role storage repository.

Provides SQLiteJobRoleStore to persist, update, retrieve, and list job roles.
"""

import json
import sqlite3
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

from src.models import JobRole


class JobRoleStore(ABC):
    """Abstract Repository interface for JobRole storage."""

    @abstractmethod
    def save(self, job_role: JobRole) -> None:
        """Save a new job role.

        Args:
            job_role: The JobRole model to persist.
        """
        pass

    @abstractmethod
    def get(self, job_id: str) -> Optional[JobRole]:
        """Retrieve a job role by its unique ID.

        Args:
            job_id: Unique job string identifier.

        Returns:
            Optional[JobRole]: JobRole model if found, else None.
        """
        pass

    @abstractmethod
    def list_all(self) -> List[JobRole]:
        """List all active job roles.

        Returns:
            List[JobRole]: List of all stored job roles.
        """
        pass

    @abstractmethod
    def update(self, job_role: JobRole) -> None:
        """Update an existing job role definition.

        Args:
            job_role: The JobRole model containing updated data.
        """
        pass


class SQLiteJobRoleStore(JobRoleStore):
    """SQLite concrete repository implementation for JobRoleStore."""

    def __init__(self, db_path: str = "data/jobs.db"):
        """Initialize the store and create the SQLite database/table.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = Path(db_path)
        # Create parent directories if they don't exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Helper to get a connection to the SQLite database."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Initialize database schema on first use and handle schema upgrades."""
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    required_skills TEXT NOT NULL,
                    min_years_experience INTEGER NOT NULL,
                    embedding TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    domain TEXT,
                    required_certifications TEXT,
                    required_education TEXT
                )
                """
            )
            conn.commit()

            # Schema Migration Check: Add columns if they do not exist
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(jobs)")
            columns = [row["name"] for row in cursor.fetchall()]
            
            if "domain" not in columns:
                conn.execute("ALTER TABLE jobs ADD COLUMN domain TEXT")
            if "required_certifications" not in columns:
                conn.execute("ALTER TABLE jobs ADD COLUMN required_certifications TEXT")
            if "required_education" not in columns:
                conn.execute("ALTER TABLE jobs ADD COLUMN required_education TEXT")
            conn.commit()

    def save(self, job_role: JobRole) -> None:
        """Save a new job role to the database."""
        required_skills_json = json.dumps(job_role.required_skills)
        required_certs_json = json.dumps(job_role.required_certifications)
        required_edu_json = json.dumps(job_role.required_education)
        embedding_json = json.dumps(job_role.embedding) if job_role.embedding is not None else None

        with self._get_connection() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO jobs (job_id, title, description, required_skills, min_years_experience, embedding, created_at, updated_at, domain, required_certifications, required_education)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job_role.job_id,
                        job_role.title,
                        job_role.description,
                        required_skills_json,
                        job_role.min_years_experience,
                        embedding_json,
                        job_role.created_at,
                        job_role.updated_at,
                        job_role.domain,
                        required_certs_json,
                        required_edu_json,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as e:
                # If job already exists, let's treat it as an update or raise error
                raise ValueError(f"Job Role with ID {job_role.job_id} already exists.") from e

    def get(self, job_id: str) -> Optional[JobRole]:
        """Retrieve a job role from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return self._row_to_model(row)

    def list_all(self) -> List[JobRole]:
        """List all active job roles stored in SQLite."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM jobs")
            rows = cursor.fetchall()
            return [self._row_to_model(row) for row in rows]

    def update(self, job_role: JobRole) -> None:
        """Update an existing job role in the database."""
        required_skills_json = json.dumps(job_role.required_skills)
        required_certs_json = json.dumps(job_role.required_certifications)
        required_edu_json = json.dumps(job_role.required_education)
        embedding_json = json.dumps(job_role.embedding) if job_role.embedding is not None else None

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE jobs
                SET title = ?, description = ?, required_skills = ?, min_years_experience = ?, embedding = ?, updated_at = ?, domain = ?, required_certifications = ?, required_education = ?
                WHERE job_id = ?
                """,
                (
                    job_role.title,
                    job_role.description,
                    required_skills_json,
                    job_role.min_years_experience,
                    embedding_json,
                    job_role.updated_at,
                    job_role.domain,
                    required_certs_json,
                    required_edu_json,
                    job_role.job_id,
                ),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Job Role with ID {job_role.job_id} not found to update.")
            conn.commit()

    def _row_to_model(self, row: sqlite3.Row) -> JobRole:
        """Map SQLite row back to Pydantic JobRole model."""
        required_skills = json.loads(row["required_skills"])
        embedding = json.loads(row["embedding"]) if row["embedding"] is not None else None

        # Handle potentially missing migration columns gracefully for old databases
        domain = row["domain"] if "domain" in row.keys() else None
        required_certs = json.loads(row["required_certifications"]) if "required_certifications" in row.keys() and row["required_certifications"] else []
        required_edu = json.loads(row["required_education"]) if "required_education" in row.keys() and row["required_education"] else []

        return JobRole(
            job_id=row["job_id"],
            title=row["title"],
            description=row["description"],
            required_skills=required_skills,
            min_years_experience=row["min_years_experience"],
            embedding=embedding,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            domain=domain,
            domain_id=domain,
            required_certifications=required_certs,
            required_education=required_edu,
        )
