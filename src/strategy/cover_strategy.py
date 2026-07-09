"""Determine the best cover strategy from story facts."""

from src.contracts.schemas import (
    StoryFactTable, CoverStrategyResult, StrategyType
)
from src.contracts.errors import ErrorCode


class CoverStrategist:
    """Pick strategy type and extract selling points for the cover."""

    def determine(self, facts: StoryFactTable) -> tuple[CoverStrategyResult, str | None]:
        """Analyze facts and produce a cover strategy."""
        try:
            result = CoverStrategyResult()
            result.main_character = facts.protagonist.name

            # Determine strategy by female roles count + conflict type
            female_count = len(facts.female_roles)

            if "revenge" in facts.conflict and female_count >= 2:
                result.strategy_type = StrategyType.identity_contrast
            elif female_count >= 3:
                result.strategy_type = StrategyType.male_female_confrontation
            elif "power" in facts.conflict or "survival" in facts.conflict:
                result.strategy_type = StrategyType.counterattack_battle
            elif female_count >= 1:
                result.strategy_type = StrategyType.male_female_confrontation
            else:
                result.strategy_type = StrategyType.male_power_group

            # Single hook
            if facts.protagonist.identity:
                result.single_hook = f"{facts.protagonist.identity}????"
            elif facts.conflict == "revenge":
                result.single_hook = "?????????"
            else:
                result.single_hook = "?????????"

            # Main scene from setting + conflict
            result.main_scene = f"{facts.setting}?? | {facts.conflict}"

            # Relationship group
            if facts.female_roles:
                result.relationship_group = " + ".join(facts.female_roles[:3])

            # Primary visual symbol
            if facts.visual_symbols:
                result.primary_symbol = facts.visual_symbols[0]

            # Excluded elements
            result.excluded_elements = facts.visual_forbidden[:]

            return result, None
        except Exception as e:
            return CoverStrategyResult(), str(e)
