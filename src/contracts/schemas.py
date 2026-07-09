"""Contracts: All Pydantic schemas for the poster generation pipeline."""

from __future__ import annotations
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# ═══════════════════════════════════════════════
#  Enums
# ═══════════════════════════════════════════════

class Gender(str, Enum):
    male = "male"
    female = "female"
    unknown = "unknown"

class AgeGroup(str, Enum):
    child = "child"
    teen = "teen"
    young_adult = "young_adult"
    adult = "adult"
    middle_aged = "middle_aged"
    elder = "elder"
    unknown = "unknown"

class StrategyType(str, Enum):
    identity_contrast = "identity_contrast"
    male_power_group = "male_power_group"
    male_female_confrontation = "male_female_confrontation"
    counterattack_battle = "counterattack_battle"

class CameraAngle(str, Enum):
    eye_level = "eye_level"
    low_angle = "low_angle"
    high_angle = "high_angle"
    dutch_angle = "dutch_angle"

class LightingStyle(str, Enum):
    cinematic = "cinematic"
    dramatic = "dramatic"
    soft = "soft"
    rim = "rim"
    backlit = "backlit"

class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"
    cancelled = "cancelled"

class ModelName(str, Enum):
    gpt = "gpt"
    qwen = "qwen"
    deepseek = "deepseek"


# ═══════════════════════════════════════════════
#  Input
# ═══════════════════════════════════════════════

class TextPackage(BaseModel):
    """Novel text input package."""
    book_title: str
    subtitle: str = ""
    genre: str = ""
    intro: str = ""
    chapters: List[str] = Field(default_factory=list)
    source_id: str = ""


# ═══════════════════════════════════════════════
#  Novel Understanding
# ═══════════════════════════════════════════════

class Protagonist(BaseModel):
    name: str = "ERROR: 未提取到主角名"
    gender: Gender = Gender.unknown
    age_group: AgeGroup = AgeGroup.unknown
    identity: str = ""
    appearance: str = ""
    temperament: str = ""
    abilities: List[str] = Field(default_factory=list)

    @field_validator("temperament", mode="before")
    @classmethod
    def _coerce_temperament(cls, v):
        if isinstance(v, list):
            return ", ".join(str(x) for x in v)
        return str(v) if v is not None else ""

    @field_validator("appearance", mode="before")
    @classmethod
    def _coerce_appearance(cls, v):
        if isinstance(v, list):
            return ", ".join(str(x) for x in v)
        return str(v) if v is not None else ""


class StoryFactTable(BaseModel):
    protagonist: Protagonist = Field(default_factory=Protagonist)
    female_roles: List[str] = Field(default_factory=list)
    conflict: str = ""
    setting: str = ""
    visual_symbols: List[str] = Field(default_factory=list)
    visual_forbidden: List[str] = Field(default_factory=list)

class CoverStrategyResult(BaseModel):
    strategy_type: StrategyType = StrategyType.identity_contrast
    main_character: str = ""
    single_hook: str = ""
    main_scene: str = ""
    relationship_group: str = ""
    primary_symbol: str = ""
    excluded_elements: List[str] = Field(default_factory=list)


# ═══════════════════════════════════════════════
#  Visual / Prompts
# ═══════════════════════════════════════════════

class VisualPlan(BaseModel):
    template_id: str = "T01_male_power_group"
    format: str = "16:9"
    composition: str = ""
    camera: CameraAngle = CameraAngle.eye_level
    protagonist_position: str = "center"
    protagonist_scale: float = 0.65
    supporting_characters: int = 0
    background: str = ""
    lighting: LightingStyle = LightingStyle.cinematic
    palette: List[str] = Field(default_factory=list)
    title_zone: str = "bottom_center_clean"
    mood: List[str] = Field(default_factory=list)


# ── SelectedScene — exactly ONE story moment for the cover ──────────────

class SelectedScene(BaseModel):
    """A single selected scene moment for the cover image.
    VisualDirector picks ONE from multiple SceneMoment candidates.
    The prompt compiler only describes this ONE scene."""

    protagonist: str = ""
    secondary_character: str = ""
    action: str = ""
    conflict: str = ""
    environment: str = ""
    emotion: str = ""
    foreground: str = ""
    midground: str = ""
    background: str = ""
    camera: str = ""
    lighting: str = ""

    def valid(self) -> bool:
        """Return True if at least protagonist and action are populated."""
        return bool(self.protagonist and self.action)


class PromptBundle(BaseModel):
    positive_prompt: str = ""
    negative_prompt: str = ""
    prompt_version: str = "prompt-v1"
    forbidden_text_terms: List[str] = Field(default_factory=list)


# ═══════════════════════════════════════════════
#  Generation
# ═══════════════════════════════════════════════

class ComfyUICandidate(BaseModel):
    candidate_id: str = ""
    template_id: str = ""
    seed: int = 0
    prompt_version: str = ""
    image_path: str = ""
    has_text: bool = False
    width: int = 1344
    height: int = 768
    workflow_version: str = "cover-v1.0"


# ═══════════════════════════════════════════════
#  Ranking / QC
# ═══════════════════════════════════════════════

class ImageScore(BaseModel):
    candidate_id: str = ""
    accepted: bool = False
    total_score: float = 0.0
    scores: Dict[str, float] = Field(default_factory=dict)
    reject_reasons: List[str] = Field(default_factory=list)


# ═══════════════════════════════════════════════
#  Typography / Export
# ═══════════════════════════════════════════════

class TypographyRender(BaseModel):
    candidate_id: str = ""
    title_text: str = ""
    subtitle_text: str = ""
    font_family: str = ""
    font_size_title: int = 72
    font_size_subtitle: int = 36
    title_color: str = "#FFFFFF"
    subtitle_color: str = "#CCCCCC"
    title_position: str = "bottom_center"
    effects: List[str] = Field(default_factory=list)
    rendered_path: str = ""



# ==============================
#  Title Engine (v2)
# ==============================

class TitleCandidate(BaseModel):
    """Single title candidate from TitleEngine."""
    title: str = ""
    highlight_text: str = ""
    subtitle: str = ""
    score: float = 0.0
    reason: str = ""
    scores: Dict[str, float] = Field(
        default_factory=lambda: {
            "story_clarity": 0.0,
            "conflict_intensity": 0.0,
            "language_naturalness": 0.0,
            "click_desire": 0.0,
            "image_match": 0.0,
        }
    )

class CollisionReport(BaseModel):
    """Result of collision detection between title bbox and image regions."""
    zone_name: str = ""
    overlapped: bool = False
    overlap_pct: float = 0.0
    severity: str = "none"

class TitleRenderPlan(BaseModel):
    """Complete typography render plan for a single layout."""
    layout_name: str = ""
    title: str = ""
    highlight_text: str = ""
    subtitle: str = ""
    font_size_title: int = 120
    font_size_subtitle: int = 48
    title_x: int = 120
    title_y: int = 780
    subtitle_x: int = 120
    subtitle_y: int = 870
    title_width_px: int = 0
    title_lines: int = 1
    bounding_box: Dict[str, int] = Field(
        default_factory=lambda: {"x": 0, "y": 0, "w": 0, "h": 0}
    )
    collision_reports: List[CollisionReport] = Field(default_factory=list)
    rendered_path: str = ""



class ExtractionStatus(str, Enum):
    llm_success = "llm_success"
    fallback_partial = "fallback_partial"
    failed = "failed"

class ExtractionResult(BaseModel):
    """Result of FactExtractor with status, source, evidence and warnings."""
    status: ExtractionStatus = ExtractionStatus.failed
    source: str = ""
    facts: StoryFactTable = Field(default_factory=StoryFactTable)
    warnings: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    evidence: Dict[str, str] = Field(default_factory=dict)
    llm_endpoint: str = ""
    model_name: str = ""
    retry_count: int = 0
    fallback_triggered: bool = False
    schema_valid: bool = False
    error: str = ""
class FinalQualityReport(BaseModel):
    candidate_id: str = ""
    passed: bool = False
    checks: Dict[str, bool] = Field(default_factory=dict)
    title_match: bool = False
    subtitle_match: bool = False
    text_clarity: float = 0.0
    overall_score: float = 0.0
    issues: List[str] = Field(default_factory=list)
    # ── new quality metrics for clean covers ──
    text_detected: bool = False
    duplicate_face_risk: float = 0.0
    face_quality: float = 0.0
    hand_quality: float = 0.0
    weapon_integrity: float = 0.0
    composition_quality: float = 0.0
    story_clarity: float = 0.0
    costume_detail: float = 0.0
    background_coherence: float = 0.0

class ExportPackage(BaseModel):
    job_id: str = ""
    image_path: str = ""
    metadata_path: str = ""
    format: str = "png"
    width: int = 0
    height: int = 0

class TraceMetadata(BaseModel):
    workflow_version: str = "cover-v1.0"
    model: str = "qwen-local"
    seed: int = 0
    prompt_version: str = "prompt-v1"
    template: str = ""
    image_score: float = 0.0
    title_font: str = ""
    created_at: str = ""


# ═══════════════════════════════════════════════
#  Jobs
# ═══════════════════════════════════════════════



# ==============================
#  Scene Moment Engine
# ==============================

class MomentEmotion(str, Enum):
    rage = "rage"
    despair = "despair"
    hope = "hope"
    love = "love"
    fear = "fear"
    awe = "awe"
    determination = "determination"
    sorrow = "sorrow"
    triumph = "triumph"
    tension = "tension"

class ActionType(str, Enum):
    confrontation = "confrontation"
    discovery = "discovery"
    transformation = "transformation"
    sacrifice = "sacrifice"
    departure = "departure"
    arrival = "arrival"
    battle_climax = "battle_climax"
    intimate_moment = "intimate_moment"
    betrayal = "betrayal"
    awakening = "awakening"

class SceneMoment(BaseModel):
    """Key visual event extracted from novel text for poster scene rendering."""
    moment_id: str = ""
    scene_title: str = ""
    description: str = ""
    primary_emotion: MomentEmotion = MomentEmotion.tension
    action_type: ActionType = ActionType.confrontation
    characters_involved: List[str] = Field(default_factory=list)
    visual_keywords: List[str] = Field(default_factory=list)
    importance_rank: int = 5
    source_chapter_index: int = 0

class JobRecord(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.pending
    stage: str = ""
    created_at: str = ""
    updated_at: str = ""
    input_snapshot: Optional[TextPackage] = None
    facts: Optional[StoryFactTable] = None
    strategy: Optional[CoverStrategyResult] = None
    visual_plan: Optional[VisualPlan] = None
    selected_scene: Optional[SelectedScene] = None
    prompt_bundle: Optional[PromptBundle] = None
    candidates: List[ComfyUICandidate] = Field(default_factory=list)
    scores: List[ImageScore] = Field(default_factory=list)
    typography: Optional[TypographyRender] = None
    quality_report: Optional[FinalQualityReport] = None
    export_package: Optional[ExportPackage] = None
    scene_moments: List[SceneMoment] = Field(default_factory=list)
    error_message: str = ""
