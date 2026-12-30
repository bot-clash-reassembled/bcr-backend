import unittest

from battle.io import build_bot, unbuild_bot
from battle.shared import BattleObjectProperty as BOP


class BattleIOTests(unittest.TestCase):
    def test_build_bot_keeps_part_lookup_and_unbuilds_without_runtime_location(self):
        part_properties = {
            BOP.HIT_POINTS_MAX: 2,
            BOP.HIT_POINTS_LEFT: 2,
        }
        bot = build_bot("Test Bot", {"12": part_properties}, bot_id=7)
        part = bot.get_property(BOP.BOT_PARTS)[0]

        self.assertIs(part, bot.get_property(BOP.BOT_PARTS_LOOKUP)["12"])
        self.assertEqual("12", part.get_property(BOP.PART_LOCATION))

        name, parts, bot_id = unbuild_bot(bot)

        self.assertEqual("Test Bot", name)
        self.assertEqual(7, bot_id)
        self.assertEqual({"12": {BOP.HIT_POINTS_MAX: 2, BOP.HIT_POINTS_LEFT: 2}}, parts)
        self.assertNotIn(BOP.PART_LOCATION, parts["12"])