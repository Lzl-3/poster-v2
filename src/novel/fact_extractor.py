"""Extract structured facts from novel text via Qwen LLM API.

V2: Retry with exponential backoff, evidence tracking, status/source reporting,
    mandatory field validation, no fantasy-default symbol injection.
"""

import json, re, time, requests
from typing import Optional
from src.contracts.schemas import (
    TextPackage, StoryFactTable, Protagonist, Gender, AgeGroup,
    ExtractionResult, ExtractionStatus,
)
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class FactExtractor:
    """Extract protagonist facts, conflict, setting, visual symbols from novel text.

    V2 changes:
    - 3 retries with exponential backoff on network errors
    - Returns ExtractionResult with status/source/evidence
    - No hardcoded fantasy visual_symbols in heuristic
    - Mandatory field validation
    - Heuristic fallback only when ALLOW_HEURISTIC_FALLBACK=true
    """

    # Heuristic lists -- strictly text-derived, NO fantasy defaults
    CONFLICT_KEYWORDS = {
        "revenge": [r"复仇", r"报仇", r"血仇", r"血债", r"恨意", r"revenge"],
        "survival": [r"生存", r"活命", r"活下去", r"保命", r"求生", r"survival"],
        "power": [r"争霸", r"称霸", r"权力", r"掌控", r"统治", r"power", r"dominate"],
        "redemption": [r"重生", r"赎罪", r"弥补", r"悔改", r"redemption"],
        "romance": [r"爱情", r"恋爱", r"痴情", r"romance", r"love"],
    }

    SETTING_KEYWORDS = {
        "xianxia": [r"修仙", r"修真", r"筑基", r"金丹", r"元婴", r"渡劫", r"飞升", r"仙"],
        "fantasy": [r"魔法", r"魔力", r"巫师", r"精灵", r"龙", r"magic"],
        "urban": [r"都市", r"城市", r"公司", r"学校", r"现代", r"都市"],
        "ancient": [r"古代", r"皇", r"帝", r"王", r"将军", r"丞相", r"宫"],
        "post-apocalyptic": [r"末世", r"丧尸", r"废土", r"末日"],
        "sci-fi": [r"科幻", r"机甲", r"星际", r"太空", r"飞船"],
        "martial": [r"武林", r"江湖", r"武功", r"内功", r"侠"],
    }

    GENDER_MALE_HINTS = [
        "他", "he", "his", "him", "man", "boy", "male",
        "少年", "男子", "男", "公子", "皇子", "王爷",
    ]
    GENDER_FEMALE_HINTS = [
        "她", "she", "her", "hers", "woman", "girl", "female",
        "少女", "女子", "女", "公主", "皇后",
    ]

    # Names that are never protagonist names
    NAME_STOPWORDS = {
        "系统", "开局", "第一章", "修仙", "绽绽", "穿越",
        "重生", "可以", "如果", "因为", "但是", "不过",
        "然而", "虽然", "所以", "什么", "怎么", "为什么",
        "不会", "没有", "他们", "她们", "它们",
        "那个人", "这个人", "没有人", "有一天",
    }

    def __init__(self):
        self.api_base = settings.QWEN_BASE_URL
        self.api_key = settings.QWEN_API_KEY
        self.model = settings.QWEN_MODEL_NAME
        self.max_retries = settings.LLM_MAX_RETRIES
        self.backoff_base = settings.LLM_RETRY_BACKOFF_BASE
        self.request_timeout = settings.LLM_REQUEST_TIMEOUT
        self._full_text = ""

    # ==================================================================
    # Public API
    # ==================================================================

    def extract(self, pkg: TextPackage) -> ExtractionResult:
        """Extract StoryFactTable with retry, evidence, and status tracking.

        Returns ExtractionResult, not (StoryFactTable, error).
        """
        result = ExtractionResult(
            llm_endpoint=self.api_base,
            model_name=self.model,
        )

        try:
            self._full_text = self._merge_text(pkg)

            # Primary: try LLM with retry
            llm_ok = self._extract_via_llm_with_retry(pkg, result)

            if llm_ok:
                result.source = "llm"
                result.status = ExtractionStatus.llm_success
                self._validate_result(result)
                return result

            # LLM failed -- check if heuristic fallback is allowed
            if settings.ALLOW_HEURISTIC_FALLBACK:
                result.warnings.append("LLM extraction failed, using heuristic fallback (DEGRADED MODE)")
                result.fallback_triggered = True
                self._extract_heuristic(pkg, result)
                result.source = "heuristic"
                result.status = ExtractionStatus.fallback_partial
                self._validate_result(result)
                return result

            # No fallback allowed -- return failed
            result.status = ExtractionStatus.failed
            result.schema_valid = False
            result.warnings.append("LLM extraction failed and heuristic fallback is disabled")
            return result

        except Exception as e:
            result.status = ExtractionStatus.failed
            result.error = str(e)
            result.warnings.append(f"Unexpected error: {e}")
            return result

    # ==================================================================
    # LLM extraction with retry
    # ==================================================================

    def _extract_via_llm_with_retry(self, pkg: TextPackage, result: ExtractionResult) -> bool:
        """Call Qwen LLM with retry + exponential backoff. Returns True on success."""
        text_sample = self._full_text[:4000]

        system = """You are a novel analysis expert. Extract structured information from the given Chinese web novel text.
Return ONLY valid JSON, no markdown, no explanation. The JSON must follow this schema:

{
  "protagonist": {
    "name": "character name in Chinese (2-4 chars), or empty string if unclear",
    "gender": "male" or "female" or "unknown",
    "age_group": "child" or "teen" or "young_adult" or "adult" or "middle_aged" or "elder" or "unknown",
    "identity": "brief role/status e.g. cultivator, student, farmer",
    "appearance": "brief physical description",
    "temperament": "personality traits",
    "abilities": ["ability1", "ability2"]
  },
  "female_roles": ["female_name1", "female_name2"],
  "conflict": "main conflict theme: revenge, survival, power, redemption, or romance",
  "setting": "world setting: xianxia, fantasy, urban, ancient, post-apocalyptic, sci-fi, or martial",
  "visual_symbols": [],
  "visual_forbidden": [],
  "evidence": {
    "protagonist_name": "exact sentence or phrase from text that proves the protagonist name",
    "protagonist_identity": "exact sentence or phrase from text that proves the identity",
    "female_role_1": "exact sentence from text mentioning female character",
    "core_conflict": "exact sentence from text showing main conflict",
    "setting": "exact sentence from text indicating world setting",
    "visual_symbol_1": "exact sentence from text containing a key visual symbol"
  }
}

Rules:
- protagonist.name MUST be a real character name (2-4 Chinese characters), NOT words like 系统, 开局, 第一章, 修仙, 绽绽
- If you cannot find the protagonist name, set name to "" 
- female_roles MUST be actual female character NAMES from the text
- conflict must be one word from the list
- setting must be one word from the list
- visual_symbols: list ONLY objects/elements that are SPECIFICALLY MENTIONED in the text. Do NOT add generic fantasy symbols like "sword", "dragon", "fire" unless they actually appear in the text.
- visual_forbidden: elements that should NOT appear in cover art based on the story setting
- evidence: provide the EXACT sentence or phrase from the original text that proves each field
"""

        user = f"""Analyze this Chinese web novel and extract structured facts:

TITLE: {pkg.book_title}
GENRE: {pkg.genre}

TEXT:
{text_sample}

Return JSON only:"""

        for attempt in range(self.max_retries):
            result.retry_count = attempt
            try:
                raw = self._call_qwen(system, user)
                if raw:
                    success = self._parse_llm_response(raw, result)
                    if success:
                        return True
                    result.warnings.append(f"LLM returned invalid JSON on attempt {attempt+1}")
                else:
                    result.warnings.append(f"LLM returned empty response on attempt {attempt+1}")
            except requests.ConnectionError as e:
                result.warnings.append(f"Connection error on attempt {attempt+1}: {e}")
            except requests.Timeout as e:
                result.warnings.append(f"Timeout on attempt {attempt+1}: {e}")
            except requests.HTTPError as e:
                result.warnings.append(f"HTTP error on attempt {attempt+1}: {e}")
            except json.JSONDecodeError as e:
                result.warnings.append(f"JSON parse error on attempt {attempt+1}: {e}")
            except Exception as e:
                result.warnings.append(f"Unexpected LLM error on attempt {attempt+1}: {e}")

            if attempt < self.max_retries - 1:
                delay = self.backoff_base ** attempt
                time.sleep(delay)

        return False

    def _call_qwen(self, system_prompt: str, user_prompt: str) -> str:
        """Call Qwen OpenAI-compatible API. Raises specific exceptions."""
        resp = requests.post(
            f"{self.api_base}/chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.1,
                "max_tokens": 2048,
            },
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=(10, self.request_timeout),
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()

    def _parse_llm_response(self, raw: str, result: ExtractionResult) -> bool:
        """Parse LLM JSON response into StoryFactTable. Returns True on success."""
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE)
        raw = raw.strip()

        data = json.loads(raw)
        proto_data = data.get("protagonist", {})
        evidence_data = data.get("evidence", {})

        # --- Protagonist ---
        name = proto_data.get("name", "").strip()
        if not name or name in self.NAME_STOPWORDS:
            name = "ERROR: 未提取到主角名"

        result.facts.protagonist = Protagonist(
            name=name,
            gender=Gender(proto_data.get("gender", "unknown")),
            age_group=AgeGroup(proto_data.get("age_group", "unknown")),
            identity=proto_data.get("identity", "")[:200],
            appearance=proto_data.get("appearance", "")[:200],
            temperament=proto_data.get("temperament", "")[:200],
            abilities=proto_data.get("abilities", [])[:5],
        )

        # --- Female roles ---
        result.facts.female_roles = data.get("female_roles", [])[:5]

        # --- Conflict ---
        conflict = data.get("conflict", "").lower().strip()
        valid_conflicts = ["revenge", "survival", "power", "redemption", "romance"]
        result.facts.conflict = conflict if conflict in valid_conflicts else "survival"

        # --- Setting ---
        setting = data.get("setting", "").lower().strip()
        valid_settings = ["xianxia", "fantasy", "urban", "ancient",
                         "post-apocalyptic", "sci-fi", "martial",
                         "修真", "玄幻", "都市", "古代", "末世", "星际", "武侠"]
        result.facts.setting = setting if setting in valid_settings else "fantasy"

        # --- Visual symbols ---
        raw_symbols = data.get("visual_symbols", [])
        result.facts.visual_symbols = [s for s in raw_symbols if isinstance(s, str) and len(s.strip()) > 0][:5]

        # --- Forbidden ---
        forbidden = data.get("visual_forbidden", [])
        forbidden.extend(["logo", "watermark", "text on image", "low quality", "blurry"])
        result.facts.visual_forbidden = forbidden

        # --- Evidence ---
        evidence_fields = {
            "protagonist.name": evidence_data.get("protagonist_name", ""),
            "protagonist.identity": evidence_data.get("protagonist_identity", ""),
            "female_roles": evidence_data.get("female_role_1", ""),
            "core_conflict": evidence_data.get("core_conflict", ""),
            "setting": evidence_data.get("setting", ""),
            "visual_symbols": evidence_data.get("visual_symbol_1", ""),
        }
        result.evidence = {k: v for k, v in evidence_fields.items() if v}

        return True

    # ==================================================================
    # Heuristic fallback (only when ALLOW_HEURISTIC_FALLBACK=true)
    # ==================================================================

    def _extract_heuristic(self, pkg: TextPackage, result: ExtractionResult):
        """Heuristic extraction from text. Only used when explicitly allowed."""
        text = self._full_text

        result.facts.protagonist = self._heuristic_protagonist(text, pkg.book_title, result)
        result.facts.female_roles = self._heuristic_female_roles(text, result)
        result.facts.conflict = self._heuristic_conflict(text)
        result.facts.setting = self._heuristic_setting(text)
        result.facts.visual_symbols = self._heuristic_visual_symbols(text)
        result.facts.visual_forbidden = self._heuristic_forbidden(text)

    def _heuristic_protagonist(self, text: str, title: str, result: ExtractionResult) -> Protagonist:
        """Extract protagonist using character name frequency analysis on text."""
        p = Protagonist()

        # Pattern: 2-3 Chinese char name followed by speech/action verb
        name_pattern = re.compile(
            r"(?P<name>[\u4e00-\u9fff]{2,3})(?:说|道|问|喊|叫|吼|喝|看|望|盯|瞪|瞧|瞅|站|坐|走|跑|飞|跳|想|笑|哭|怒|叹|点头|摇头|挥手|抬手|转身|心中|眼中|嘴角|脸色|突然|忽然|猛地|缓缓|冷冷|淡淡|轻轻|微微|深深|正在|忽觉|不由)"
        )
        name_counts = {}
        for m in name_pattern.finditer(text):
            n = m.group("name").strip()
            if len(n) >= 2 and n not in self.NAME_STOPWORDS:
                name_counts[n] = name_counts.get(n, 0) + 1

        if name_counts:
            p.name = max(name_counts, key=name_counts.get)
            # Find evidence
            idx = text.find(p.name)
            if idx >= 0:
                start = max(0, idx - 20)
                end = min(len(text), idx + 40)
                result.evidence["protagonist.name"] = text[start:end].strip()[:80]

        # Identity heuristic
        identity_hints = {
            "cultivator": [r"修为", r"修炼", r"灵气", r"丹田", r"筑基", r"金丹", r"元婴"],
            "student": [r"学院", r"学生", r"老师", r"考试", r"班级"],
            "soldier": [r"士兵", r"军队", r"战场", r"将军"],
            "merchant": [r"经商", r"店铺", r"买卖", r"生意"],
            "doctor": [r"医生", r"医院", r"手术", r"患者"],
            "farmer": [r"田", r"种地", r"农", r"庄稼"],
        }
        for identity_type, patterns in identity_hints.items():
            for pat in patterns:
                if re.search(pat, text):
                    p.identity = identity_type
                    break
            if p.identity:
                break

        return p

    def _heuristic_female_roles(self, text: str, result: ExtractionResult) -> list:
        """Extract female character names using gender-prefix anchors."""
        patterns = [
            r"(?:女主|女配|师妹|师姐|公主|小姐|姑娘|圣女|夫人|姑娘)[：:]?\s*(?P<name>[\u4e00-\u9fff]{2,4})",
            r"她(?:叫|名|是)?\s*(?P<name>[\u4e00-\u9fff]{2,3})",
        ]
        roles = []
        for pat in patterns:
            for m in re.finditer(pat, text):
                name = m.group("name").strip()
                if len(name) >= 2 and name not in self.NAME_STOPWORDS and name not in roles:
                    roles.append(name)
                    if len(roles) >= 5:
                        break

        if roles and roles[0]:
            idx = text.find(roles[0])
            if idx >= 0:
                start = max(0, idx - 15)
                end = min(len(text), idx + 35)
                result.evidence["female_roles"] = text[start:end].strip()[:80]

        return roles

    def _heuristic_conflict(self, text: str) -> str:
        """Detect conflict from keyword matches in text only."""
        for theme, kws in self.CONFLICT_KEYWORDS.items():
            for kw in kws:
                if re.search(kw, text):
                    return theme
        return "survival"

    def _heuristic_setting(self, text: str) -> str:
        """Detect setting from keyword matches in text only."""
        for s, kws in self.SETTING_KEYWORDS.items():
            for kw in kws:
                if re.search(kw, text):
                    return s
        return "fantasy"

    def _heuristic_visual_symbols(self, text: str) -> list:
        """Extract visual symbols ONLY from text content -- no fantasy defaults.

        Looks for concrete nouns mentioned in dramatic/action contexts.
        """
        # Match pattern: character + verb + object (concrete visual element)
        object_pattern = re.compile(
            r"(?:握|持|拿|举|挥|斩|刺|穿|披|戴|坐|乘|踏)(?:着|了|在)?"
            r"(?P<obj>[\u4e00-\u9fff]{1,4}(?:剑|刀|枪|棍|戟|斧|鞭|弓|扇|镜|珠|印|鼎|炉|石|玉|符|阵|旗|袍|甲|冠|环|镯|链|索))"
        )
        symbols = []
        for m in object_pattern.finditer(text):
            obj = m.group("obj")
            if obj not in symbols:
                symbols.append(obj)
                if len(symbols) >= 5:
                    break

        # Also match standalone important objects in dramatic scenes
        standalone_pattern = re.compile(
            r"(?:灵|神|仙|魔|妖|鬼|龙|凤|冰|火|雷|风|血|光|暗|金|银|铜|铁|玉|石)"
            r"(?:剑|刀|枪|杖|印|鼎|珠|镜|玉|石|晶|果|丹|药|草|花|树|兽|禽|鸟|鱼|虫)"
        )
        for m in standalone_pattern.finditer(text):
            obj = m.group(0)
            if obj not in symbols:
                symbols.append(obj)
                if len(symbols) >= 5:
                    break

        return symbols[:5]

    def _heuristic_forbidden(self, text: str) -> list:
        """Detect what should NOT appear in cover art."""
        f = ["logo", "watermark", "blurry", "low quality", "text on image"]
        # Check if modern elements exist
        modern_hits = re.findall(r"(?:手机|电脑|汽车|电梯|飞机|大厦|现代|科技)", text)
        if not modern_hits:
            f.append("modern buildings")
            f.append("technology")
        return f

    # ==================================================================
    # Validation
    # ==================================================================

    def _validate_result(self, result: ExtractionResult):
        """Validate mandatory fields. Set schema_valid and missing_fields."""
        facts = result.facts
        missing = []
        evidence_required = []

        # Mandatory check
        if not facts.protagonist.name or facts.protagonist.name.startswith("ERROR"):
            missing.append("protagonist.name")
            evidence_required.append("protagonist.name")
        if not facts.protagonist.identity:
            missing.append("protagonist.identity")
            evidence_required.append("protagonist.identity")
        if not facts.conflict:
            missing.append("core_conflict")
            evidence_required.append("core_conflict")
        if not facts.setting:
            missing.append("setting")
            evidence_required.append("setting")

        # Evidence check: visual_symbols must have text evidence for each entry
        if facts.visual_symbols:
            text_lower = self._full_text.lower()
            verified_symbols = []
            for sym in facts.visual_symbols:
                sym_lower = sym.lower()
                if sym_lower in text_lower:
                    verified_symbols.append(sym)
                else:
                    result.warnings.append(
                        f"visual_symbol '{sym}' has no text evidence, removed"
                    )
            if len(verified_symbols) < len(facts.visual_symbols):
                result.missing_fields.append(
                    f"visual_symbols: {len(facts.visual_symbols) - len(verified_symbols)} removed (no text evidence)"
                )
                facts.visual_symbols = verified_symbols

        result.missing_fields = missing
        result.schema_valid = len(missing) == 0

        # Confidence: 1.0 if all fields present with evidence, lower otherwise
        total_checks = len(missing) + len([k for k in result.evidence if result.evidence[k]])
        resolved = len([k for k in result.evidence if result.evidence[k]])
        result.confidence = min(1.0, max(0.0, resolved / max(1, total_checks))) if total_checks > 0 else 0.5

        # Enrich warnings
        if result.source == "heuristic":
            result.warnings.append("DEGRADED MODE: heuristic extraction, results may be unreliable")
        if result.schema_valid:
            result.warnings.append("Schema validation PASSED")
        else:
            result.warnings.append(f"Schema validation FAILED: missing {', '.join(missing)}")

    # ==================================================================
    # Utility
    # ==================================================================

    def _merge_text(self, pkg: TextPackage) -> str:
        return pkg.intro + "\n\n" + "\n\n".join(pkg.chapters)