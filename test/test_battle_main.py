import unittest
from unittest.mock import patch

from battle.main import (
    adjust_bot_parts_after_damage,
    calculate_bot_metrics,
    calculate_weapon_sort_key,
    run_battle,
    simulate_battle,
)
from battle.io import build_bot
from battle.shared import BattleObject, BattleObjectProperty as BOP
from battle.state import BattleState, BattleEvent


class BattleShieldDamageTests(unittest.TestCase):
    @staticmethod
    def _part(
        location, hit_points=10, shield_points=None, shield_points_coverage=None, **extra
    ):
        props = {
            BOP.PART_LOCATION: location,
            BOP.HIT_POINTS_MAX: hit_points,
            BOP.HIT_POINTS_LEFT: hit_points,
        }
        if shield_points is not None:
            props[BOP.SHIELD_POINTS_LEFT] = shield_points
            props[BOP.SHIELD_POINTS_MAX] = shield_points
        if shield_points_coverage is not None:
            props[BOP.SHIELD_POINTS_COVERAGE] = shield_points_coverage
        props.update(extra)
        return BattleObject(props)

    @staticmethod
    def _bot(parts):
        return BattleObject(
            {
                BOP.BOT_PARTS: parts,
                BOP.BOT_PARTS_LOOKUP: {
                    part.get_property(BOP.PART_LOCATION): part for part in parts
                },
                BOP.BOT_HULL_DESIGN_GRID_SIZE: 3,
            }
        )

    def test_damage_depletes_shield_before_hit_points(self):
        target_part = self._part("1", hit_points=10, shield_points=3)
        target = self._bot([target_part])
        weapon = BattleObject()

        received_hp_damage = adjust_bot_parts_after_damage(
            target, weapon, 5, {1.0: [target_part]}
        )

        self.assertTrue(received_hp_damage)
        self.assertEqual(0, target_part.get_property(BOP.SHIELD_POINTS_LEFT))
        self.assertEqual(8, target_part.get_property(BOP.HIT_POINTS_LEFT))

    def test_fully_absorbed_damage_does_not_reduce_hit_points(self):
        target_part = self._part("1", hit_points=10, shield_points=3)
        target = self._bot([target_part])

        received_hp_damage = adjust_bot_parts_after_damage(
            target, BattleObject(), 2, {1.0: [target_part]}
        )

        self.assertFalse(received_hp_damage)
        self.assertEqual(1, target_part.get_property(BOP.SHIELD_POINTS_LEFT))
        self.assertEqual(10, target_part.get_property(BOP.HIT_POINTS_LEFT))

    def test_emp_damages_shield_points_only(self):
        target_part = self._part("1", hit_points=10, shield_points=3)
        target = self._bot([target_part])
        emp = BattleObject({BOP.DAMAGE_AFFECTS_POINTS: "shield"})

        received_hp_damage = adjust_bot_parts_after_damage(
            target, emp, 5, {1.0: [target_part]}
        )

        self.assertFalse(received_hp_damage)
        self.assertEqual(0, target_part.get_property(BOP.SHIELD_POINTS_LEFT))
        self.assertEqual(10, target_part.get_property(BOP.HIT_POINTS_LEFT))

    def test_emp_does_not_damage_an_unshielded_part(self):
        target_part = self._part("1", hit_points=10)
        target = self._bot([target_part])
        emp = BattleObject({BOP.DAMAGE_AFFECTS_POINTS: "shield"})

        self.assertFalse(adjust_bot_parts_after_damage(target, emp, 5, {1.0: [target_part]}))
        self.assertEqual(10, target_part.get_property(BOP.HIT_POINTS_LEFT))

    def test_simulation_initializes_shields_on_adjacent_parts_only(self):
        shield = {BOP.HIT_POINTS_MAX: 1, BOP.HIT_POINTS_LEFT: 1, BOP.SHIELD_POINTS_COVERAGE: 3}
        cpu = {BOP.HIT_POINTS_MAX: 1, BOP.HIT_POINTS_LEFT: 1, BOP.ACTION_POINTS: 2}
        weapon = {BOP.HIT_POINTS_MAX: 1, BOP.HIT_POINTS_LEFT: 1, BOP.ACTION_POINTS: -1}
        bot = build_bot("Test", {"14": shield, "15": cpu, "16": weapon})
        opponent = build_bot("Opponent", {"0": dict(cpu), "1": dict(weapon)})

        simulate_battle(BattleState([bot, opponent], 0))

        lookup = bot.get_property(BOP.BOT_PARTS_LOOKUP)
        self.assertEqual(3, lookup["15"].get_property(BOP.SHIELD_POINTS_MAX))
        self.assertEqual(3, lookup["15"].get_property(BOP.SHIELD_POINTS_LEFT))
        self.assertFalse(lookup["16"].has_property(BOP.SHIELD_POINTS_MAX))
        self.assertEqual(3, bot.get_property(BOP.BOT_SHIELD_POINTS_MAX))

    def test_destroying_a_shield_disables_shield_points_on_covered_parts(self):
        shield = self._part(
            "4",
            hit_points=1,
            shield_points_coverage=2,
        )
        covered = self._part("1", hit_points=10, shield_points=3)
        target = self._bot([shield, covered])

        adjust_bot_parts_after_damage(target, BattleObject(), 2, {1.0: [shield]})

        self.assertEqual(0, covered.get_property(BOP.SHIELD_POINTS_LEFT))

    def test_bot_metrics_include_shield_capacity_and_living_charge(self):
        living = self._part("1", hit_points=2, shield_points=1)
        destroyed = self._part("2", hit_points=0, shield_points=2)
        destroyed.set_property(BOP.SHIELD_POINTS_MAX, 4)
        bot = self._bot([living, destroyed])

        metrics = calculate_bot_metrics(bot)

        self.assertEqual(5, metrics[BOP.BOT_SHIELD_POINTS_MAX])
        self.assertEqual(1, metrics[BOP.BOT_SHIELD_POINTS_LEFT])

    def test_new_turn_event_reports_each_bots_shield_ratio(self):
        shield_part = self._part("1", shield_points=1)
        shield_part.set_property(BOP.SHIELD_POINTS_MAX, 4)
        bots = [
            BattleObject(
                {
                    BOP.BOT_DESIGN_NAME: "Shielded",
                    BOP.BOT_ACTION_POINTS_AVAILABLE: 0,
                    BOP.BOT_PARTS: [shield_part],
                }
            ),
            BattleObject(
                {
                    BOP.BOT_DESIGN_NAME: "Unshielded",
                    BOP.BOT_ACTION_POINTS_AVAILABLE: 0,
                    BOP.BOT_PARTS: [],
                }
            ),
        ]
        battle_state = BattleState(bots, 1)

        run_battle(battle_state, None)

        turn_event = battle_state.events[0]
        self.assertEqual(BattleEvent.BATTLE_NEW_TURN, turn_event["event_type"])
        self.assertEqual(
            {"Shielded": 0.25, "Unshielded": 0},
            turn_event["event_data"]["bot_shield_ratios"],
        )

    def test_hit_event_reports_post_damage_shield_ratio(self):
        def make_parts():
            return (
                {BOP.HIT_POINTS_MAX: 3, BOP.HIT_POINTS_LEFT: 3, BOP.ACTION_POINTS: 1},
                {
                    BOP.HIT_POINTS_MAX: 1,
                    BOP.HIT_POINTS_LEFT: 1,
                    BOP.ACTION_POINTS: -1,
                    BOP.DAMAGE_HP_BASE: 2,
                    BOP.COOLDOWN_TURNS: 0,
                },
            )

        attacker_cpu, attacker_weapon = make_parts()
        target_cpu, target_weapon = make_parts()
        shield = {
            BOP.HIT_POINTS_MAX: 1,
            BOP.HIT_POINTS_LEFT: 1,
            BOP.SHIELD_POINTS_COVERAGE: 3,
            BOP.SHIELD_POINTS_REGEN_RATE: 1,
        }
        attacker = build_bot("Attacker", {"0": attacker_cpu, "1": attacker_weapon})
        target = build_bot("Target", {"14": shield, "15": target_cpu, "16": target_weapon})
        attacker_part = attacker.get_property(BOP.BOT_PARTS_LOOKUP)["0"]
        target_part = target.get_property(BOP.BOT_PARTS_LOOKUP)["15"]
        state = BattleState([attacker, target], 1)

        with patch.object(state, "get_bots_in_order_of_move", return_value=[attacker, target]), patch(
            "battle.scene.BattleScene.determine_target_damage_area",
            side_effect=[({1.0: [target_part]}, 2), ({1.0: [attacker_part]}, 1)],
        ):
            simulate_battle(state)

        hit_events = [e["event_data"] for e in state.events if e["event_type"] == BattleEvent.SHOOT_HIT]
        self.assertEqual(2, len(hit_events))
        self.assertTrue(hit_events[0]["damage_absorbed_by_shields"])
        self.assertEqual(0.3333, hit_events[0]["target_shield_ratio"])
        self.assertFalse(hit_events[1]["damage_absorbed_by_shields"])
        self.assertEqual(0, hit_events[1]["target_shield_ratio"])


class WeaponSortKeyTests(unittest.TestCase):
    @staticmethod
    def _weapon(affects_points=None, damage_hp_base=10):
        props = {BOP.DAMAGE_HP_BASE: damage_hp_base}
        if affects_points is not None:
            props[BOP.DAMAGE_AFFECTS_POINTS] = affects_points
        return BattleObject(props)

    def test_health_affecting_weapon_gets_highest_priority(self):
        weapon = self._weapon("health", 10)

        self.assertEqual((2, 10), calculate_weapon_sort_key(weapon))

    def test_both_affecting_weapon_gets_middle_priority(self):
        weapon = self._weapon("both", 10)

        self.assertEqual((1, 10), calculate_weapon_sort_key(weapon))

    def test_shield_affecting_weapon_gets_lowest_priority(self):
        weapon = self._weapon("shield", 10)

        self.assertEqual((0, 10), calculate_weapon_sort_key(weapon))

    def test_missing_affects_points_defaults_to_both(self):
        weapon = self._weapon(None, 7)

        self.assertEqual((1, 7), calculate_weapon_sort_key(weapon))

    def test_damage_hp_base_is_second_sort_component(self):
        low = self._weapon("health", 5)
        high = self._weapon("health", 20)

        self.assertLess(calculate_weapon_sort_key(low), calculate_weapon_sort_key(high))

    def test_affect_type_takes_precedence_over_damage(self):
        shield_weak = self._weapon("shield", 1)
        health_strong = self._weapon("health", 100)

        self.assertLess(
            calculate_weapon_sort_key(shield_weak), calculate_weapon_sort_key(health_strong)
        )

    def test_unknown_affects_points_raises_not_implemented(self):
        with self.assertRaises(NotImplementedError):
            calculate_weapon_sort_key(self._weapon("plasma", 10))
