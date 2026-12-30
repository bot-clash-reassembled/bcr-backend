import unittest
from unittest.mock import patch

from battle.scene import calculate_weapon_primary_damage
from battle.scene import BattleScene
from battle.shared import BattleObject, BattleObjectProperty as BOP


class CalculateWeaponPrimaryDamageTests(unittest.TestCase):
    def setUp(self):
        self.bot = BattleObject()

    def test_base_damage_only_when_no_aux_damage_property(self):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 10,
            }
        )
        # ACT
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(10, damage)

    @patch("battle.scene.random.random", return_value=0.0)
    def test_aux_damage_with_min_random_roll(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 10,
                BOP.DAMAGE_HP_AUX: 6,
            }
        )
        # ACT
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(10, damage)
        mock_random.assert_called_once()

    @patch("battle.scene.random.random", return_value=1.0)
    def test_aux_damage_with_max_random_roll(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 10,
                BOP.DAMAGE_HP_AUX: 6,
            }
        )
        # ACT
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(16, damage)
        mock_random.assert_called_once()

    @patch("battle.scene.random.random", return_value=0.5)
    def test_aux_damage_with_half_random_roll(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 10,
                BOP.DAMAGE_HP_AUX: 6,
            }
        )
        # ACT
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(13, damage)
        mock_random.assert_called_once()

    @patch("battle.scene.random.random", return_value=0.4)
    def test_aux_damage_rounds_properly(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 15,
                BOP.DAMAGE_HP_AUX: 7,
            }
        )
        # ACT: 7 * 0.4 = 2.8, round(2.8) = 3 -> total 18
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(18, damage)
        mock_random.assert_called_once()

    @patch("battle.scene.random.random", return_value=0.9)
    def test_aux_damage_zero_returns_base_damage(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 25,
                BOP.DAMAGE_HP_AUX: 0,
            }
        )
        # ACT
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(25, damage)
        mock_random.assert_called_once()

    @patch("battle.scene.random.random", return_value=0.6)
    def test_base_damage_zero_with_aux_damage(self, mock_random):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 0,
                BOP.DAMAGE_HP_AUX: 10,
            }
        )
        # ACT: 0 + round(10 * 0.6) = 6
        damage = calculate_weapon_primary_damage(self.bot, weapon)
        # ASSERT
        self.assertEqual(6, damage)
        mock_random.assert_called_once()

    def test_damage_is_always_within_expected_bounds(self):
        # ARRANGE
        weapon = BattleObject(
            {
                BOP.DAMAGE_HP_BASE: 10,
                BOP.DAMAGE_HP_AUX: 5,
            }
        )
        # ACT & ASSERT across multiple randomized runs
        for _ in range(50):
            damage = calculate_weapon_primary_damage(self.bot, weapon)
            self.assertIsInstance(damage, int)
            self.assertGreaterEqual(damage, 10)
            self.assertLessEqual(damage, 15)


class BattleSceneSplashDamageTests(unittest.TestCase):
    def setUp(self):
        self.hit_part = self._part("4")
        self.target = self._target([self.hit_part])
        self.scene = BattleScene([BattleObject(), self.target])

    @staticmethod
    def _part(location, hit_points=1):
        return BattleObject(
            {
                BOP.PART_LOCATION: location,
                BOP.HIT_POINTS_LEFT: hit_points,
                BOP.HIT_POINTS_MAX: hit_points,
            }
        )

    @staticmethod
    def _target(parts):
        return BattleObject(
            {
                BOP.BOT_HULL_DESIGN_GRID_SIZE: 3,
                BOP.BOT_PARTS: parts,
                BOP.BOT_PARTS_LOOKUP: {
                    part.get_property(BOP.PART_LOCATION): part for part in parts
                },
            }
        )

    def test_part_geometry_uses_hulls_grid_size(self):
        bot = BattleObject({BOP.BOT_HULL_DESIGN_GRID_SIZE: 5})
        self.assertEqual([-20, 40], self.scene._part_location_to_canon_vec(bot, "0"))

    def test_overall_bounding_box_respects_the_hulls_grid_size(self):
        self.assertTrue(
            self.scene._check_target_overall_bbox_hit(self.target, [0, 0], [1, 0])
        )
        self.assertFalse(
            self.scene._check_target_overall_bbox_hit(self.target, [0, 40], [1, 0])
        )

    def test_explosion_accepts_legacy_integer_and_dictionary_parameters(self):
        adjacent_part = self._part("1")
        self.target = self._target([self.hit_part, adjacent_part])
        self.scene = BattleScene([BattleObject(), self.target])

        for splash_params in (2, {"radius": 2}):
            with self.subTest(splash_params=splash_params):
                weapon = BattleObject({BOP.DAMAGE_SPLASH_PARAMS: splash_params})
                damage_area = self.scene._extend_target_damage_area_by_explosive_splash_damage(
                    self.target, self.hit_part, weapon, [0, 0], [1, 0], 10
                )
                self.assertEqual([adjacent_part], damage_area[0.5])

    def test_explosion_does_not_propagate_through_surviving_parts(self):
        blocking_parts = [self._part("1", 10), self._part("3", 10)]
        far_part = self._part("0")
        self.target = self._target([self.hit_part, *blocking_parts, far_part])
        self.scene = BattleScene([BattleObject(), self.target])
        weapon = BattleObject({BOP.DAMAGE_SPLASH_PARAMS: {"radius": 3}})

        damage_area = self.scene._extend_target_damage_area_by_explosive_splash_damage(
            self.target, self.hit_part, weapon, [0, 0], [1, 0], 10
        )

        affected_parts = [part for parts in damage_area.values() for part in parts]
        self.assertNotIn(far_part, affected_parts)

    def test_shield_blocks_explosion_but_not_emp_splash(self):
        self.hit_part.set_property(BOP.SHIELD_POINTS_LEFT, 5)
        adjacent_part = self._part("1")
        self.target = self._target([self.hit_part, adjacent_part])
        self.scene = BattleScene([BattleObject(), self.target])
        weapon = BattleObject({
            BOP.DAMAGE_SPLASH_FUNCTION: "explosion",
            BOP.DAMAGE_SPLASH_PARAMS: {"radius": 2},
        })

        blocked = self.scene._calc_target_damage_area_by_hit_point(
            self.target, self.hit_part, weapon, [0, 0], [1, 0], 3
        )
        weapon.set_property(BOP.DAMAGE_AFFECTS_POINTS, "shield")
        emp = self.scene._calc_target_damage_area_by_hit_point(
            self.target, self.hit_part, weapon, [0, 0], [1, 0], 3
        )

        self.assertEqual({1.0: [self.hit_part]}, blocked)
        self.assertEqual([adjacent_part], emp[0.5])

    def test_piercing_stops_at_a_surviving_shielded_part(self):
        parts = [self._part("1"), self._part("3"), self._part("6")]
        parts[1].set_property(BOP.SHIELD_POINTS_LEFT, 10)
        target = self._target(parts)
        scene = BattleScene([BattleObject(), target])
        weapon = BattleObject({BOP.DAMAGE_SPLASH_PARAMS: {"depth": 3}})

        with patch.object(scene, "_check_target_part_bbox_hit", return_value=True):
            area = scene._extend_target_damage_area_by_piercing_splash_damage(
                target, parts[0], weapon, [0, 0], [1, 0], 10
            )

        self.assertEqual({0.7: [parts[1]]}, area)

    def test_piercing_accepts_legacy_integer_and_dictionary_parameters(self):
        self.hit_part = self._part("1")
        parts = [self.hit_part, self._part("3"), self._part("6")]
        self.target = self._target(parts)
        self.scene = BattleScene([BattleObject(), self.target])
        weapon = BattleObject()

        with patch.object(self.scene, "_check_target_part_bbox_hit", return_value=True):
            for splash_params in (3, {"depth": 3}):
                with self.subTest(splash_params=splash_params):
                    weapon.set_property(BOP.DAMAGE_SPLASH_PARAMS, splash_params)
                    damage_area = self.scene._extend_target_damage_area_by_piercing_splash_damage(
                        self.target, self.hit_part, weapon, [0, 0], [1, 0], 10
                    )
                    self.assertEqual([parts[1]], damage_area[0.7])
                    self.assertEqual([parts[2]], damage_area[0.4])

    def test_scatter_uses_perpendicular_directions_deterministically(self):
        parts = [self.hit_part, self._part("1"), self._part("3")]
        self.target = self._target(parts)
        self.scene = BattleScene([BattleObject(), self.target])
        weapon = BattleObject({BOP.DAMAGE_SPLASH_PARAMS: {"projectiles": 3}})
        selected_directions = []

        def choose_first(options):
            if options and isinstance(options[0], list):
                selected_directions.append(options[0])
            return options[0]

        with patch("battle.scene.random.choice", side_effect=choose_first), patch(
            "battle.scene.random.random", return_value=0.0
        ), patch.object(self.scene, "_check_target_part_bbox_hit", return_value=True):
            damage_area = self.scene._extend_target_damage_area_by_scatter_splash_damage(
                self.target, self.hit_part, weapon, [0, 0], [0.6, 0.8], 10
            )

        self.assertEqual(2, len(selected_directions))
        for direction in selected_directions:
            self.assertAlmostEqual(0, direction[0] * 0.6 + direction[1] * 0.8)
        self.assertEqual([parts[1]], damage_area[1.8])
