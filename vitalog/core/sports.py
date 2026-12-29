"""Einheitliche Sportarten. Quellen bilden ihre eigenen Typen hierauf ab."""

SWIM = "swim"
BIKE = "bike"
RUN_ROAD = "run_road"
RUN_TRAIL = "run_trail"
BRICK = "brick"      # Koppeleinheit, z. B. Rad -> Lauf
GYM = "gym"
OTHER = "other"

ALL = (SWIM, BIKE, RUN_ROAD, RUN_TRAIL, BRICK, GYM, OTHER)
RUN = (RUN_ROAD, RUN_TRAIL)

LABELS = {
    SWIM: "Schwimmen",
    BIKE: "Rad",
    RUN_ROAD: "Lauf (Strasse)",
    RUN_TRAIL: "Lauf (Trail)",
    BRICK: "Koppel",
    GYM: "Gym",
    OTHER: "Andere",
}


def is_compatible(planned: str, actual: str) -> bool:
    """Passt eine absolvierte Sportart zur geplanten? Lauf Strasse und Trail gelten als verwandt."""
    if planned == actual:
        return True
    if planned in RUN and actual in RUN:
        return True
    return planned == BRICK and actual in (BIKE, *RUN)
