"""Text cleaner module for resume text normalization.

Applies sequential text cleaning stages: HTML removal, printable character
filtering, whitespace collapsing, lowercasing, stop-word removal, and
allowlist preservation.
"""

import re
from typing import Set, List, Optional
from spacy.lang.en.stop_words import STOP_WORDS

from src.config import CleanerConfig


class TextCleaner:
    """Service to normalize and clean raw resume text."""

    def __init__(self, config: CleanerConfig, skill_taxonomy: Optional[List[str]] = None):
        """Initialize the text cleaner with config settings.

        Args:
            config:         CleanerConfig containing language and allowlist settings.
            skill_taxonomy: Optional domain-specific skill terms from DomainConfig.
                            Merged with the base allowlist so no existing terms are lost.
        """
        self.config = config
        self.stop_words: Set[str] = self._load_stop_words(config.language)

        # Base allowlist from config.yaml (tech terms)
        base_allowlist: Set[str] = {w.lower().strip() for w in config.allowlist}

        # Domain-specific terms passed in from DomainConfig (if any)
        domain_terms: Set[str] = {w.lower().strip() for w in (skill_taxonomy or [])}

        # Merge both — base terms are never lost when a domain is active
        self.allowlist_set: Set[str] = base_allowlist | domain_terms

    def _load_stop_words(self, language: str) -> Set[str]:
        """Load stop words for the configured language."""
        if language.lower() == "en":
            return STOP_WORDS
        # Fallback to English stop words if other languages are not supported
        return STOP_WORDS

    def clean(self, text: str) -> str:
        """Apply the complete sequential text cleaning pipeline.

        Stages:
        1. HTML tag removal
        2. Non-printable character removal
        3. Whitespace normalization
        4. Lowercasing
        5. Token-level stop-word filtering with allowlist preservation

        Args:
            text: Raw input string.

        Returns:
            str: Cleaned, normalized string.
        """
        if not text:
            return ""

        # 1. Strip HTML tags
        text = re.sub(r"<[^>]+>", " ", text)

        # Remove any remaining standalone < and > characters
        text = text.replace("<", " ").replace(">", " ")

        # 2. Remove non-printable characters (keep ASCII printable characters \x20-\x7E)
        text = re.sub(r"[^\x20-\x7E]", " ", text)

        # 3. Lowercase (doing it before tokenization/stop words to match case)
        text = text.lower()

        # 4. Token-level split and clean
        tokens = text.split()
        cleaned_tokens = []

        for token in tokens:
            # Strip trailing/leading basic punctuation from token to check membership,
            # but keep the token text intact (e.g. "python," -> "python")
            # We preserve '+' and '#' for languages like C++ and C#
            word = re.sub(r"[^\w+#\-]", "", token)

            if not word:
                continue

            # Keep if in allowlist (case-insensitive) — covers both base and domain terms
            if word in self.allowlist_set or token in self.allowlist_set:
                cleaned_tokens.append(word)
            # Remove if in stop words
            elif word in self.stop_words or token in self.stop_words:
                continue
            # Keep otherwise
            else:
                cleaned_tokens.append(word)

        # 5. Collapse whitespace by re-joining
        cleaned_text = " ".join(cleaned_tokens).strip()

        # Remove any leftover sequential whitespace
        cleaned_text = re.sub(r"\s+", " ", cleaned_text)

        return cleaned_text