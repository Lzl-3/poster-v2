import json
import re
from typing import List, Optional
from src.contracts.schemas import StoryFactTable, TitleCandidate
from src.config.settings import settings
import requests

class TitleEngine:
    """Generate poster titles from StoryFactTable facts.

    Rules:
    1. Only reference confirmed facts from StoryFactTable
    2. No abstract phrases like "" (humiliate · kill to wake up)
    3. No middle dot "·" connecting titles
    4. 8-14 Chinese characters per title
    5. Preferred structures:
       - situation + strong action
       - humiliation + counterattack
       - identity contrast + final result
       - crisis + decisive action
    6. Generate 10 candidates
    7. Score by: story_clarity, conflict_intensity, language_naturalness,
       click_desire, image_match
    8. Output: title, highlight_text, subtitle, score, reason
    9. Never fabricate events not in the novel
    """

    # Structure templates (fill with facts)
    STRUCTURES = [
        "situation_action",       # {situation} + {strong_action}
        "humiliation_counter",    # {humiliation} + {counterattack}
        "identity_result",        # {identity_contrast} + {result}
        "crisis_decisive",        # {crisis} + {decisive_action}
    ]

    # Action vocabulary for title generation
    STRONG_ACTIONS = [
        "逆天改命", "一剑斩神", "破而后立", "血染苍穹",
        "绝地反击", "踏碎凌霄", "万剑归宗", "逆流而上",
        "刀锋所向", "独步天下", "焚天灭地", "一剑封神",
        "浴血重生", "破茧成蝶", "斩尽仇敌", "弑神证道",
    ]

    SITUATIONS = [
        "身陷绝境", "囚笼困兽", "万劫不复", "四面楚歌",
        "命悬一线", "众叛亲离", "身负血仇", "步步杀机",
        "天罗地网", "九死一生", "深渊仰望", "血海深仇",
    ]

    IDENTITY_CONTRASTS = [
        "废柴", "囚徒", "弃子", "蝼蚁", "凡人",
        "无名之辈", "落魄少年", "罪人之后",
    ]

    RESULTS = [
        "称霸天下", "君临九天", "威震八方", "逆天成神",
        "独尊万界", "掌御乾坤", "天下无双", "万古流芳",
        "封神之路", "血债血偿",
    ]

    HUMILIATIONS = [
        "受尽屈辱", "尊严扫地", "忍辱负重", "百般欺凌",
        "身败名裂", "一无所有",
    ]

    COUNTERATTACKS = [
        "王者归来", "浴血复仇", "以牙还牙", "加倍奉还",
        "一雪前耻", "翻身做主",
    ]

    CRISES = [
        "大敌当前", "生死一线", "末日降临", "天劫将至",
        "宗门覆灭", "天地崩塌",
    ]

    DECISIVE_ACTIONS = [
        "绝境突破", "一剑定乾坤", "舍命一搏", "背水一战",
        "破釜沉舟", "逆转天命",
    ]

    # Characters/words that must NOT appear in titles
    FORBIDDEN_PATTERNS = [
        "·",                     # middle dot separator
    ]

    # Pattern for detecting abstract/"AI-feeling" phrases
    ABSTRACT_PATTERNS = [
        r"杀醒", r"羞辱", r"痛醒", r"哭醒", r"爱醒",
    ]

    def __init__(self):
        self.api_base = settings.QWEN_BASE_URL
        self.api_key = settings.QWEN_API_KEY
        self.model = settings.QWEN_MODEL_NAME

    def generate(self, facts: StoryFactTable) -> List[TitleCandidate]:
        """Generate 10 title candidates from StoryFactTable."""
        try:
            # Primary: try rule-based generation (fast, reliable)
            candidates = self._generate_rule_based(facts)
            if len(candidates) < 10:
                # Try LLM to fill remaining slots
                try:
                    llm_candidates = self._generate_via_llm(facts, remaining=10 - len(candidates))
                    candidates.extend(llm_candidates)
                except Exception:
                    pass  # Rule-based is sufficient

            # Deduplicate and trim to 10
            seen = set()
            unique = []
            for c in candidates:
                if c.title not in seen:
                    seen.add(c.title)
                    unique.append(c)
            candidates = unique[:10]

            # Score all candidates
            for c in candidates:
                c.score, c.scores, c.reason = self._score_candidate(c, facts)

            # Sort by score descending
            candidates.sort(key=lambda c: c.score, reverse=True)

            return candidates
        except Exception as e:
            return [TitleCandidate(
                title=facts.protagonist.name[:4] + "传奇",
                highlight_text=facts.protagonist.name[:4],
                subtitle=facts.conflict,
                score=50.0,
                reason=f"Fallback: {e}",
            )]

    def _generate_rule_based(self, facts: StoryFactTable) -> List[TitleCandidate]:
        """Generate titles using rule-based templates filled with facts."""
        candidates: List[TitleCandidate] = []
        proto_name = facts.protagonist.name
        identity = facts.protagonist.identity
        conflict = facts.conflict
        setting = facts.setting
        symbols = facts.visual_symbols

        # Extract key elements from facts
        has_sword = any("sword" in s.lower() or "剑" in s for s in symbols)
        has_chains = any("chain" in s.lower() or "链" in s for s in symbols)
        has_blood = any("blood" in s.lower() or "血" in s for s in symbols)
        has_coffin = any("coffin" in s.lower() or "棺" in s for s in symbols)

        is_prisoner = "prisoner" in identity.lower() or "囚" in identity
        is_cultivator = "cultivator" in identity.lower() or "修" in identity
        is_revenge = "revenge" in conflict.lower() or "复仇" in conflict

        # Build title parts from facts
        situation = []
        if is_prisoner:
            situation.append("囚笼困兽")
        if has_chains:
            situation.append("身陷绝境")
        if not situation:
            situation.append("步步杀机")

        counter = []
        if is_revenge:
            if has_sword:
                counter.append("一剑斩神")
            elif has_blood:
                counter.append("血染苍穹")
            else:
                counter.append("浴血复仇")
        else:
            if has_sword:
                counter.append("万剑归宗")
            else:
                counter.append("破而后立")

        # Generate titles using different structures
        # Structure 1: situation + strong action
        for sit in situation[:2]:
            for act in (counter[:1] + self.STRONG_ACTIONS[:1]):
                title = sit + act
                if 8 <= len(title) <= 14 and not self._is_abstract(title):
                    candidates.append(TitleCandidate(
                        title=title,
                        highlight_text=act,
                        subtitle=self._build_subtitle(facts),
                    ))

        # Structure 2: humiliation + counterattack
        if is_revenge:
            for hum in ["忍辱负重", "受尽屈辱"]:
                for cnt in counter[:2]:
                    title = hum + cnt
                    if 8 <= len(title) <= 14 and not self._is_abstract(title):
                        candidates.append(TitleCandidate(
                            title=title,
                            highlight_text=cnt,
                            subtitle=self._build_subtitle(facts),
                        ))

        # Structure 3: identity contrast + result
        identity_words = []
        if is_prisoner:
            identity_words.append("囚徒")
        elif is_cultivator:
            identity_words.append("修者")
        else:
            identity_words.append("凡人")

        for iw in identity_words[:2]:
            for res in ["逆天成神", "一剑封神", "独步天下"]:
                title = iw + res
                if 8 <= len(title) <= 14 and not self._is_abstract(title):
                    candidates.append(TitleCandidate(
                        title=title,
                        highlight_text=res,
                        subtitle=self._build_subtitle(facts),
                    ))

        # Structure 4: crisis + decisive action
        for crisis in ["生死一线", "九死一生"]:
            for act in ["破釜沉舟", "绝境突破", "一剑定乾坤"]:
                title = crisis + act
                if 8 <= len(title) <= 14 and not self._is_abstract(title):
                    candidates.append(TitleCandidate(
                        title=title,
                        highlight_text=act,
                        subtitle=self._build_subtitle(facts),
                    ))

        # Add some concrete action-based titles
        action_titles = []
        if is_revenge and has_sword:
            action_titles = [
                ("血仇之路", "血仇", "仙侠世界 | 复仇"),
                ("复仇之剑", "复仇之剑", "仙侠世界 | 强者归来"),
                ("逆天复仇", "逆天", "以血还血 | 以牙还牙"),
            ]
        elif has_sword:
            action_titles = [
                ("剑指苍穹", "剑指苍穹", "仙侠世界 | 强者之路"),
                ("万剑归宗", "万剑归宗", "剑道巅峰 | 独步天下"),
                ("一剑封神", "一剑封神", "仙侠世界 | 封神之路"),
            ]
        elif is_revenge:
            action_titles = [
                ("血债血偿", "血债血偿", "复仇之路 | 以命搏命"),
                ("王者归来", "王者归来", "忍辱负重 | 浴火重生"),
            ]

        for title, hl, sub in action_titles:
            if 8 <= len(title) <= 14 and not self._is_abstract(title):
                candidates.append(TitleCandidate(
                    title=title, highlight_text=hl, subtitle=sub,
                ))

        return candidates

    def _build_subtitle(self, facts: StoryFactTable) -> str:
        """Build a contextual subtitle from facts."""
        parts = []
        if facts.setting:
            parts.append(facts.setting)
        if facts.conflict:
            parts.append(facts.conflict)

        if facts.protagonist.name and not facts.protagonist.name.startswith("ERROR"):
            identity_str = facts.protagonist.identity or ""
            if identity_str:
                parts.insert(0, f"{facts.protagonist.name} | {identity_str}")

        return " | ".join(parts) if parts else ""

    def _is_abstract(self, title: str) -> bool:
        """Check if title contains abstract/AI-like phrasing."""
        for pattern in self.ABSTRACT_PATTERNS:
            if re.search(pattern, title):
                return True
        for fb in self.FORBIDDEN_PATTERNS:
            if fb in title:
                return True
        return False

    def _validate_title(self, title: str) -> bool:
        """Validates a title against all rules."""
        # Rule 3: no middle dot
        if "·" in title:
            return False
        # Rule 4: 8-14 chars
        if len(title) < 8 or len(title) > 14:
            return False
        # Rule 2: no abstract phrases
        if self._is_abstract(title):
            return False
        return True

    def _score_candidate(self, candidate: TitleCandidate, facts: StoryFactTable) -> tuple[float, dict, str]:
        """Score a title candidate on 5 dimensions. Returns (score, scores_dict, reason)."""
        scores = {
            "story_clarity": self._score_story_clarity(candidate.title, facts),
            "conflict_intensity": self._score_conflict(candidate.title, facts),
            "language_naturalness": self._score_naturalness(candidate.title),
            "click_desire": self._score_click_desire(candidate.title, facts),
            "image_match": self._score_image_match(candidate.title, facts),
        }
        total = sum(scores.values()) / len(scores) * 10  # Scale to 0-100
        total = min(100, max(0, total))

        # Build reason
        top_dim = max(scores, key=scores.get)
        dim_labels = {
            "story_clarity": "故事明确度",
            "conflict_intensity": "冲突强度",
            "language_naturalness": "语言自然度",
            "click_desire": "点击欲望",
            "image_match": "画面匹配度",
        }
        reason = f"最优维度: {dim_labels.get(top_dim, top_dim)}({scores[top_dim]:.0f})"

        return round(total, 1), scores, reason

    def _score_story_clarity(self, title: str, facts: StoryFactTable) -> float:
        """How clearly does the title reflect the story facts?"""
        score = 5.0
        # Check if title contains protagonist name or identity keywords
        if facts.protagonist.name and facts.protagonist.name in title:
            score += 2.0
        if facts.conflict:
            conflict_kw = {
                "revenge": ["仇", "复仇", "报", "恨"],
                "survival": ["生", "存", "活", "逃"],
                "power": ["霸", "尊", "王", "帝"],
                "redemption": ["重生", "新", "改"],
                "romance": ["情", "爱", "恋"],
            }
            for kw in conflict_kw.get(facts.conflict, []):
                if kw in title:
                    score += 1.5
                    break
        return min(10, max(1, score))

    def _score_conflict(self, title: str, facts: StoryFactTable) -> float:
        """How intense is the conflict conveyed?"""
        score = 5.0
        intensity_words = [
            "绝", "死", "杀", "灭", "斩", "焚", "破",
            "血", "仇", "怒", "战", "毁", "崩", "劫",
        ]
        count = sum(1 for w in intensity_words if w in title)
        score += count * 1.2
        return min(10, max(1, score))

    def _score_naturalness(self, title: str) -> float:
        """How natural does the Chinese text sound?"""
        score = 6.0
        # Penalize abstract/unnatural patterns
        if self._is_abstract(title):
            score -= 5.0
        # Penalize middle dot
        if "·" in title:
            score -= 4.0
        # Bonus for proper length
        if 10 <= len(title) <= 12:
            score += 2.0
        # Penalty for repeating characters
        for i in range(len(title) - 2):
            if title[i] == title[i+1] == title[i+2]:
                score -= 2.0
                break
        return min(10, max(1, score))

    def _score_click_desire(self, title: str, facts: StoryFactTable) -> float:
        """How likely is this title to make someone want to click?"""
        score = 5.0
        click_words = [
            "逆天", "斩神", "封神", "弑神", "归来",
            "王者", "独步", "天下", "无双", "复仇",
            "浴血", "重生", "破茧", "逆袭",
        ]
        count = sum(1 for w in click_words if w in title)
        score += count * 1.5
        # Bonus for action-oriented
        action_chars = ["斩", "破", "杀", "灭", "焚", "逆", "踏", "战"]
        if any(ac in title for ac in action_chars):
            score += 1.0
        return min(10, max(1, score))

    def _score_image_match(self, title: str, facts: StoryFactTable) -> float:
        """How well does the title match potential cover imagery?"""
        score = 5.0
        visual_title_words = {
            "剑": ["sword", "剑", "刃"],
            "血": ["blood", "血", "红"],
            "火": ["fire", "火", "焚", "焰"],
            "天": ["sky", "天", "苍穹", "九"],
            "暗": ["dark", "暗", "影", "黑"],
            "光": ["light", "光", "明"],
            "链": ["chain", "链", "锁"],
        }
        for symbol in facts.visual_symbols:
            for kw_group in visual_title_words.values():
                if symbol.lower() in [s.lower() for s in kw_group]:
                    if any(kw in title for kw in kw_group):
                        score += 1.5
                        break
        return min(10, max(1, score))

    def _generate_via_llm(self, facts: StoryFactTable, remaining: int = 5) -> List[TitleCandidate]:
        """Use Qwen LLM to generate additional title candidates."""
        facts_text = f"""
Protagonist: {facts.protagonist.name} ({facts.protagonist.identity})
Gender: {facts.protagonist.gender.value}
Conflict: {facts.conflict}
Setting: {facts.setting}
Visual Symbols: {", ".join(facts.visual_symbols)}
Female Roles: {", ".join(facts.female_roles)}
Temperament: {facts.protagonist.temperament}
"""

        system = """You are a Chinese web novel poster title expert. Generate poster titles.

RULES (MUST FOLLOW):
1. Only use information EXTRACTED from the facts below
2. Do NOT use middle dot "·" as separator
3. Each title MUST be 8-14 Chinese characters
4. Do NOT use abstract phrases like "羞辱杀醒" or "忍痛觉醒"
5. Use concrete, visual, action-oriented language
6. Preferred structures: situation+action, humiliation+counterattack, identity+result
7. Each title must feel like a real novel poster title

Return ONLY valid JSON:
{
  "titles": [
    {
      "title": "concrete Chinese title 8-14 chars",
      "highlight_text": "part to highlight in red (2-4 chars)",
      "subtitle": "short subtitle describing the scene"
    }
  ]
}
"""

        try:
            resp = requests.post(
                f"{self.api_base}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": f"Generate {remaining} poster titles:\n\n{facts_text}\n\nReturn JSON only:"},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1024,
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = data["choices"][0]["message"]["content"].strip()
            raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
            raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE)
            parsed = json.loads(raw)

            candidates = []
            for item in parsed.get("titles", [])[:remaining]:
                title = item.get("title", "").strip()
                if self._validate_title(title):
                    candidates.append(TitleCandidate(
                        title=title,
                        highlight_text=item.get("highlight_text", ""),
                        subtitle=item.get("subtitle", ""),
                    ))
            return candidates
        except Exception:
            return []
