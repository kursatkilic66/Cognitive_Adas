"""Domain knowledge of both models: cues, gap facts and the reference decision.

This is the only place where knowledge is defined. The Soar and ACT-R files are
generated from it (tools/gen_knowledge.py), so both models know the same things.

One question covers all three scenarios: is this gap large enough at my speed?
    follow   the gap to the vehicle ahead
    cross    the gap before the next vehicle crosses or merges into my path
             (intersection, roundabout)
    change   the gap in the neighbouring lane (highway)

The numbers are assumptions of this project, not measured driver data.
"""

from __future__ import annotations

# Symbolic cues that a model receives. `stream` says what the side gap refers to.
CUES: dict[str, tuple[str, ...]] = {
    "stream": ("lane", "crossing"),
    "ahead": ("none", "long", "medium", "short"),
    "side": ("none", "long", "medium", "short"),
    "speed": ("slow", "medium", "fast"),
}
DECISIONS = ("go", "wait", "change")
SAFE_DEFAULT = "wait"

# Borders between the bins and the value that stands for each bin
SPEED_BORDERS_MS = (6.0, 20.0)
SPEED_MS = {"slow": 3.0, "medium": 10.0, "fast": 25.0}
GAP_BORDERS_S = (1.5, 3.0, 6.0)  # short | medium | long | none (nobody close)
GAP_S = {"short": 0.75, "medium": 2.25, "long": 4.5}

REACTION_S = 1.0
OWN_BRAKING_MS2 = 3.0  # comfortable braking of the own car
LEAD_BRAKING_MS2 = 5.0  # hard braking of the car ahead
ACCELERATION_MS2 = 3.0
CONFLICT_ZONE_M = 9.0  # lane width (4 m) plus the length of a car (5 m)
LANE_CHANGE_S = 1.0  # extra time to move over

# ACT-R only: how well the facts are known before the first trial ("driving course")
PRIOR_FACT_USES = 10
PRIOR_FACT_AGE_S = 1000.0


def speed_bin(speed_ms: float) -> str:
    slow, medium = SPEED_BORDERS_MS
    return "slow" if speed_ms < slow else "medium" if speed_ms < medium else "fast"


def gap_bin(gap_s: float) -> str:
    short, medium, long = GAP_BORDERS_S
    if gap_s < short:
        return "short"
    return "medium" if gap_s < medium else "long" if gap_s < long else "none"


def needed_gap(relation: str, speed: str) -> float:
    """Smallest safe gap in seconds."""
    v = SPEED_MS[speed]
    # The car ahead may brake harder than I do, so faster driving needs a larger gap.
    follow = REACTION_S + v / 2 * (1 / OWN_BRAKING_MS2 - 1 / LEAD_BRAKING_MS2)
    if relation == "follow":
        return follow
    if relation == "change":
        return follow + LANE_CHANGE_S
    if relation == "cross":
        # Time until my car has left the conflict zone, accelerating from v
        a = ACCELERATION_MS2
        return REACTION_S + ((v**2 + 2 * a * CONFLICT_ZONE_M) ** 0.5 - v) / a
    raise ValueError(relation)


def gap_facts() -> dict[tuple[str, str, str], str]:
    """(relation, gap, speed) -> safe or unsafe. 27 facts."""
    return {
        (relation, gap, speed): "safe" if seconds >= needed_gap(relation, speed) else "unsafe"
        for relation in ("follow", "cross", "change")
        for gap, seconds in GAP_S.items()
        for speed in SPEED_MS
    }


FACTS = gap_facts()


def solve(cues: dict[str, str]) -> tuple[str, int]:
    """The correct decision and the number of facts needed to reach it."""
    ahead, side, speed = cues["ahead"], cues["side"], cues["speed"]
    if cues["stream"] == "lane":
        if ahead == "none":
            return "go", 0
        if FACTS["follow", ahead, speed] == "safe":
            return "go", 1
        if side == "none":
            return "change", 1
        return ("change" if FACTS["change", side, speed] == "safe" else "wait"), 2

    facts = 0
    if side != "none":
        facts += 1
        if FACTS["cross", side, speed] == "unsafe":
            return "wait", facts
    if ahead != "none":
        facts += 1
        if FACTS["follow", ahead, speed] == "unsafe":
            return "wait", facts
    return "go", facts


def reference_decision(cues: dict[str, str]) -> str:
    return solve(cues)[0]


def facts_needed(cues: dict[str, str]) -> int:
    """0: the situation is clear at once. 1 or 2: it has to be thought through."""
    return solve(cues)[1]


def situation(cues: dict[str, str]) -> str:
    """The situation without the cues that cannot matter for the decision.

    Example: on the highway, the neighbouring lane is irrelevant while the gap ahead is safe.
    """
    speed, ahead, side = cues["speed"], cues["ahead"], cues["side"]
    if cues["stream"] == "lane":
        if ahead == "none":
            return "lane: free"
        text = f"lane: ahead {ahead}, {speed}"
        return text if FACTS["follow", ahead, speed] == "safe" else f"{text}, side {side}"
    if side == "none" and ahead == "none":
        return "crossing: free"
    if side != "none" and FACTS["cross", side, speed] == "unsafe":
        return f"crossing: side {side}, {speed}"
    return f"crossing: side {side}, ahead {ahead}, {speed}"
