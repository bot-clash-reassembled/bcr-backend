class BattleObject:
    def __init__(self, props=None):
        self._props = props or {}

    def get_property(self, property_name):
        return self._props.get(property_name)

    def set_property(self, property_name, property_value):
        self._props[property_name] = property_value

    def update_property(self, property_name, property_modifier):
        prop_value = self.get_property(property_name)
        new_prop_value = property_modifier(prop_value)
        self.set_property(property_name, new_prop_value)

    def has_property(self, property_name):
        return property_name in self._props

    def export_properties(self):
        return dict(self._props)

    def __repr__(self):
        return f"{self.__class__.__name__}({self._props})"


class BattleObjectProperty:
    BOT_ACTION_POINTS_AVAILABLE = "bot.ap.available"
    BOT_ACTION_POINTS_LEFT = "bot.ap.left"
    BOT_POWER_AVAILABLE = "bot.power_available"
    BOT_WEIGHT_AVAILABLE = "bot.weight_available"
    COOLDOWN_ACTION_POINTS_LEFT = "cooldown.ap_left"
    HIT_POINTS_MAX = "hit_points.max"
    HIT_POINTS_LEFT = "hit_points.left"
    BOT_PARTS = "bot.parts"
    BOT_PARTS_LOOKUP = "bot.parts_lookup"
    POWER = "power"
    WEIGHT = "weight"
    ACTION_POINTS = "action_points"
    PART_NAME_EN = "part.name.en"
    PART_DRAWING_FUNCTION = "part.drawing.function"
    DAMAGE_HP_BASE = "damage.hp.base"
    DAMAGE_HP_AUX = "damage.hp.aux"
    COOLDOWN_TURNS = "cooldown.turns"
    BOT_DESIGN_NAME = "bot.design.name"
    BOT_DESIGN_ID = "bot.design.id"
    BOT_DESIGN_SLOT = "bot.design.slot"
    BOT_DESIGN_COLOR = "bot.design.color"
    # TODO: Remove this property?
    PART_LOCATION = "__part_location"
    DAMAGE_SPLASH_FUNCTION = "damage.splash.function"
    DAMAGE_SPLASH_PARAMS = "damage.splash.params"
    PART_DESCRIPTION_EN = "part.description.en"
    PART_CATEGORY = "part.category"
    BOT_PARTS_COUNT_ALIVE_ACTIONABLE = "bot.parts.count.alive_actionable"
    BOT_ACTION_POINTS_EXCEEDING_MIN_COST = "bot.ap.exceeding_min_cost"
    BOT_HIT_POINTS_MAX = "bot.hit_points.max"
    BOT_HIT_POINTS_LEFT = "bot.hit_points.left"
    BOT_VITALITY_GAUGES_MAX = "bot.vitality.gauges.max"
    BOT_VITALITY_GAUGES_CURRENT = "bot.vitality.gauges.current"
    PART_ID = "part.id"
    SHIELD_POINTS_MAX = "shield_points.max"
    SHIELD_POINTS_LEFT = "shield_points.left"
    SHIELD_POINTS_COVERAGE = "shield_points.coverage"
    SHIELD_POINTS_REGEN_RATE = "shield_points.regen_rate"
    BOT_HULL_DESIGN_GRID_SIZE = "bot_hull.design_grid_size"
    DAMAGE_AFFECTS_POINTS = "damage.affects_points"
    BOT_SHIELD_POINTS_MAX = "bot.shield_points.max"
    BOT_SHIELD_POINTS_LEFT = "bot.shield_points.left"


def get_bot_name(bot):
    return bot.get_property(BattleObjectProperty.BOT_DESIGN_NAME)


def get_part_name(part):
    return part.get_property(BattleObjectProperty.PART_NAME_EN)


def get_alive_parts(bot = None, bot_parts = None):
    if bot is None and bot_parts is None:
        raise ValueError("Either bot or bot_parts should be provided")
    if bot_parts is None:
        bot_parts = bot.get_property(BattleObjectProperty.BOT_PARTS) or []
    alive_parts = (
        p
        for p in bot_parts
        if p.get_property(BattleObjectProperty.HIT_POINTS_LEFT) > 0
    )
    return alive_parts


def find_bot_shields(bot):
    shield_parts = (
        p
        for p in get_alive_parts(bot=bot)
        if p.has_property(BattleObjectProperty.SHIELD_POINTS_COVERAGE) and p.get_property(BattleObjectProperty.SHIELD_POINTS_COVERAGE) > 0
    )
    return shield_parts


def find_parts_covered_by_shield(bot, shield):
    design_grid_size = bot.get_property(BattleObjectProperty.BOT_HULL_DESIGN_GRID_SIZE)
    shield_loc = int(shield.get_property(BattleObjectProperty.PART_LOCATION))
    shield_row = shield_loc // design_grid_size
    shield_column = shield_loc % design_grid_size
    raw_covered_parts_locs = []
    if shield_row > 0:
        # Top row
        raw_covered_parts_locs.extend([
            shield_loc - design_grid_size - 1 if shield_column > 0 else None,
            shield_loc - design_grid_size,
            shield_loc - design_grid_size + 1 if shield_column < (design_grid_size - 1) else None,
        ])
    # Central row
    raw_covered_parts_locs.extend([
        shield_loc - 1 if shield_column > 0 else None,
        None,  # Shield itself is excluded obviously
        shield_loc + 1 if shield_column < (design_grid_size - 1) else None,
    ])
    if shield_row < (design_grid_size - 1):
        # Bottom row
        raw_covered_parts_locs.extend([
            shield_loc + design_grid_size - 1 if shield_column > 0 else None,
            shield_loc + design_grid_size,
            shield_loc + design_grid_size + 1 if shield_column < (design_grid_size - 1) else None,
        ])
    bot_parts_lookup = bot.get_property(BattleObjectProperty.BOT_PARTS_LOOKUP) or {}
    covered_parts_locs = [str(l) for l in raw_covered_parts_locs if l is not None and str(l) in bot_parts_lookup]
    return covered_parts_locs


def weapon_affects_only_shields(weapon):
    return (weapon.has_property(BattleObjectProperty.DAMAGE_AFFECTS_POINTS) and
            weapon.get_property(BattleObjectProperty.DAMAGE_AFFECTS_POINTS) == "shield")
