"""FAISS vector search indexing.

Provides FAISSIndex to perform fast approximate nearest neighbor search over job description embeddings.
"""

import json
from pathlib import Path
from typing import List, Optional

import faiss
import numpy as np

from src.models import JobRole


class FAISSIndex:
    """FAISS wrapper for vector similarity index operations on Job Roles."""

    def __init__(self, index_path: str = "data/faiss.index"):
        """Initialize the FAISSIndex.

        Args:
            index_path: Local path where binary index is saved.
        """
        self.index_path = Path(index_path)
        self.index: Optional[faiss.IndexFlatIP] = None
        self.job_ids: List[str] = []

    def build(self, job_roles: List[JobRole]) -> None:
        """Build the FAISS Index from a list of job roles containing embeddings.

        Args:
            job_roles: List of job roles to index.
        """
        # Filter roles that have valid embeddings
        valid_roles = [j for j in job_roles if j.embedding is not None and len(j.embedding) > 0]
        if not valid_roles:
            self.index = None
            self.job_ids = []
            return

        self.job_ids = [j.job_id for j in valid_roles]
        
        # Compile embeddings into a 2D numpy float32 array
        embeddings_list = [j.embedding for j in valid_roles]
        embeddings_np = np.array(embeddings_list, dtype=np.float32)

        # Normalize vectors for cosine similarity (Inner Product flat index)
        # Cosine similarity is identical to Inner Product when vectors are L2-normalized.
        norms = np.linalg.norm(embeddings_np, axis=1, keepdims=True)
        norms[norms == 0] = 1e-12  # avoid division by zero
        normalized_embeddings = embeddings_np / norms

        dim = normalized_embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(normalized_embeddings)

    def search(self, query_vector: List[float], top_k: int = 10) -> List[str]:
        """Query the index and return a ranked list of unique job IDs.

        Args:
            query_vector: Dense vector representation of query resume.
            top_k: Number of nearest matches to return.

        Returns:
            List[str]: Ranked job role IDs.
        """
        if self.index is None or not self.job_ids:
            return []

        # Convert query vector to 2D numpy float32 array
        query_np = np.array([query_vector], dtype=np.float32)

        # Normalize query vector
        norm = np.linalg.norm(query_np)
        if norm > 0:
            query_np = query_np / norm

        # Limit top_k to size of index
        k = min(top_k, len(self.job_ids))
        if k <= 0:
            return []

        distances, indices = self.index.search(query_np, k)

        results = []
        for idx in indices[0]:
            # -1 is FAISS placeholder if not enough neighbors are found
            if idx != -1 and idx < len(self.job_ids):
                results.append(self.job_ids[idx])

        return results

    def save(self, path: Optional[str] = None) -> None:
        """Persist FAISS index and map to disk.

        Args:
            path: Target directory/file path. If None, use default index_path.
        """
        if path is None:
            path = str(self.index_path)

        path_obj = Path(path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)

        if self.index is not None:
            # Save binary index
            faiss.write_index(self.index, str(path_obj))
            
            # Save mapping list
            map_path = path_obj.with_suffix(".map.json")
            with map_path.open("w", encoding="utf-8") as f:
                json.dump(self.job_ids, f, indent=2)

    def load(self, path: Optional[str] = None) -> None:
        """Load FAISS index and mapping list from disk.

        Args:
            path: Source directory/file path. If None, use default index_path.
        """
        if path is None:
            path = str(self.index_path)

        path_obj = Path(path)
        if not path_obj.exists():
            self.index = None
            self.job_ids = []
            return

        # Load binary index
        self.index = faiss.read_index(str(path_obj))

        # Load mapping list
        map_path = path_obj.with_suffix(".map.json")
        if map_path.exists():
            with map_path.open("r", encoding="utf-8") as f:
                self.job_ids = json.load(f)
        else:
            self.job_ids = []
