"""Test cover strategy."""

import pytest
from src.strategy.cover_strategy import CoverStrategist
from src.contracts.schemas import (
    StoryFactTable, Protagonist, Gender, AgeGroup, StrategyType
)


class TestCoverStrategist:
    def test_power_group(self):
        facts = StoryFactTable(
            protagonist=Protagonist(name="Lin Feng", gender=Gender.male),
            conflict="power",
            female_roles=[],
            setting="Fantasy",
            visual_symbols=["sword"],
        )
        st = CoverStrategist()
        result, err = st.determine(facts)
        assert err is None
        assert result.strategy_type in (
            StrategyType.male_power_group,
            StrategyType.counterattack_battle,
        )

    def test_multi_female(self):
        facts = StoryFactTable(
            protagonist=Protagonist(name="Lin Feng", gender=Gender.male),
            conflict="romance",
            female_roles=["Su Wan", "Qin Xue", "Yun Xi"],
            setting="Fantasy",
        )
        st = CoverStrategist()
        result, err = st.determine(facts)
        assert err is None
        assert result.strategy_type in (
            StrategyType.male_female_confrontation,
            StrategyType.identity_contrast,
        )

    def test_revenge_strategy(self):
        facts = StoryFactTable(
            protagonist=Protagonist(name="Lin Feng", gender=Gender.male),
            conflict="revenge",
            female_roles=["Su Wan", "Qin Xue"],
            setting="Xianxia",
        )
        st = CoverStrategist()
        result, err = st.determine(facts)
        assert err is None
        assert result.single_hook != ""
