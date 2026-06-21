"""Feature extractor module for generating dense embeddings, entities, and skills.

Uses a pre-trained sentence transformer and spaCy NER to extract features from
cleaned resume text, matching against a configurable skills taxonomy.
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Union

import spacy
from spacy.matcher import PhraseMatcher

from src.models import FeatureSet
from src.models.domain_config import DomainConfig
from src.training.backends.nlp_model import NLPModel

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """Service to extract semantic and structural features from resume text."""

    def __init__(
        self,
        nlp_model: NLPModel,
        spacy_model_name: str = "en_core_web_sm",
        skills_taxonomy_path: Optional[Union[str, Path]] = None,
        domain_config: Optional[DomainConfig] = None,
    ):
        """Initialize the feature extractor.

        Args:
            nlp_model:            Configured instance of NLPModel.
            spacy_model_name:     spaCy language model name to load.
            skills_taxonomy_path: Path to the skills taxonomy JSON file.
            domain_config:        Optional DomainConfig for domain-aware extraction.
                                  If provided, its skill_taxonomy is used instead of
                                  the JSON file taxonomy.
        """
        self.nlp_model = nlp_model
        self.domain_config = domain_config

        # Store domain metadata on the extractor for downstream use
        self.domain_id: Optional[str] = domain_config.domain_id if domain_config else None

        # Load spaCy pipeline for NER
        try:
            self.nlp = spacy.load(spacy_model_name)
        except OSError:
            import spacy.cli as spacy_cli
            spacy_cli.download(spacy_model_name)
            self.nlp = spacy.load(spacy_model_name)

        # Resolve skills taxonomy:
        # Priority 1 — domain_config.skill_taxonomy (domain-aware)
        # Priority 2 — skills_taxonomy_path JSON file (legacy default)
        if domain_config and domain_config.skill_taxonomy:
            self.skills_taxonomy = domain_config.skill_taxonomy
            logger.info(
                f"FeatureExtractor: using domain '{domain_config.domain_id}' "
                f"taxonomy ({len(self.skills_taxonomy)} skills)"
            )
        else:
            self.skills_taxonomy = self._load_taxonomy(skills_taxonomy_path)
            logger.info(
                f"FeatureExtractor: using default taxonomy "
                f"({len(self.skills_taxonomy)} skills)"
            )

        # Configure PhraseMatcher for taxonomy skills
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        patterns = [self.nlp.make_doc(skill) for skill in self.skills_taxonomy]
        self.matcher.add("SKILL", patterns)

    def _load_taxonomy(self, path: Optional[Union[str, Path]]) -> List[str]:
        """Load the skills list from the taxonomy JSON file."""
        if path is None:
            path = "data/skills_taxonomy.json"

        path_obj = Path(path)
        if not path_obj.exists():
            return ["python", "sql", "aws", "docker", "kubernetes", "java", "c++", "react"]

        try:
            with path_obj.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("skills", [])
        except Exception as e:
            logger.error(f"Failed to load skills taxonomy from {path}: {str(e)}")
            return []

    def extract(
        self,
        clean_text: str,
        resume_id: str,
        raw_experience_text: Optional[str] = None,
    ) -> FeatureSet:
        """Extract dense embeddings, named entities, taxonomy skills, and experience years.

        Args:
            clean_text:           Normalized resume text.
            resume_id:            Unique string identifier for the resume.
            raw_experience_text:  Optional uncleaned experience section for experience parsing.

        Returns:
            FeatureSet populated with extracted features including domain metadata.
        """
        # 1. Produce dense embeddings via configured NLPModel
        embedding = self.nlp_model.encode([clean_text])[0]

        # 2. Extract Named Entities using spaCy (PERSON, ORG, LOC, DATE)
        doc = self.nlp(clean_text)
        entities: Dict[str, List[str]] = {
            "PERSON": [],
            "ORG": [],
            "LOC": [],
            "DATE": [],
            "SKILL": [],
        }

        for ent in doc.ents:
            label = ent.label_
            if label == "GPE":
                label = "LOC"
            if label in entities:
                entities[label].append(ent.text)

        # 3. Match tokens against skills taxonomy using PhraseMatcher
        matches = self.matcher(doc)
        matched_skills = []
        for _, start, end in matches:
            span = doc[start:end]
            matched_skills.append(span.text)
            entities["SKILL"].append(span.text)

        # Remove duplicates while preserving original order
        for label in entities:
            entities[label] = list(dict.fromkeys(entities[label]))

        # Map matched skills back to exact taxonomy casing
        taxonomy_casing_map = {s.lower(): s for s in self.skills_taxonomy}
        skills = list(dict.fromkeys([
            taxonomy_casing_map.get(s.lower(), s) for s in matched_skills
        ]))

        # 4. Parse years of experience
        text_for_experience = raw_experience_text if raw_experience_text else clean_text
        years_experience = self.extract_experience_years(text_for_experience)

        if years_experience is None:
            logger.warning(
                f"FeatureExtractor: Cannot determine years of experience "
                f"for resume '{resume_id}'."
            )

        # 5. Build FeatureSet — domain_id attached so scorer can use it downstream
        return FeatureSet(
            resume_id=resume_id,
            embedding=embedding,
            entities=entities,
            skills=skills,
            years_experience=years_experience,
            domain_id=self.domain_id,
        )

    def extract_experience_years(self, text: str) -> Optional[int]:
        """Regex parse work experience durations from text.

        Args:
            text: Text to search for date ranges.

        Returns:
            Optional[int]: Total experience in years, or None if no ranges found.
        """
        if not text:
            return None

        pattern = re.compile(
            r"\b(19\d\d|20\d\d)\b\s*(?:-|to|\s)\s*\b(19\d\d|20\d\d|present|current|now)\b",
            re.IGNORECASE,
        )
        matches = pattern.findall(text)
        if not matches:
            return None

        total_years = 0
        current_year = 2026

        for start_str, end_str in matches:
            start_year = int(start_str)
            if end_str.lower() in ["present", "current", "now"]:
                end_year = current_year
            else:
                end_year = int(end_str)

            diff = end_year - start_year
            if 0 <= diff <= 50:
                total_years += diff

        return total_years