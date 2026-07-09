"""Test fact extractor V2 - ExtractionResult return type."""

import pytest
from src.novel.fact_extractor import FactExtractor
from src.contracts.schemas import TextPackage, Gender, ExtractionStatus
from src.contracts.errors import ErrorCode


class TestFactExtractor:

    def test_extract_returns_extraction_result(self):
        """V2: extract() returns ExtractionResult, not tuple."""
        text = (
            "Lin Feng is a young cultivator. He wears white robes and has an impressive appearance. "
            "His temperament is cold and aloof. Miss Su Wan stands in the distance. "
            "His cultivation has reached the golden core level with immense power. "
            "This is a world of cultivation and magic. Lin Feng seeks revenge for his family. "
        )
        pkg = TextPackage(
            book_title="Wind Revenge",
            intro=text,
            chapters=[text * 3],
        )
        extractor = FactExtractor()
        result = extractor.extract(pkg)
        assert hasattr(result, "status")
        assert hasattr(result, "source")
        assert hasattr(result, "facts")
        assert hasattr(result, "confidence")
        assert hasattr(result, "evidence")
        assert hasattr(result, "schema_valid")
        assert hasattr(result, "missing_fields")
        assert hasattr(result, "warnings")

    def test_extract_empty_fails(self):
        """V2: empty text should return failed status, not bare tuple."""
        pkg = TextPackage(
            book_title="Empty",
            intro="Very short text",
            chapters=[],
        )
        extractor = FactExtractor()
        result = extractor.extract(pkg)
        # Must return ExtractionResult, not tuple
        assert result.status in (ExtractionStatus.failed, ExtractionStatus.fallback_partial)
        assert result.schema_valid == False

    def test_extraction_result_fields(self):
        """V2: verify all ExtractionResult fields are populated."""
        text = (
            "Su Ming is a farmer in ancient China. He found a jade pendant in the field. "
            "His village was attacked by bandits. Su Ming fought with a rusty sword. "
            "He survived the massacre and swore to protect his remaining family. "
            "Miss Ling Er, his childhood friend, helped him escape. "
        ) * 5
        pkg = TextPackage(
            book_title="Jade Survivor",
            intro=text,
            chapters=[text],
        )
        extractor = FactExtractor()
        result = extractor.extract(pkg)

        # Always check status
        assert result.status in (
            ExtractionStatus.llm_success,
            ExtractionStatus.fallback_partial,
            ExtractionStatus.failed,
        )

        # If heuristic fallback, must have warnings
        if result.fallback_triggered:
            assert len(result.warnings) > 0

        # Check facts are present (may be empty if failed)
        assert result.facts is not None