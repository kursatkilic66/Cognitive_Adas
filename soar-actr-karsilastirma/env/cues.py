"""Turns the state of highway-env into the symbolic cues of env/knowledge.py, and a
decision (go, wait, change) back into an action of highway-env.

Both models use this file, so they see the same cues and drive with the same controls.
Perception is assumed to be free of errors.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from env.adapter import adapter
from env.knowledge import gap_bin, speed_bin
from env.scenarios import JUNCTIONS

TARGET_SPEED_MS = {"highway": 25.0, "intersection": 9.0, "roundabout": 8.0}
SPEED_TOLERANCE_MS = 3.0  # highway: no FASTER or SLOWER this close to the target speed
CAR_LENGTH_M = 5.0
LOOK_AHEAD_M = 60
PATH_WIDTH_M = 3.5  # two paths closer than this cannot be used at the same time
SAME_DIRECTION_RAD = math.radians(45)
DECISION_ZONE_M = 25.0  # junctions: crossing traffic matters this close to an entry
STOP_BEFORE_ENTRY_M = 7.0  # where a waiting car stops, measured from its centre
BRAKING_ROOM_M = 8.0
BRAKING_TIME_S = 0.6  # time constant of the speed controller in highway-env
START_DELAY_S = 0.8  # time lost when starting from rest, measured with this controller
OTHER_SPEED_MS = 5.0  # a slow or waiting car may speed up again, so expect at least this
CLEAR_MARGIN_S = 1.0  # a car that crosses before me must be gone this long before
# Lanes that lead to a point where other traffic joins or crosses. In the simulated
# roundabout, cars entering from the east do not give way, so the ring has one too.
ENTRIES = {
    "intersection": ((("o0", "ir0"),),),
    "roundabout": ((("ser", "ses"), ("ses", "se")), (("se", "ex"), ("ex", "ee"))),
}


@dataclass
class View:
    """What the runner knows at one moment."""

    cues: dict[str, str]
    busy: bool = False  # a lane change is still going on, nothing to decide
    speed: float = 0.0
    lead_speed: float = math.inf
    target_speed: float = 0.0  # what the speed controller currently aims at
    side: str = "LANE_LEFT"  # the better neighbouring lane
    to_entry: float | None = None  # junctions: metres to the entry, None once inside
    raw: dict[str, float] = field(default_factory=dict)

    @property
    def waits_at_entry(self) -> bool:
        return self.to_entry is not None and self.cues["side"] != "none"


def observe(env, scenario: str) -> View:
    return _observe_junction(env, scenario) if scenario in JUNCTIONS else _observe_highway(env)


def to_action(decision: str, view: View, scenario: str) -> str:
    """The same low-level control for every model."""
    if decision == "change":
        return "IDLE" if view.busy else view.side
    target = TARGET_SPEED_MS[scenario]
    if decision == "wait" and view.waits_at_entry:
        # Roll up to the entry at half speed and stop there.
        room = view.to_entry - STOP_BEFORE_ENTRY_M
        wanted = target / 2 if room > BRAKING_ROOM_M else 0.0
        if view.target_speed > wanted:
            return "SLOWER"
        return "FASTER" if view.target_speed < wanted else "IDLE"
    if decision == "wait":
        return "SLOWER" if view.speed > view.lead_speed - 1.0 else "IDLE"
    if scenario in JUNCTIONS:
        return "FASTER" if view.target_speed < target else "IDLE"
    if view.speed < target - SPEED_TOLERANCE_MS:
        return "FASTER"
    return "SLOWER" if view.speed > target + SPEED_TOLERANCE_MS else "IDLE"


# ---- highway: based on the perception in env/adapter.py ----------------------------


def _observe_highway(env) -> View:
    obs = adapter(env, TARGET_SPEED_MS["highway"])
    speed = max(obs["ego_speed"], 1.0)
    # Halving the time to collision puts the limit at 3 s, as in agents/soar/rules.
    ahead = min(obs["headway"], obs["ttc_front"] / 2)
    sides = {
        name: obs[f"{key}_front_distance"] / speed if obs[f"{key}_lane_free"] else 0.0
        for name, key in (("LANE_LEFT", "left"), ("LANE_RIGHT", "right"))
    }
    best = max(sides, key=sides.get)  # equal: left
    cues = {
        "stream": "lane",
        "ahead": gap_bin(ahead),
        "side": gap_bin(sides[best]),
        "speed": speed_bin(obs["ego_speed"]),
    }
    return View(
        cues=cues,
        busy=obs["lane_changing"],
        speed=obs["ego_speed"],
        target_speed=float(env.unwrapped.vehicle.target_speed),
        lead_speed=obs["front_speed"],
        side=best,
        raw={"ahead_s": ahead, "side_s": sides[best]},
    )


# ---- intersection and roundabout: gaps along the planned path ----------------------


def _lane_points(network, index) -> tuple[np.ndarray, np.ndarray]:
    """Positions and headings of a lane, one per metre. Roads never change, so cache."""
    cache = network.__dict__.setdefault("_points", {})
    if index not in cache:
        lane = network.get_lane(index)
        steps = np.arange(0.0, lane.length, 1.0)
        points = np.array([lane.position(s, 0) for s in steps])
        cache[index] = points, np.array([lane.heading_at(s) for s in steps])
    return cache[index]


def _path(vehicle, start_lane=None) -> tuple[np.ndarray, np.ndarray]:
    """The next metres of a vehicle along its route."""
    network = vehicle.road.network
    index = start_lane or vehicle.lane_index
    start = max(0, int(network.get_lane(index).local_coordinates(vehicle.position)[0]))
    points, headings = _lane_points(network, index)
    parts = [(points[start:], headings[start:])]
    length = len(parts[0][0])
    # The route may still contain lanes that have already been passed.
    ahead = [lane[:2] for lane in vehicle.route or []]
    if index[:2] in ahead:
        ahead = ahead[ahead.index(index[:2]) + 1 :]
    for start_node, end_node in ahead:
        if length >= LOOK_AHEAD_M:
            break
        end = _lane_points(network, index)[0][-1]
        lanes = range(len(network.graph[start_node][end_node]))
        candidates = [(start_node, end_node, i) for i in lanes]
        index = min(candidates, key=lambda c: network.get_lane(c).distance(end))
        parts.append(_lane_points(network, index))
        length += len(parts[-1][0])
    points = np.concatenate([p for p, _ in parts])[:LOOK_AHEAD_M]
    return points, np.concatenate([h for _, h in parts])[:LOOK_AHEAD_M]


def _distance_to_entry(ego, scenario: str) -> float | None:
    position = ego.target_lane_index[:2]
    network = ego.road.network
    for lanes in ENTRIES[scenario]:
        if position in lanes:
            here = lanes.index(position)
            lane = network.get_lane(ego.target_lane_index)
            rest = lane.length - lane.local_coordinates(ego.position)[0]
            rest += sum(network.get_lane((*x, 0)).length for x in lanes[here + 1 :])
            # Too late to stop before the entry: the car is committed.
            committed = rest < CAR_LENGTH_M / 2 + BRAKING_TIME_S * ego.speed
            return None if committed else float(rest)
    return None


def _travel_time(distance, speed: float, cruise: float):
    """Time to drive a distance while the speed controller goes up to cruising speed."""
    return distance / cruise + START_DELAY_S * max(0.0, 1 - speed / cruise)


def _observe_junction(env, scenario: str) -> View:
    ego = env.unwrapped.vehicle
    cruise = TARGET_SPEED_MS[scenario]
    points, headings = _path(ego, ego.target_lane_index)
    to_entry = _distance_to_entry(ego, scenario)
    ahead, side, lead_speed = math.inf, math.inf, math.inf
    for other in env.unwrapped.road.vehicles:
        if other is ego or np.linalg.norm(other.position - ego.position) > LOOK_AHEAD_M:
            continue
        on_my_path = np.linalg.norm(points - other.position, axis=1) < PATH_WIDTH_M
        if on_my_path.any():
            distance = int(on_my_path.argmax())
            turn = (other.heading - headings[distance] + math.pi) % (2 * math.pi) - math.pi
            if abs(turn) < SAME_DIRECTION_RAD:
                if distance >= CAR_LENGTH_M / 2:
                    space = max(0.0, distance - CAR_LENGTH_M)
                    closing = ego.speed - other.speed
                    ttc = space / closing if closing > 0.1 else math.inf
                    gap = min(space / max(ego.speed, 3.0), ttc / 2)
                    if gap < ahead:
                        ahead, lead_speed = gap, other.speed
                continue
        # Crossing traffic matters just before the entry. Inside, the crossing is completed.
        if to_entry is None or to_entry > DECISION_ZONE_M or other.lane_index == ego.lane_index:
            continue
        their_points, _ = _path(other)
        close = np.linalg.norm(points[:, None] - their_points[None], axis=2) < PATH_WIDTH_M
        if not close.any():
            continue
        # At every point where the paths meet: how long after me does the other car come?
        my_metres, their_metres = np.nonzero(close)
        their_speed = max(other.speed, OTHER_SPEED_MS)
        after_me = (their_metres - CAR_LENGTH_M) / their_speed - _travel_time(
            my_metres, ego.speed, cruise
        )
        if (after_me < -(2 * CAR_LENGTH_M / their_speed + CLEAR_MARGIN_S)).all():
            continue  # it is gone before I arrive
        side = min(side, max(0.0, float(after_me.min())))
    cues = {
        "stream": "crossing",
        "ahead": gap_bin(ahead),
        "side": gap_bin(side),
        "speed": speed_bin(ego.speed),
    }
    return View(
        cues=cues,
        speed=float(ego.speed),
        target_speed=float(ego.target_speed),
        lead_speed=lead_speed,
        to_entry=to_entry,
        raw={"ahead_s": ahead, "side_s": side},
    )
