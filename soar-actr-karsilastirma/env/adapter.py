"""Algılama adaptörü: highway-env durumu -> sembolik durum (Proje Planı, Tablo 4).

İki ajan da (SOAR ve ACT-R) simülatörü doğrudan görmez; bu fonksiyonun
döndürdüğü sözlüğü görür. Böylece gözlem iki ajan için birebir aynıdır.
"""
from __future__ import annotations

import math

from highway_env.vehicle.objects import Obstacle

INF = 999.0           # "sonsuz" yerine kullanılan değer (Soar sayı karşılaştırabilsin diye)
VIEW_RANGE = 150.0    # m, bu mesafeden uzaktaki araçlar "yok" sayılır
SIDE_FRONT_GAP = 15.0  # m, yan şeritte öndeki araçla en az bu kadar boşluk
SIDE_REAR_GAP = 10.0   # m, yan şeritte arkadaki araçla en az bu kadar boşluk
SIDE_REAR_TTC = 3.0    # s, arkadan yaklaşan araç bu süreden önce yetişmemeli
LANE_CHANGE_OFFSET = 0.8  # m, hedef şerit ortasına bundan uzaksa şerit değişimi sürüyor


def _gap(ego, other, lane) -> float:
    """İki araç arasındaki tampondan tampona boşluk (m). Araç yoksa INF."""
    if other is None:
        return INF
    d = abs(ego.lane_distance_to(other, lane)) - (ego.LENGTH + other.LENGTH) / 2
    return max(0.0, d) if d < VIEW_RANGE else INF


def _side_lane(env, ego, lane_id: int) -> dict:
    """Yan şeritteki boşluğu ve şeridin güvenli olup olmadığını hesaplar."""
    road = env.unwrapped.road
    _from, _to, _ = ego.target_lane_index
    lanes = road.network.graph[_from][_to]
    if lane_id < 0 or lane_id >= len(lanes):
        return {"free": False, "gap": 0.0, "front": 0.0}  # böyle bir şerit yok
    lane_index = (_from, _to, lane_id)
    lane = road.network.get_lane(lane_index)
    front, rear = road.neighbour_vehicles(ego, lane_index)
    front_gap = _gap(ego, front, lane)
    rear_gap = _gap(ego, rear, lane)
    rear_ttc = INF
    if rear is not None and rear.speed > ego.speed:
        rear_ttc = rear_gap / (rear.speed - ego.speed)
    front_ok = front_gap > SIDE_FRONT_GAP and not (
        front is not None and front.speed < 1.0 and front_gap < 40.0)  # yan şeritte engel
    free = front_ok and rear_gap > SIDE_REAR_GAP and rear_ttc > SIDE_REAR_TTC
    return {"free": free, "gap": min(front_gap, rear_gap), "front": front_gap}


def adapter(env, target_speed: float) -> dict:
    """Ortamın anlık durumunu Tablo 4'teki sembolik alanlara çevirir."""
    ego = env.unwrapped.vehicle
    road = env.unwrapped.road
    lane_id = ego.target_lane_index[2]   # şerit değişimi sürüyorsa hedef şerit
    lane_count = len(road.network.graph[ego.target_lane_index[0]][ego.target_lane_index[1]])

    lane = road.network.get_lane(ego.target_lane_index)
    front, _ = road.neighbour_vehicles(ego, ego.target_lane_index)
    front_distance = _gap(ego, front, lane)
    # Şerit değişimi sürerken araç fiziksel olarak hâlâ eski şeritte de duruyor:
    # eski şeritteki öndeki araç daha yakınsa onu "öndeki araç" say.
    if ego.lane_index != ego.target_lane_index:
        old_lane = road.network.get_lane(ego.lane_index)
        old_front, _ = road.neighbour_vehicles(ego, ego.lane_index)
        old_distance = _gap(ego, old_front, old_lane)
        if old_distance < front_distance:
            front, front_distance = old_front, old_distance
    if front_distance >= INF:
        front = None
    front_speed = front.speed if front is not None else INF

    ttc = INF
    if front is not None and ego.speed > front.speed:
        ttc = front_distance / (ego.speed - front.speed)
    headway = front_distance / ego.speed if (front is not None and ego.speed > 0.1) else INF

    left = _side_lane(env, ego, lane_id - 1)    # highway-env'de 0 = en sol şerit
    right = _side_lane(env, ego, lane_id + 1)

    return {
        "ego_speed": round(float(ego.speed), 2),
        "target_speed": float(target_speed),
        "lane": int(lane_id),
        "lane_count": int(lane_count),
        "lane_changing": abs(lane.local_coordinates(ego.position)[1]) > LANE_CHANGE_OFFSET,
        "front_distance": round(float(front_distance), 2),
        "front_speed": round(float(front_speed), 2),
        "ttc_front": round(float(min(ttc, INF)), 2),
        "headway": round(float(min(headway, INF)), 2),
        "obstacle_ahead": front is not None and (isinstance(front, Obstacle) or front.speed < 1.0),
        "left_lane_free": left["free"],
        "right_lane_free": right["free"],
        "left_gap": round(float(left["gap"]), 2),
        "right_gap": round(float(right["gap"]), 2),
        "left_front_distance": round(float(left["front"]), 2),
        "right_front_distance": round(float(right["front"]), 2),
    }


def is_finite(x: float) -> bool:
    return x < INF and not math.isnan(x)
