"""Extract key visual scene moments from novel text for poster scene rendering.

Scene Moment Engine analyzes novel text to identify the most visually
impactful moments -- confrontations, discoveries, transformations, etc. --
and produces structured SceneMoment objects consumable by PromptCompiler.

Uses Qwen LLM for deep extraction with keyword-based heuristic fallback.
"""

from __future__ import annotations

import json
import re
import uuid
import requests
from typing import List, Optional

from src.contracts.schemas import (
    TextPackage, SceneMoment, MomentEmotion, ActionType
)
from src.config.settings import settings


# ---------------------------------------------------------------------------
# Keyword maps (heuristic fallback)
# ---------------------------------------------------------------------------

EMOTION_KEYWORDS: dict[MomentEmotion, list[str]] = {
    MomentEmotion.rage: [
        "\u6012", "\u6124\u6012", "\u66b4\u6012", "\u706b\u5192\u4e09\u4e08",
        "fury", "rage", "wrath", "enraged",
    ],
    MomentEmotion.despair: [
        "\u7edd\u671b", "\u5d29\u6e83", "\u65e0\u529b", "\u7edd\u5883", "\u81ea\u6740",
        "despair", "hopeless", "shattered", "collapsed",
    ],
    MomentEmotion.hope: [
        "\u5e0c\u671b", "\u66d9\u5149", "\u91cd\u751f", "\u822c\u82e5\u5149\u660e",
        "hope", "rebirth", "dawn", "light at the end",
    ],
    MomentEmotion.love: [
        "\u6e29\u67d4", "\u7231\u610f", "\u5fc3\u52a8", "\u5ba0\u6eba",
        "love", "tender", "affection", "heartbeat",
    ],
    MomentEmotion.fear: [
        "\u6050\u60e7", "\u6218\u6817", "\u6015", "\u6bdb\u9aa8\u6094\u7136",
        "fear", "terrified", "dread", "horror",
    ],
    MomentEmotion.awe: [
        "\u9707\u64bc", "\u4ef0\u671b", "\u5d07\u62dc", "\u5a01\u538b",
        "awe", "magnificent", "breathtaking", "overwhelming",
    ],
    MomentEmotion.determination: [
        "\u575a\u5b9a", "\u51b3\u5fc3", "\u6267\u5ff5", "\u4e00\u5f80\u65e0\u524d",
        "determined", "resolve", "unyielding", "will",
    ],
    MomentEmotion.sorrow: [
        "\u60b2\u4f24", "\u54ed\u6ce3", "\u6d41\u6cea", "\u5fc3\u788e", "\u5931\u53bb",
        "sorrow", "grief", "tears", "mourn", "cry",
    ],
    MomentEmotion.triumph: [
        "\u80dc\u5229", "\u6210\u529f", "\u7a81\u7834", "\u767b\u9876", "\u52a0\u5195",
        "triumph", "victory", "conquer", "crowned",
    ],
    MomentEmotion.tension: [
        "\u7d27\u5f20", "\u5bf9\u5cd9", "\u5c16\u9510", "\u5343\u94a7\u4e00\u53d1",
        "tension", "standoff", "confrontation", "clash",
    ],
}

ACTION_KEYWORDS: dict[ActionType, list[str]] = {
    ActionType.confrontation: [
        "\u5bf9\u5cd9", "\u5bf9\u6218", "\u5bf9\u7acb", "\u51b2\u7a81",
        "confrontation", "face off", "stand against",
    ],
    ActionType.discovery: [
        "\u53d1\u73b0", "\u5b5d\u5bdf", "\u9886\u609f", "\u63ed\u79d8",
        "discovery", "reveal", "uncover", "find",
    ],
    ActionType.transformation: [
        "\u8f6c\u53d8", "\u81f3\u53d8", "\u903e\u53d8", "\u89e3\u653e", "\u7a81\u7834",
        "transform", "evolve", "ascend", "breakthrough", "awaken",
    ],
    ActionType.sacrifice: [
        "\u727a\u7272", "\u5949\u732e", "\u6361\u547d", "\u6361\u8eab",
        "sacrifice", "give up", "lay down", "protect",
    ],
    ActionType.departure: [
        "\u79bb\u5f00", "\u51fa\u53d1", "\u8fdc\u884c", "\u5206\u522b", "\u544a\u522b",
        "depart", "leave", "farewell", "set out",
    ],
    ActionType.arrival: [
        "\u5230\u8fbe", "\u964d\u4e34", "\u6765\u4e86", "\u5f52\u6765",
        "arrive", "arrival", "return", "descend", "appear",
    ],
    ActionType.battle_climax: [
        "\u5927\u6218", "\u6fc0\u6218", "\u51b3\u6218", "\u771f\u6b63\u7684\u6218\u6597",
        "battle", "clash", "final blow", "ultimate fight",
    ],
    ActionType.intimate_moment: [
        "\u4eb2\u5bc6", "\u63a5\u543b", "\u62e5\u62b1", "\u7275\u624b", "\u53cc\u4eba\u72ec\u5904",
        "kiss", "embrace", "intimate", "hold hands",
    ],
    ActionType.betrayal: [
        "\u80cc\u53db", "\u51fa\u5356", "\u53db\u5f92", "\u53cd\u76ee\u6210\u4ec7",
        "betray", "betrayal", "backstab", "turn against",
    ],
    ActionType.awakening: [
        "\u82cf\u9192", "\u89c9\u9192", "\u9192\u609f", "\u609f\u9053",
        "awaken", "awakening", "enlightenment", "realization",
    ],
}

# Chinese name extraction: [Name]{2,3} followed by a speech/action verb
_NAME_CONTEXT_VERBS = (
    "\u8bf4|\u9053|\u95ee|\u558a|\u53eb|\u543c|\u559d|"
    "\u770b|\u671b|\u76ef|\u77aa|\u77a7|\u7785|"
    "\u7ad9|\u5750|\u8d70|\u8dd1|\u98de|\u8df3|"
    "\u60f3|\u7b11|\u54ed|\u6012|\u53f9|"
    "\u70b9\u5934|\u6447\u5934|\u6325\u624b|\u62ac\u624b|\u8f6c\u8eab|"
    "\u5fc3\u4e2d|\u773c\u4e2d|\u5634\u89d2|\u8138\u8272|"
    "\u7a81\u7136|\u5ffd\u7136|\u731b\u5730|\u7f13\u7f13|"
    "\u51b7\u51b7|\u6de1\u6de1|\u8f7b\u8f7b|\u5fae\u5fae|\u6df1\u6df1|"
    "\u6b63\u5728|\u5ffd\u89c9|\u4e0d\u7531"
)

CHARACTER_PATTERN = re.compile(
    r"(?P<name>[\u4e00-\u9fff]{2,3})(?:" + _NAME_CONTEXT_VERBS + r")"
)

# Names that are never character names
_NAME_STOPWORDS: set[str] = {
    # Common non-name sequences that match context-verb pattern
    "是背叛", "是他们", "是一个",
    "到一阵", "一阵希", "光洒在", "踏上新",
    "这一刻", "所有人", "那个人",
    "这个人", "他的脸", "她的手",
    "没有人", "有一天", "不知道",
    "可以", "如果", "因为", "但是",
    "不过", "然而", "虽然", "所以",
    "既然", "什么", "怎么", "这么",
    "为什么", "不会", "没有",
    "系统", "开局", "第一章",
    "一阵", "这个", "那个", "每个",
    "他们", "她们", "它们",
    "感到", "听到", "看到", "想到",
    "悬崖边", "宗门", "修仙", "绽绽",
    "那一刻", "这时候", "那时候",
}

CHAPTER_SPLIT_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:Chapter\s+\d+|CH\.\d+|\u7b2c[一二三四五六七八九十百千万\d]+章|\u7b2c\d+章|\[.*?\]\s*$)",
    re.MULTILINE,
)


class SceneMomentEngine:
    """Extract key visual moments from novel text.

    Primary path: Qwen LLM for deep structured extraction.
    Fallback path: keyword + pattern heuristic when Qwen is unavailable.
    """

    def __init__(self, max_moments: int = 5):
        self._max_moments = max_moments
        self.api_base = settings.QWEN_BASE_URL
        self.api_key = settings.QWEN_API_KEY
        self.model = settings.QWEN_MODEL_NAME

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, pkg: TextPackage) -> tuple[List[SceneMoment], str | None]:
        """Extract up to max_moments SceneMoment objects.

        Tries Qwen LLM first; falls back to heuristic on any failure.

        Returns:
            (list_of_SceneMoment, error_string_or_None)
        """
        try:
            # --- Primary: Qwen LLM ---
            try:
                moments = self._extract_via_llm(pkg)
                if moments:
                    self._rank_moments(moments)
                    return moments[: self._max_moments], None
            except Exception as e:
                print(f"  [WARN] SceneMoment LLM extraction failed: {e}, using heuristic")
                # fall through to heuristic
            # --- Fallback: Keyword heuristic ---
            return self._extract_heuristic(pkg)
        except Exception as e:
            return [], str(e)

    def extract_heuristic_only(self, pkg: TextPackage) -> tuple[List[SceneMoment], str | None]:
        """Skip LLM, use heuristic only. Useful for offline testing."""
        return self._extract_heuristic(pkg)

    # ------------------------------------------------------------------
    # Qwen LLM extraction
    # ------------------------------------------------------------------

    def _call_qwen(self, system_prompt: str, user_prompt: str, max_tokens: int = 2048) -> str:
        """Call Qwen OpenAI-compatible API. Fails fast (5s connect) if unreachable."""
        try:
            resp = requests.post(
                f"{self.api_base}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                    "max_tokens": max_tokens,
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=(5, 60),  # 5s connection, 60s read
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            raise RuntimeError(f"Qwen API call failed: {e}")

    def _extract_via_llm(self, pkg: TextPackage) -> List[SceneMoment]:
        """Use Qwen to extract structured scene moments from text."""
        text_sample = self._merge_text(pkg)[:4000]

        system = """You are a visual storytelling expert. Extract the most visually impactful SCENE MOMENTS from the given novel text.

A Scene Moment is a single, concrete, visualizable event that would make a powerful illustration or poster scene.

Return ONLY valid JSON, no markdown, no explanation:

{
  "moments": [
    {
      "scene_title": "A short evocative title in Chinese (4-8 chars), like '\u6012\u706b\u00b7\u80cc\u53db' or '\u6fc0\u6218\u00b7\u7edd\u5883'",
      "description": "One-sentence visual description of the scene (20-60 chars)",
      "primary_emotion": "rage|despair|hope|love|fear|awe|determination|sorrow|triumph|tension",
      "action_type": "confrontation|discovery|transformation|sacrifice|departure|arrival|battle_climax|intimate_moment|betrayal|awakening",
      "characters_involved": ["character_name1", "character_name2"],
      "visual_keywords": ["visual_element1", "visual_element2", "visual_element3"],
      "importance_rank": 1,
      "source_chapter_index": 0
    }
  ]
}

Rules:
- importance_rank: 1 = most important / climactic, 5 = minor scene. ONLY rank 1-3 moments.
- scene_title: use '\u00b7' to join emotion + action, e.g. '\u7edd\u671b\u00b7\u727a\u7272'
- description: use vivid visual language, paint the picture
- visual_keywords: concrete visual objects and elements (sword, blood, moon, fire, shadow, throne, cliff, etc.)
- characters_involved: actual character names from the text (2-4 Chinese chars), NOT generic terms
- Extract at most 5 moments, ranked by visual impact
"""

        user = f"""Analyze this novel text and extract the most visually impactful scene moments:

TITLE: {pkg.book_title}
GENRE: {pkg.genre}

TEXT:
{text_sample}

Return JSON only:"""

        raw = self._call_qwen(system, user, max_tokens=2048)
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE)
        raw = raw.strip()

        data = json.loads(raw)
        moments_raw = data.get("moments", [])

        moments: List[SceneMoment] = []
        for item in moments_raw:
            try:
                emotion_str = item.get("primary_emotion", "tension")
                action_str = item.get("action_type", "confrontation")
                emotion = MomentEmotion(emotion_str) if emotion_str in [e.value for e in MomentEmotion] else MomentEmotion.tension
                action = ActionType(action_str) if action_str in [a.value for a in ActionType] else ActionType.confrontation

                moments.append(SceneMoment(
                    moment_id=str(uuid.uuid4())[:12],
                    scene_title=item.get("scene_title", ""),
                    description=item.get("description", "")[:200],
                    primary_emotion=emotion,
                    action_type=action,
                    characters_involved=item.get("characters_involved", [])[:3],
                    visual_keywords=item.get("visual_keywords", [])[:5],
                    importance_rank=max(1, min(5, item.get("importance_rank", 3))),
                    source_chapter_index=item.get("source_chapter_index", 0),
                ))
            except Exception:
                continue

        return moments

    # ------------------------------------------------------------------
    # Heuristic fallback
    # ------------------------------------------------------------------

    def _extract_heuristic(self, pkg: TextPackage) -> tuple[List[SceneMoment], str | None]:
        """Keyword + pattern heuristic extraction. Used when Qwen is unavailable."""
        try:
            full_text = self._merge_text(pkg)
            chapters = self._split_chapters(full_text) if pkg.chapters else [full_text]
            moments: List[SceneMoment] = []

            for chapter_idx, chapter_text in enumerate(chapters):
                if len(moments) >= self._max_moments:
                    break
                chapter_moments = self._extract_from_chapter(chapter_text, chapter_idx)
                remaining = self._max_moments - len(moments)
                moments.extend(chapter_moments[:remaining])

            if not moments:
                moments = self._extract_from_chapter(full_text, 0)
                moments = moments[: self._max_moments]

            self._rank_moments(moments)
            return moments, None
        except Exception as e:
            return [], str(e)

    def _merge_text(self, pkg: TextPackage) -> str:
        return pkg.intro + "\n\n" + "\n\n".join(pkg.chapters)

    def _split_chapters(self, text: str) -> list[str]:
        parts = CHAPTER_SPLIT_PATTERN.split(text)
        if len(parts) <= 1:
            return [text]
        chapters: list[str] = []
        current = ""
        for part in parts:
            if CHAPTER_SPLIT_PATTERN.match(part):
                if current.strip():
                    chapters.append(current.strip())
                current = part
            else:
                current += "\n" + part
        if current.strip():
            chapters.append(current.strip())
        return chapters if chapters else [text]

    def _extract_from_chapter(self, text: str, chapter_idx: int) -> List[SceneMoment]:
        moments: List[SceneMoment] = []
        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

        for para in paragraphs:
            if len(para) < 10:
                continue
            emotion = self._detect_emotion(para)
            action = self._detect_action(para)
            if emotion is None and action is None:
                continue

            moment_id = str(uuid.uuid4())[:12]
            scene_title = self._build_scene_title(
                emotion or MomentEmotion.tension,
                action or ActionType.confrontation,
            )
            chars = self._extract_characters(para)
            keywords = self._extract_visual_keywords(para)

            moments.append(SceneMoment(
                moment_id=moment_id,
                scene_title=scene_title,
                description=para[:200],
                primary_emotion=emotion or MomentEmotion.tension,
                action_type=action or ActionType.confrontation,
                characters_involved=list(chars)[:3],
                visual_keywords=keywords[:5],
                importance_rank=5,
                source_chapter_index=chapter_idx,
            ))
            if len(moments) >= 3:
                break

        return moments

    def _detect_emotion(self, text: str) -> MomentEmotion | None:
        lower_text = text.lower()
        scores: dict[MomentEmotion, int] = {}
        for emotion, keywords in EMOTION_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw.lower() in lower_text)
            if score > 0:
                scores[emotion] = score
        return max(scores, key=scores.get) if scores else None

    def _detect_action(self, text: str) -> ActionType | None:
        lower_text = text.lower()
        scores: dict[ActionType, int] = {}
        for action, keywords in ACTION_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw.lower() in lower_text)
            if score > 0:
                scores[action] = score
        return max(scores, key=scores.get) if scores else None

    def _extract_characters(self, text: str) -> set[str]:
        """Extract likely character names using context-verb anchors.

        Filters against stopwords and non-name character frequency.
        """
        _NON_NAME_CHARS = set(
            "的一了是我不在人们有来他这上着个地到大里说就去得也那会主时出下为生能而行过子得成就可知话所以但如果和其中然后于之才能本无把太自己么只没还将起用当次好看文对于进心学如都同现很比又作家长之见所头面公前正方民日手经后想法气事小关问点但重应本来找去父些子们定以真如主很新可没将老天不其然何时将别关战争幸福快乐幸运未来想要其他只有感觉知道看见听见"
        )
        chars: set[str] = set()
        for m in CHARACTER_PATTERN.finditer(text):
            name = m.group("name").strip()
            if len(name) < 2 or name in _NAME_STOPWORDS:
                continue
            non_name_count = sum(1 for c in name if c in _NON_NAME_CHARS)
            if non_name_count >= len(name) * 0.5:
                continue
            chars.add(name)
        return chars

    def _extract_visual_keywords(self, text: str) -> list[str]:
        visual_hints = [
            "\u5251", "\u5200", "\u8840", "\u706b", "\u96f7", "\u98ce", "\u96e8",
            "\u96ea", "\u6708", "\u661f", "\u5149", "\u6697", "\u5f71",
            "\u9f99", "\u51e4", "\u864e", "\u72fc", "\u9e70",
            "\u5c71", "\u6d77", "\u5929", "\u5730", "\u4e91", "\u96fe",
            "\u5bab\u6bbf", "\u57ce\u6c60", "\u6218\u573a", "\u8352\u539f",
            "\u773c\u795e", "\u6cea\u6c34", "\u7b11\u5bb9", "\u53cc\u624b",
            "sword", "blade", "blood", "fire", "flame", "thunder",
            "dragon", "phoenix", "star", "moon", "shadow", "light",
        ]
        lower = text.lower()
        found: list[str] = []
        for kw in visual_hints:
            if kw.lower() in lower and kw not in found:
                found.append(kw)
        return found[:5]

    def _build_scene_title(self, emotion: MomentEmotion, action: ActionType) -> str:
        emotion_labels: dict[MomentEmotion, str] = {
            MomentEmotion.rage: "\u6012\u706b",
            MomentEmotion.despair: "\u7edd\u5883",
            MomentEmotion.hope: "\u5e0c\u671b",
            MomentEmotion.love: "\u6e29\u67d4",
            MomentEmotion.fear: "\u6050\u60e7",
            MomentEmotion.awe: "\u9707\u64bc",
            MomentEmotion.determination: "\u575a\u5b9a",
            MomentEmotion.sorrow: "\u60b2\u4f24",
            MomentEmotion.triumph: "\u80dc\u5229",
            MomentEmotion.tension: "\u7d27\u5f20",
        }
        action_labels: dict[ActionType, str] = {
            ActionType.confrontation: "\u5bf9\u5cd9",
            ActionType.discovery: "\u53d1\u73b0",
            ActionType.transformation: "\u8710\u53d8",
            ActionType.sacrifice: "\u727a\u7272",
            ActionType.departure: "\u79bb\u522b",
            ActionType.arrival: "\u964d\u4e34",
            ActionType.battle_climax: "\u6fc0\u6218",
            ActionType.intimate_moment: "\u4eb2\u5bc6",
            ActionType.betrayal: "\u80cc\u53db",
            ActionType.awakening: "\u89c9\u9192",
        }
        return f"{emotion_labels.get(emotion, '\u7d27\u5f20')}\u00b7{action_labels.get(action, '\u5bf9\u5cd9')}"

    def _rank_moments(self, moments: List[SceneMoment]) -> None:
        action_weight = {
            ActionType.battle_climax: 5,
            ActionType.transformation: 5,
            ActionType.sacrifice: 4,
            ActionType.confrontation: 3,
            ActionType.awakening: 3,
            ActionType.betrayal: 3,
            ActionType.discovery: 2,
            ActionType.arrival: 2,
            ActionType.departure: 1,
            ActionType.intimate_moment: 1,
        }
        emotion_weight = {
            MomentEmotion.rage: 5,
            MomentEmotion.despair: 5,
            MomentEmotion.triumph: 5,
            MomentEmotion.awe: 4,
            MomentEmotion.fear: 3,
            MomentEmotion.determination: 3,
            MomentEmotion.love: 2,
            MomentEmotion.hope: 2,
            MomentEmotion.sorrow: 2,
            MomentEmotion.tension: 1,
        }
        for m in moments:
            aw = action_weight.get(m.action_type, 1)
            ew = emotion_weight.get(m.primary_emotion, 1)
            m.importance_rank = max(1, 6 - ((aw + ew) // 2))
        moments.sort(key=lambda m: m.importance_rank)
