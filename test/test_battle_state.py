import unittest
from unittest.mock import patch

from battle.shared import BattleObject, BattleObjectProperty
from battle.state import BattleState


class BattleStateCurrentTurnIsOverTests(unittest.TestCase):
    def test_returns_true_if_no_playable_bots_left(self):
        # ARRANGE
        battle_state = BattleState([], 0)
        # ACT
        is_over = battle_state.current_turn_is_over()
        # ASSERT
        self.assertTrue(is_over)

    def test_returns_false_if_playable_bots_with_ap_are_left(self):
        # ARRANGE
        battle_state = BattleState(
            [
                BattleObject(
                    {
                        BattleObjectProperty.BOT_ACTION_POINTS_LEFT: 1,
                    }
                )
            ],
            0,
        )
        # ACT
        is_over = battle_state.current_turn_is_over()
        # ASSERT
        self.assertFalse(is_over)

    def test_returns_true_if_playable_bots_have_no_ap_left(self):
        # ARRANGE
        battle_state = BattleState(
            [
                BattleObject(
                    {
                        BattleObjectProperty.BOT_ACTION_POINTS_LEFT: 0,
                    }
                ),
                BattleObject(
                    {
                        BattleObjectProperty.BOT_ACTION_POINTS_LEFT: 0,
                    }
                ),
            ],
            0,
        )
        # ACT
        is_over = battle_state.current_turn_is_over()
        # ASSERT
        self.assertTrue(is_over)


class BattleStateInitializeTurnStateTests(unittest.TestCase):
    def test_bot_ap_left_initialized(self):
        # ARRANGE
        bot = BattleObject()
        battle_state = BattleState([bot], 0)
        # ACT
        battle_state.initialize_turn_state()
        # ASSERT
        self.assertTrue(bot.has_property(BattleObjectProperty.BOT_ACTION_POINTS_LEFT))

    def test_bot_ap_left_equalized_with_apa_for_all_bots(self):
        # ARRANGE
        bot1 = BattleObject(
            {
                BattleObjectProperty.BOT_ACTION_POINTS_AVAILABLE: 1,
            }
        )
        bot2 = BattleObject(
            {
                BattleObjectProperty.BOT_ACTION_POINTS_AVAILABLE: 2,
            }
        )
        battle_state = BattleState([bot1, bot2], 0)
        # ACT
        battle_state.initialize_turn_state()
        # ASSERT
        self.assertEqual(
            1, bot1.get_property(BattleObjectProperty.BOT_ACTION_POINTS_LEFT)
        )
        self.assertEqual(
            2, bot2.get_property(BattleObjectProperty.BOT_ACTION_POINTS_LEFT)
        )


class BattleStateShieldRegenerationTests(unittest.TestCase):
    @staticmethod
    def _part(
        location,
        shield_points_left=None,
        shield_points_max=None,
        shield_points_coverage=None,
        shield_points_regen_rate=None,
        **extra,
    ):
        props = {
            BattleObjectProperty.PART_LOCATION: location,
            BattleObjectProperty.HIT_POINTS_LEFT: 1,
        }
        if shield_points_left is not None:
            props[BattleObjectProperty.SHIELD_POINTS_LEFT] = shield_points_left
        if shield_points_max is not None:
            props[BattleObjectProperty.SHIELD_POINTS_MAX] = shield_points_max
        if shield_points_coverage is not None:
            props[BattleObjectProperty.SHIELD_POINTS_COVERAGE] = shield_points_coverage
        if shield_points_regen_rate is not None:
            props[BattleObjectProperty.SHIELD_POINTS_REGEN_RATE] = shield_points_regen_rate
        props.update(extra)
        return BattleObject(props)

    @staticmethod
    def _bot(parts):
        return BattleObject(
            {
                BattleObjectProperty.BOT_ACTION_POINTS_AVAILABLE: 0,
                BattleObjectProperty.BOT_PARTS: parts,
                BattleObjectProperty.BOT_PARTS_LOOKUP: {
                    part.get_property(BattleObjectProperty.PART_LOCATION): part
                    for part in parts
                },
                BattleObjectProperty.BOT_HULL_DESIGN_GRID_SIZE: 3,
            }
        )

    def test_regenerates_a_lowest_charge_covered_part(self):
        shield = self._part(
            "4",
            shield_points_coverage=1,
            shield_points_regen_rate=2,
        )
        damaged = self._part("1", shield_points_left=0, shield_points_max=3)
        less_damaged = self._part("3", shield_points_left=2, shield_points_max=3)
        bot = self._bot([shield, damaged, less_damaged])

        with patch("battle.state.random.choice", return_value=damaged) as choose_part:
            BattleState([bot], 1).initialize_turn_state()

        self.assertEqual(2, damaged.get_property(BattleObjectProperty.SHIELD_POINTS_LEFT))
        self.assertEqual(2, less_damaged.get_property(BattleObjectProperty.SHIELD_POINTS_LEFT))
        choose_part.assert_called_once_with([damaged])

    def test_regeneration_is_capped_at_part_maximum(self):
        shield = self._part(
            "4",
            shield_points_coverage=1,
            shield_points_regen_rate=3,
        )
        covered = self._part("1", shield_points_left=2, shield_points_max=3)
        bot = self._bot([shield, covered])

        BattleState([bot], 1).initialize_turn_state()

        self.assertEqual(3, covered.get_property(BattleObjectProperty.SHIELD_POINTS_LEFT))

    def test_shield_with_no_living_covered_parts_does_not_crash(self):
        shield = self._part(
            "0",
            shield_points_coverage=1,
            shield_points_regen_rate=1,
        )
        bot = self._bot([shield])

        BattleState([bot], 1).initialize_turn_state()

        self.assertEqual(0, bot.get_property(BattleObjectProperty.BOT_ACTION_POINTS_LEFT))

    def test_regeneration_ignores_destroyed_covered_parts(self):
        shield = self._part("4", shield_points_coverage=1, shield_points_regen_rate=1)
        destroyed = self._part("1", shield_points_left=0, shield_points_max=3)
        destroyed.set_property(BattleObjectProperty.HIT_POINTS_LEFT, 0)
        living = self._part("3", shield_points_left=1, shield_points_max=3)

        BattleState([self._bot([shield, destroyed, living])], 1).initialize_turn_state()

        self.assertEqual(0, destroyed.get_property(BattleObjectProperty.SHIELD_POINTS_LEFT))
        self.assertEqual(2, living.get_property(BattleObjectProperty.SHIELD_POINTS_LEFT))


class BattleStateBattleIsOverTests(unittest.TestCase):
    def test_returns_false_when_no_end_condition_holds_true(self):
        # ARRANGE
        battle_state = BattleState([BattleObject(), BattleObject()], 1)
        # ACT
        is_over = battle_state.battle_is_over()
        # ASSERT
        self.assertFalse(is_over)

    def test_returns_true_when_there_are_no_turns_left(self):
        # ARRANGE
        battle_state = BattleState([BattleObject(), BattleObject()], 1)
        # ACT
        battle_state.increment_completed_turns()
        is_over = battle_state.battle_is_over()
        # ASSERT
        self.assertTrue(is_over)

    def test_returns_true_when_there_only_one_bot_left(self):
        # ARRANGE
        battle_state = BattleState([BattleObject()], 1)
        # ACT
        is_over = battle_state.battle_is_over()
        # ASSERT
        self.assertTrue(is_over)
