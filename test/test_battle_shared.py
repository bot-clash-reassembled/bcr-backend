import unittest

from battle.shared import (
    BattleObject,
    BattleObjectProperty as BOP,
    find_bot_shields,
    find_parts_covered_by_shield,
    get_alive_parts,
)


class BattleSharedHelpersTests(unittest.TestCase):
    def test_get_alive_parts_filters_destroyed_parts(self):
        alive = BattleObject({BOP.HIT_POINTS_LEFT: 1})
        destroyed = BattleObject({BOP.HIT_POINTS_LEFT: 0})

        self.assertEqual([alive], list(get_alive_parts(bot_parts=[alive, destroyed])))

    def test_get_alive_parts_requires_a_bot_or_parts(self):
        with self.assertRaises(ValueError):
            list(get_alive_parts())

    def test_find_bot_shields_returns_only_alive_shields_with_coverage(self):
        shield = BattleObject(
            {
                BOP.HIT_POINTS_LEFT: 1,
                BOP.SHIELD_POINTS_COVERAGE: 2,
            }
        )
        destroyed_shield = BattleObject(
            {
                BOP.HIT_POINTS_LEFT: 0,
                BOP.SHIELD_POINTS_COVERAGE: 2,
            }
        )
        non_shield = BattleObject({BOP.HIT_POINTS_LEFT: 1})
        bot = BattleObject({BOP.BOT_PARTS: [shield, destroyed_shield, non_shield]})

        self.assertEqual([shield], list(find_bot_shields(bot)))

    def test_shield_coverage_respects_hull_edges_and_available_parts(self):
        parts = {
            str(location): BattleObject({BOP.PART_LOCATION: str(location)})
            for location in (0, 1, 3, 4, 8)
        }
        bot = BattleObject(
            {
                BOP.BOT_HULL_DESIGN_GRID_SIZE: 3,
                BOP.BOT_PARTS_LOOKUP: parts,
            }
        )
        corner_shield = BattleObject({BOP.PART_LOCATION: "0"})
        center_shield = BattleObject({BOP.PART_LOCATION: "4"})

        self.assertEqual(
            ["1", "3", "4"], find_parts_covered_by_shield(bot, corner_shield)
        )
        self.assertEqual(
            ["0", "1", "3", "8"], find_parts_covered_by_shield(bot, center_shield)
        )