"""Test text cleaner."""

import pytest
from src.novel.text_cleaner import TextCleaner
from src.contracts.schemas import TextPackage
from src.contracts.errors import ErrorCode


class TestTextCleaner:
    def test_clean_basic(self):
        result = TextCleaner.clean("  Hello   World  ")
        assert result == "Hello World"

    def test_clean_newlines(self):
        result = TextCleaner.clean("line1\n\n\n\nline2")
        assert result.count("\n\n") >= 1

    def test_remove_chapter_markers(self):
        text = "Chapter 1: Begin\nChapter 2: Continue\n3. Next item\n# Heading"
        result = TextCleaner.remove_chapter_markers(text)
        assert "Chapter 1" not in result
        assert "Chapter 2" not in result
        assert "3." not in result
        assert "#" not in result

    def test_validate_short(self):
        assert TextCleaner.validate("hi", min_chars=100) is False

    def test_validate_ok(self):
        long_text = "A" * 150
        assert TextCleaner.validate(long_text, min_chars=100) is True

    def test_process_too_short(self):
        pkg = TextPackage(book_title="Test", intro="short", chapters=[])
        _, err = TextCleaner.process(pkg)
        assert err == ErrorCode.TEXT_TOO_SHORT.value

    def test_process_ok(self):
        intro = "A" * 120
        chapters = ["Chapter content " * 10] * 3
        pkg = TextPackage(book_title="Test", intro=intro, chapters=chapters)
        cleaned, err = TextCleaner.process(pkg)
        assert err is None
        assert len(cleaned.chapters) > 0
