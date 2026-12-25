"""Test senaryoları (Proje Planı, Tablo 3).

  highway  : Genel otoyol sürüşü, yoğun trafik (S2 araç takibi + S3 şerit değiştirme).
  obstacle : S1 ani engel. Bölümün ortasında ego aracın önüne, aynı şeride duran bir
             engel bırakılır. Boş şerit varsa kaçmalı, yoksa fren yapmalı.
  intersection : Işıksız kavşakta sola dönüş; kesişen trafikte boşluk bulma.
  roundabout   : Dönel kavşağa giriş ve karşıdan çıkış; halkadaki trafikte boşluk bulma.

Modellerin karşılaştırıldığı üç senaryo: highway, intersection, roundabout (env/runner.py).

Hız denemeleri için `target_speed` ego aracın hedef hızıdır (m/s). Ego bölüme bu
hızla başlar ve Soar kuralları da bu hızı korumaya çalışır.
"""
from __future__ import annotations

import warnings

import gymnasium as gym
import highway_env  # noqa: F401  (ortamları gym'e kaydeder)
import numpy as np
from highway_env.vehicle.behavior import IDMVehicle
from highway_env.vehicle.objects import Obstacle

POLICY_FREQ = 5  # Hz: ajan saniyede 5 karar verir (her karar 0.2 s)

BASE_CONFIG = {
    "observation": {"type": "Kinematics", "vehicles_count": 5,
                    "features": ["presence", "x", "y", "vx", "vy"],
                    "normalize": False, "absolute": False},
    "action": {"type": "DiscreteMetaAction",
               # FASTER/SLOWER 5 m/s'lik adımlarla bu hızlar arasında geçiş yapar.
               # 0 dahil, böylece acil durumda tam durabilir.
               "target_speeds": list(range(0, 45, 5))},
    "lanes_count": 3,
    "vehicles_count": 30,
    "vehicles_density": 1.0,
    "duration": 40,              # saniye
    "policy_frequency": POLICY_FREQ,
    "simulation_frequency": 15,
    "collision_reward": -1,
    "screen_width": 900,
    "screen_height": 200,
    "scaling": 5.0,
    "show_trajectories": False,
}

# Kavşak ortamlarının kendi yolu ve trafiği var; yalnızca karar sıklığı ve süre ayarlanır.
JUNCTION_CONFIG = {
    "policy_frequency": POLICY_FREQ,
    "simulation_frequency": 15,
    "duration": 40,              # saniye, otoyolla aynı
}

SCENARIOS = {
    "highway": {},
    "obstacle": {"vehicles_count": 20},
    # Araç üretme olasılığı her adımda uygulanır; 5 Hz'de varsayılan trafik için 0.6 / 5.
    "intersection": {"spawn_probability": 0.6 / POLICY_FREQ,
                     "action": {"type": "DiscreteMetaAction", "lateral": False,
                                "target_speeds": [0, 4.5, 9]}},
    "roundabout": {"action": {"type": "DiscreteMetaAction", "lateral": False,
                              "target_speeds": [0, 4, 8]}},
}

# Kavşaklarda v0: yeni sürümlerde (intersection-v2, roundabout-v1) bazı araçlar geri geri
# gidiyor ve yapay kazalara yol açıyor (highway-env 1.12.2 ile denendi).
ENV_IDS = {
    "highway": "highway-v0",
    "obstacle": "highway-v0",
    "intersection": "intersection-v0",
    "roundabout": "roundabout-v0",
}
JUNCTIONS = ("intersection", "roundabout")


# Trafik yoğunluğu: yolda kaç araç var (diğer araçlar ~20-25 m/s ile gider)
TRAFFIC = {"light": 10, "normal": 30, "dense": 50}


# Kavşak ortamı bu sınıf ayarlarını bütün program için değiştiriyor. Geri alınmazsa, aynı
# işlemde sonra koşan otoyol ve dönel kavşak bölümlerinde trafik farklı davranır.
_TRAFFIC_DEFAULTS = {name: getattr(IDMVehicle, name)
                     for name in ("DISTANCE_WANTED", "COMFORT_ACC_MAX", "COMFORT_ACC_MIN")}


def make_env(scenario: str = "highway", render: bool = False, traffic: str | None = None,
             duration: float | None = None, render_mode: str = "human"):
    cfg = dict(JUNCTION_CONFIG if scenario in JUNCTIONS else BASE_CONFIG)
    cfg.update(SCENARIOS[scenario])
    if duration:
        cfg["duration"] = duration
    if traffic:
        cfg["vehicles_count"] = TRAFFIC[traffic]
    for name, value in _TRAFFIC_DEFAULTS.items():
        setattr(IDMVehicle, name, value)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*is out of date.*")
        env = gym.make(ENV_IDS[scenario], render_mode=render_mode if render else None, config=cfg)
    return env


def reset_env(env, seed: int, start_speed: float):
    """Ortamı sıfırlar ve ego aracı verilen başlangıç hızıyla başlatır.

    Başlangıç hızı hedef hızdan farklıysa Soar kuralları (K6/K8) hızı hedefe getirir.
    """
    obs, info = env.reset(seed=seed)
    ego = env.unwrapped.vehicle
    ego.speed = float(start_speed)
    ego.speed_index = ego.speed_to_index(start_speed)
    ego.target_speed = ego.index_to_speed(ego.speed_index)
    return obs, info


class ObstacleInjector:
    """S1: Belirli bir anda ego aracın önüne duran bir engel koyar."""

    def __init__(self, seed: int, distance_range=(45.0, 60.0), time_range=(4.0, 8.0)):
        rng = np.random.default_rng(seed)
        self.distance = float(rng.uniform(*distance_range))
        self.t_spawn = float(rng.uniform(*time_range))
        self.spawned = False
        self.t_seen: float | None = None   # engelin ortaya çıktığı an (tepki süresi için)
        self.obstacle = None

    def maybe_spawn(self, env, t: float) -> bool:
        if self.spawned or t < self.t_spawn:
            return False
        road = env.unwrapped.road
        ego = env.unwrapped.vehicle
        lane = road.network.get_lane(ego.lane_index)
        s, _ = lane.local_coordinates(ego.position)
        pos = lane.position(s + self.distance, 0)
        # Engelin üstüne/çok yakınına düşen araçları kaldır (fiziksel olarak imkânsız durum olmasın)
        road.vehicles = [v for v in road.vehicles
                         if v is ego or np.linalg.norm(v.position - pos) > 12]
        self.obstacle = Obstacle(road, pos, heading=lane.heading_at(s + self.distance))
        road.objects.append(self.obstacle)
        self.spawned = True
        self.t_seen = t
        return True
