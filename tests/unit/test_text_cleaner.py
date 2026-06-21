"""Unit tests for the TextCleaner class."""

import pytest

from src.config import CleanerConfig
from src.pipeline.cleaner import TextCleaner


def test_cleaner_html_removal():
    """Test that HTML tags are removed and converted to spaces."""
    config = CleanerConfig(language="en", allowlist=[])
    cleaner = TextCleaner(config)
    
    text = "Hello <b>World</b>! <p>This is a test.</p>"
    cleaned = cleaner.clean(text)
    
    assert "<b>" not in cleaned
    assert "</p>" not in cleaned
    assert "hello world" in cleaned
    assert "test" in cleaned


def test_cleaner_non_printable_chars():
    """Test that non-printable characters are replaced by space."""
    config = CleanerConfig(language="en", allowlist=[])
    cleaner = TextCleaner(config)
    
    text = "Hello\x00World!\x1fThis is a test."
    cleaned = cleaner.clean(text)
    
    assert "\x00" not in cleaned
    assert "\x1f" not in cleaned
    assert "hello world" in cleaned
    assert "test" in cleaned


def test_cleaner_lowercase():
    """Test that all text is lowercased."""
    config = CleanerConfig(language="en", allowlist=[])
    cleaner = TextCleaner(config)
    
    text = "HELLO WORLD! THIS IS PYTHON."
    cleaned = cleaner.clean(text)
    
    assert cleaned == cleaned.lower()
    assert "hello world" in cleaned


def test_cleaner_stop_words_removal():
    """Test that default stop words are removed."""
    config = CleanerConfig(language="en", allowlist=[])
    cleaner = TextCleaner(config)
    
    # "is", "a", "the", "and" are standard English stop words
    text = "This is a simple sentence and it should be clean."
    cleaned = cleaner.clean(text)
    
    assert "is" not in cleaned.split()
    assert "a" not in cleaned.split()
    assert "the" not in cleaned.split()
    assert "and" not in cleaned.split()
    assert "simple" in cleaned.split()
    assert "sentence" in cleaned.split()


def test_cleaner_allowlist_preservation():
    """Test that words in the allowlist are preserved even if they are stop words or contain punctuation."""
    # "it" is a stop word in English, but we add it to allowlist.
    # "python", "c++", "c#" are technical keywords we preserve.
    config = CleanerConfig(language="en", allowlist=["it", "python", "c++", "c#"])
    cleaner = TextCleaner(config)
    
    text = "It is python. We love coding in c++ and c#."
    cleaned = cleaner.clean(text)
    
    tokens = cleaned.split()
    assert "it" in tokens  # Preserved because of allowlist
    assert "python" in tokens
    assert "c++" in tokens
    assert "c#" in tokens
