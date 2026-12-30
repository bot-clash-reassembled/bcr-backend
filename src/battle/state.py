import logging
import random

from battle.shared import (
    BattleObjectProperty as BOP,
    get_bot_name,
    get_part_name,
    get_alive_parts,
    find_bot_shields,
    find_parts_covered_by_shield,
)


logger = logging.getLogger(__name__)


class BattleEvent:
    SHOOT_HIT = "shoot.hit"
    SHOOT_MISSING = "shoot.missing"
    BOT_DEFEATED = "bot.defeated"
    BATTLE_FINISHED = "battle.finished"
    BATTLE_NEW_TURN = "battle.new_turn"


class BattleState:
    def __init__(self, bots, max_turns):
        self.playable_bots = list(bots)
        self.max_turns = max_turns
        self.completed_turns = 0
        self.events = []

    @property
    def current_turn(self):
        return self.completed_turns + 1

    def initialize_turn_state(self):
        for bot in self.playable_bots:
            bot.set_property(
                BOP.BOT_ACTION_POINTS_LEFT,
                bot.get_property(BOP.BOT_ACTION_POINTS_AVAILABLE),
            )

            bot_parts_lookup = bot.get_property(BOP.BOT_PARTS_LOOKUP) or {}
            for shield in find_bot_shields(bot):
                parts_covered_by_shield = (bot_parts_lookup[p_loc] for p_loc in find_parts_covered_by_shield(bot, shield))
                alive_covered_parts = list(get_alive_parts(bot_parts=parts_covered_by_shield))
                if not alive_covered_parts:
                    continue
                min_sp_left = min((p.get_property(BOP.SHIELD_POINTS_LEFT) for p in alive_covered_parts))
                parts_with_min_sp_left = [p for p in alive_covered_parts if p.get_property(BOP.SHIELD_POINTS_LEFT) == min_sp_left]
                part_to_regen_sp = random.choice(parts_with_min_sp_left) if len(parts_with_min_sp_left) > 0 else None
                if part_to_regen_sp is not None:
                    new_sp_left_value = min(
                        part_to_regen_sp.get_property(BOP.SHIELD_POINTS_LEFT) + shield.get_property(BOP.SHIELD_POINTS_REGEN_RATE),
                        part_to_regen_sp.get_property(BOP.SHIELD_POINTS_MAX),
                    )
                    part_to_regen_sp.set_property(BOP.SHIELD_POINTS_LEFT, new_sp_left_value)
                    logger.debug(f"Bot {get_bot_name(bot)} regenerated shield for part {get_part_name(part_to_regen_sp)} - bumped from {min_sp_left} to {new_sp_left_value}")

    def get_bots_in_order_of_move(self):
        playable_bots_copy = self.playable_bots.copy()
        # Without this if bots have same amount of AP the last will always move first
        random.shuffle(playable_bots_copy)
        return sorted(
            playable_bots_copy,
            key=lambda b: b.get_property(BOP.BOT_ACTION_POINTS_AVAILABLE),
            reverse=True,
        )

    def battle_is_over(self):
        if self.completed_turns >= self.max_turns:
            return True

        if len(self.playable_bots) == 1:
            return True

        return False

    def current_turn_is_over(self):
        if not any(self.playable_bots):
            return True

        return all(
            (
                b.get_property(BOP.BOT_ACTION_POINTS_LEFT) == 0
                for b in self.playable_bots
            )
        )

    def remove_playable_bot(self, bot):
        self.playable_bots.remove(bot)

    def increment_completed_turns(self):
        self.completed_turns += 1

    def log_event(self, event):
        self.events.append(event)

    def battle_is_tie(self):
        return self.completed_turns >= self.max_turns and len(self.playable_bots) > 1
