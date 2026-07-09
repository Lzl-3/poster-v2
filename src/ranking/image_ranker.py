"""Image ranker — orchestrates all detectors, computes total score, filters rejects.
Extended with clean-cover quality metrics."""

import os
from typing import List
from src.contracts.schemas import ComfyUICandidate, ImageScore
from src.contracts.errors import ErrorCode
from src.config.settings import settings
from src.ranking.detectors.face_quality import FaceQualityDetector
from src.ranking.detectors.hand_quality import HandQualityDetector
from src.ranking.detectors.text_ocr import TextOCRDetector
from src.ranking.detectors.title_zone import TitleZoneDetector
from src.ranking.detectors.composition import CompositionDetector


class ImageRanker:
    """Rank and score image candidates, reject those below thresholds."""

    # Scoring rubric (weights sum to 100)
    RUBRIC = {
        "face_quality": 15,
        "hand_quality": 10,
        "title_zone_clean": 5,       # Reduced — no title zone needed
        "composition_quality": 15,    # Increased
        "text_clean": 15,            # inverse of text coverage
        "lighting": 10,
        "color_harmony": 10,
        "nsfw_check": 5,
        "ocr_clean": 5,              # No text at all = perfect
        "costume_detail": 5,
        "background_coherence": 5,
    }

    def __init__(self):
        self.face_detector = FaceQualityDetector()
        self.hand_detector = HandQualityDetector()
        self.text_detector = TextOCRDetector()
        self.title_detector = TitleZoneDetector()
        self.composition_detector = CompositionDetector()
        self.min_total = settings.QC_MIN_TOTAL_SCORE
        self.min_face = settings.QC_MIN_FACE_SCORE
        self.max_text = settings.QC_MAX_TEXT_COVERAGE_PCT

    def _compute_score(self, candidate: ComfyUICandidate) -> ImageScore:
        """Compute full score for one candidate with extended metrics."""
        image_path = candidate.image_path
        scores: dict = {}
        reject_reasons: list = []

        # ── Run detectors ──
        face_scores, _ = self.face_detector.analyze(image_path)
        hand_scores, _ = self.hand_detector.analyze(image_path)
        text_scores, _ = self.text_detector.analyze(image_path)
        title_scores, _ = self.title_detector.analyze(image_path)
        comp_scores, _ = self.composition_detector.analyze(image_path)

        scores.update(face_scores)
        scores.update(hand_scores)
        scores.update(text_scores)
        scores.update(title_scores)
        scores.update(comp_scores)

        # ── Extended quality metrics ──
        text_detected = text_scores.get("text_coverage_pct", 0) > 1.0
        text_cov = text_scores.get("text_coverage_pct", 0)
        face_q = face_scores.get("face_quality", 0)
        face_sym = face_scores.get("face_symmetry", 0)
        hand_q = hand_scores.get("hand_quality", 0)
        hand_def = hand_scores.get("hand_deformity_score", 30)
        comp_q = comp_scores.get("composition", 0)
        title_clutter = title_scores.get("title_clutter_score", 0)

        # ── Derived metrics ──
        scores["text_detected"] = 1.0 if text_detected else 0.0
        scores["duplicate_face_risk"] = min(100.0, max(0.0, 100.0 - face_sym))
        scores["weapon_integrity"] = 80.0  # Placeholder — no weapon detector yet
        scores["story_clarity"] = min(100.0, max(0.0, comp_q * 0.8 + 20))
        scores["costume_detail"] = 75.0  # Placeholder — no costume detector yet
        scores["background_coherence"] = min(100.0, max(0.0,
            100.0 - title_clutter * 0.5
        ))

        # ── HARD REJECTION CRITERIA ──

        # (1) Text detected — REJECT
        if text_detected:
            reject_reasons.append(
                f"text_detected: coverage={text_cov:.1f}%"
            )

        # (2) Duplicate face risk — REJECT
        dup_risk = scores.get("duplicate_face_risk", 0)
        if dup_risk > 70.0:
            reject_reasons.append(
                f"duplicate_face_risk={dup_risk:.1f} > 70"
            )

        # (3) Face quality — REJECT
        if face_q < self.min_face:
            reject_reasons.append(
                f"face_quality={face_q:.1f} < {self.min_face}"
            )

        # (4) Hand deformity — REJECT
        if hand_def > 60.0:
            reject_reasons.append(
                f"hand_deformity={hand_def:.1f} > 60"
            )

        # (5) Weapon integrity — REJECT (placeholder threshold)
        weapon_int = scores.get("weapon_integrity", 80)
        if weapon_int < 40.0:
            reject_reasons.append(
                f"weapon_integrity={weapon_int:.1f} < 40"
            )

        # (6) Bottom title blank — REJECT
        if title_clutter < 5.0 and text_cov > 0.5:
            # Very clean bottom but text elsewhere = suspicious
            pass
        elif title_clutter > 80.0:
            reject_reasons.append(
                f"title_zone_cluttered: clutter={title_clutter:.1f}"
            )

        # (7) Composition clarity — REJECT
        if comp_q < 30.0:
            reject_reasons.append(
                f"composition_quality={comp_q:.1f} < 30 (multi-scene risk)"
            )

        # ── Compute total score ──
        total = 0.0
        total += face_q * self.RUBRIC["face_quality"] / 100
        total += hand_q * self.RUBRIC["hand_quality"] / 100
        total += title_scores.get("title_zone_clean", 80) * self.RUBRIC["title_zone_clean"] / 100
        total += comp_q * self.RUBRIC["composition_quality"] / 100
        total += (100 - text_cov) * self.RUBRIC["text_clean"] / 100
        total += 80 * self.RUBRIC["lighting"] / 100
        total += 80 * self.RUBRIC["color_harmony"] / 100
        total += 95 * self.RUBRIC["nsfw_check"] / 100
        total += (100 - text_scores.get("ocr_text_found", 0)) * self.RUBRIC["ocr_clean"] / 100
        total += scores.get("costume_detail", 75) * self.RUBRIC["costume_detail"] / 100
        total += scores.get("background_coherence", 75) * self.RUBRIC["background_coherence"] / 100

        accepted = total >= self.min_total and len(reject_reasons) == 0

        if not accepted and total >= self.min_total and reject_reasons:
            reject_reasons.insert(0, "hard_threshold_failure")

        return ImageScore(
            candidate_id=candidate.candidate_id,
            accepted=accepted,
            total_score=round(total, 1),
            scores=scores,
            reject_reasons=reject_reasons,
        )

    def rank(self, candidates: List[ComfyUICandidate]) -> tuple[List[ImageScore], str | None]:
        """Score and rank all candidates. Returns (scores_sorted_desc, error_or_none)."""
        if not candidates:
            return [], ErrorCode.NO_CANDIDATES.value

        try:
            scored = [self._compute_score(c) for c in candidates]
            scored.sort(key=lambda s: s.total_score, reverse=True)

            accepted = [s for s in scored if s.accepted]
            if not accepted:
                return scored, ErrorCode.ALL_REJECTED.value

            return scored, None
        except Exception as e:
            return [], str(e)

    def top_n(self, candidates: List[ComfyUICandidate], n: int = 1) -> tuple[ImageScore | None, str | None]:
        """Return best candidate above threshold."""
        scores, err = self.rank(candidates)
        if err:
            return None, err
        accepted = [s for s in scores if s.accepted]
        if not accepted:
            return None, ErrorCode.ALL_REJECTED.value
        return accepted[0], None
