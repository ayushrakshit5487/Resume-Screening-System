"""Property-based tests for TextCleaner using the Hypothesis library."""

import pytest
import re
from hypothesis import given, settings, strategies as st

from src.config import CleanerConfig
from src.pipeline.cleaner import TextCleaner


# Feature: ai-resume-screening, Property 5: Text Cleaning Output Invariants
@pytest.mark.property
@given(
    text=st.text(min_size=1, max_size=1000),
    allowlist_words=st.lists(st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=2, max_size=10), min_size=1, max_size=5, unique=True)
)
@settings(max_examples=100)
def test_cleaner_output_invariants_property(text, allowlist_words):
    """Test that cleaned text satisfies all correctness invariants (lowercase, no HTML, etc.)."""
    # Feature: ai-resume-screening, Property 5: Text Cleaning Output Invariants
    config = CleanerConfig(language="en", allowlist=allowlist_words)
    cleaner = TextCleaner(config)

    # Inject some HTML tags and multiple spaces into the input to force cleaning
    injected_text = f"{text} <p>HTML TAG</p>    multiple   spaces  "
    # Inject allowlist words explicitly
    for word in allowlist_words:
        injected_text += f" {word} "

    cleaned = cleaner.clean(injected_text)

    # 1. Assert no HTML tags remain
    assert "<" not in cleaned
    assert ">" not in cleaned

    # 2. Assert no multiple consecutive spaces exist
    assert "  " not in cleaned

    # 3. Assert all lowercase
    assert cleaned == cleaned.lower()

    # 4. Assert allowlist words are preserved
    for word in allowlist_words:
        # Since allowlist words were explicitly injected, they must appear in the cleaned output
        assert word.lower() in cleaned


# Feature: ai-resume-screening, Property 6: Text Cleaner Idempotency
@pytest.mark.property
@given(text=st.text(min_size=1, max_size=1000))
@settings(max_examples=100)
def test_cleaner_idempotency_property(text):
    """Test that applying the TextCleaner twice produces identical output to applying it once."""
    # Feature: ai-resume-screening, Property 6: Text Cleaner Idempotency
    config = CleanerConfig(language="en", allowlist=["python", "sql", "docker"])
    cleaner = TextCleaner(config)

    cleaned_once = cleaner.clean(text)
    cleaned_twice = cleaner.clean(cleaned_once)

    assert cleaned_once == cleaned_twice

