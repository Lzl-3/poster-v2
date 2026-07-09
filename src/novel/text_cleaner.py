"""Novel text cleaning and segmentation."""

import re
from typing import List
from src.contracts.schemas import TextPackage
from src.contracts.errors import ErrorCode


class TextCleaner:
    """Clean raw novel text and segment into structured chapters."""

    @staticmethod
    def clean(text: str) -> str:
        text = text.strip()
        text = re.sub(r"\r\n|\r", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return text

    @staticmethod
    def remove_chapter_markers(text: str) -> str:
        patterns = [
            r"\u7b2c[0-9\u96f6\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343]+\u7ae0\s*[\uff1a:]?\s*",
            r"Chapter\s+\d+\s*[\uff1a:]?\s*",
            r"^\d+[\.\u3001]\s*",
            r"^#+\s*",
        ]
        lines = text.split("\n")
        cleaned = []
        for line in lines:
            for pat in patterns:
                line = re.sub(pat, "", line, flags=re.IGNORECASE)
            cleaned.append(line)
        return "\n".join(cleaned)

    @staticmethod
    def segment_chapters(chapters: List[str]) -> List[str]:
        result = []
        for ch in chapters:
            cleaned = TextCleaner.clean(ch)
            cleaned = TextCleaner.remove_chapter_markers(cleaned)
            if len(cleaned) > 20:
                result.append(cleaned)
        return result

    @staticmethod
    def validate(text: str, min_chars: int = 100) -> bool:
        return len(text.strip()) >= min_chars

    @classmethod
    def process(cls, pkg: TextPackage) -> tuple[TextPackage, str | None]:
        try:
            pkg.intro = cls.clean(pkg.intro)
            pkg.chapters = cls.segment_chapters(pkg.chapters)
            full_text = pkg.intro + "\n\n" + "\n\n".join(pkg.chapters)
            if not cls.validate(full_text):
                return pkg, ErrorCode.TEXT_TOO_SHORT.value
            return pkg, None
        except Exception as e:
            return pkg, str(e)
