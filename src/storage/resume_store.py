"""Resume features storage repository.

Provides FilesystemResumeStore to serialize and persist extracted candidate feature sets
to local JSON files.
"""

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from src.models import FeatureSet


class ResumeStore(ABC):
    """Abstract Repository interface for FeatureSet storage."""

    @abstractmethod
    def save(self, feature_set: FeatureSet) -> None:
        """Save a new resume feature set.

        Args:
            feature_set: The FeatureSet model to persist.
        """
        pass

    @abstractmethod
    def get(self, resume_id: str) -> Optional[FeatureSet]:
        """Retrieve a resume feature set by its unique ID.

        Args:
            resume_id: Unique resume string identifier.

        Returns:
            Optional[FeatureSet]: FeatureSet model if found, else None.
        """
        pass


class FilesystemResumeStore(ResumeStore):
    """Filesystem concrete repository implementation serializing FeatureSet to JSON."""

    def __init__(self, base_dir: str = "data/resumes/"):
        """Initialize the store directory.

        Args:
            base_dir: Directory path under which JSON files will be written.
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, resume_id: str) -> Path:
        """Helper to get the local JSON file path for a resume ID."""
        return self.base_dir / f"{resume_id}.json"

    def save(self, feature_set: FeatureSet) -> None:
        """Save the FeatureSet as a JSON file on disk."""
        path = self._get_file_path(feature_set.resume_id)
        
        # Serialize Pydantic model to dict and write
        try:
            with path.open("w", encoding="utf-8") as f:
                json.dump(feature_set.model_dump(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise IOError(f"Failed to save FeatureSet for resume '{feature_set.resume_id}': {str(e)}") from e

    def get(self, resume_id: str) -> Optional[FeatureSet]:
        """Retrieve and parse the FeatureSet from a JSON file on disk."""
        path = self._get_file_path(resume_id)
        if not path.exists():
            return None

        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return FeatureSet.model_validate(data)
        except Exception as e:
            raise IOError(f"Failed to read FeatureSet for resume '{resume_id}': {str(e)}") from e
