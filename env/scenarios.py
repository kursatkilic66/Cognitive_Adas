"""Test senaryoları (Proje Planı, Tablo 3).

  highway  : Genel otoyol sürüşü, normal trafik (serbest sürüş, hız denemeleri).
  obstacle : S1 ani engel. Bölümün ortasında ego aracın önüne, aynı şeride duran bir
             engel bırakılır. Boş şerit varsa kaçmalı, yoksa fren yapmalı.
  follow   : S2 araç takibi. Önde betikli bir araç hızlanır, yavaşlar ve rastgele bir
             anda ani fren yapar. Güvenli takip mesafesini korumalı.
  slowlead : S3 şerit değiştirme. Önde yolu kapatan yavaş bir araç var, yan şeritlerde
             trafik akıyor. Güvenli boşluk bulunca geçmeli, gereksiz geçiş yapmamalı.

Hız denemeleri için `target_speed` ego aracın hedef hızıdır (m/s). Ego bölüme bu
hızla başlar ve Soar kuralları da bu hızı korumaya çalışır.
"""
from __future__ import annotations

import gymnasium as gym
import highway_env  # noqa: F401  (ortamları gym'e kaydeder)
import numpy as np
from highway_env.vehicle.behavior import IDMVehicle
from highway_env.vehicle.kinematics import Vehicle
from highway_env.vehicle.objects import Obstacle

# Zamanlama: simülasyon 20 Hz'de ilerler, yani her kare 50 ms = 1 Soar karar döngüsü.
# Ajan her 4 karede bir (0.2 s, 5 Hz) yeni bir karar verir. Ajanın model süresi
# kare düzeyinde uygulanır: 3 döngü süren bir karar, 3 kare (150 ms) sonra devreye girer.
SIM_FREQ = 20          # Hz, simülasyon karesi (1 kare = 50 ms)
DECISION_FRAMES = 4    # her kaç karede bir karar (4 kare = 0.2 s)
POLICY_FREQ = SIM_FREQ / DECISION_FRAMES  # 5 Hz, karar frekansı
FRAME_DT = 1 / SIM_FREQ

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
    # highway-env'in kendi "policy" adımı = 1 kare. Eylem yalnızca karar anında
    # (gecikmeden sonra) gönderilir; aradaki karelerde IDLE (mevcut hedefi koru) gider.
    "policy_frequency": SIM_FREQ,
    "simulation_frequency": SIM_FREQ,
    "collision_reward": -1,
    "screen_width": 900,
    "screen_height": 200,
    "scaling": 5.0,
    "show_trajectories": False,
}

SCENARIOS = {
    "highway": {},
    "obstacle": {"vehicles_count": 20},
    "follow": {"vehicles_count": 20},
    "slowlead": {"vehicles_count": 25},
}


# Trafik yoğunluğu: yolda kaç araç var (diğer araçlar ~20-25 m/s ile gider)
TRAFFIC = {"light": 10, "normal": 30, "dense": 50}


def make_env(scenario: str = "highway", render: bool = False, traffic: str | None = None,
             duration: float | None = None):
    cfg = dict(BASE_CONFIG)
    cfg.update(SCENARIOS[scenario])
    if duration:
        cfg["duration"] = duration
    if traffic:
        cfg["vehicles_count"] = TRAFFIC[traffic]
    env = gym.make("highway-v0", render_mode="human" if render else None, config=cfg)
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


def _clear_lane_ahead(env, distance_max: float):
    """Ego şeridinde, egonun 0..distance_max m önündeki araçları kaldırır."""
    road = env.unwrapped.road
    ego = env.unwrapped.vehicle
    lane = road.network.get_lane(ego.lane_index)
    s_ego, _ = lane.local_coordinates(ego.position)
    keep = []
    for v in road.vehicles:
        if v is ego:
            keep.append(v)
            continue
        s_v, lat_v = lane.local_coordinates(v.position)
        if lane.on_lane(v.position, s_v, lat_v, margin=1) and -8 < s_v - s_ego < distance_max:
            continue
        keep.append(v)
    road.vehicles = keep
    return lane, s_ego


class ScriptedLeadVehicle(IDMVehicle):
    """Şerit değiştirmeyen, hızı zamana bağlı bir betikle belirlenen öndeki araç."""

    MAX_BRAKE = 7.0  # m/s², ani fren

    def __init__(self, road, position, heading, speed, profile):
        super().__init__(road, position, heading, speed, enable_lane_change=False)
        self.profile = profile  # t -> (hedef hız, ani fren mi?)
        self.t = 0.0
        self.check_collisions = False

    def act(self, action=None):
        if self.crashed:
            return
        self.follow_road()
        v_target, hard = self.profile(self.t)
        k = 3.0 if hard else 0.6
        acc = float(np.clip(k * (v_target - self.speed), -self.MAX_BRAKE if hard else -3.0, 2.0))
        steering = float(np.clip(self.steering_control(self.target_lane_index),
                                 -self.MAX_STEERING_ANGLE, self.MAX_STEERING_ANGLE))
        Vehicle.act(self, {"steering": steering, "acceleration": acc})  # doğrudan kinematik

    def step(self, dt):
        self.t += dt
        super().step(dt)


class ScenarioEvent:
    """Senaryoya özgü olayı (engel, fren, yavaş araç) yönetir.

    t_event: tehlikenin başladığı an. Tepki süresi bu andan ilk kaçınma eylemine kadar ölçülür.
    """

    t_event: float | None = None

    def describe(self) -> str:
        return ""

    def maybe_trigger(self, env, t: float) -> bool:
        return False


class ObstacleInjector(ScenarioEvent):
    """S1: Belirli bir anda ego aracın önüne duran bir engel koyar."""

    def __init__(self, seed: int, distance_range=(45.0, 60.0), time_range=(4.0, 8.0)):
        rng = np.random.default_rng(seed)
        self.distance = float(rng.uniform(*distance_range))
        self.t_spawn = float(rng.uniform(*time_range))
        self.spawned = False
        self.t_event: float | None = None   # engelin ortaya çıktığı an (tepki süresi için)
        self.obstacle = None

    def describe(self) -> str:
        return f"ENGEL ortaya çıktı ({self.distance:.0f} m önde)"

    def maybe_trigger(self, env, t: float) -> bool:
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
        self.t_event = t
        return True


class FollowScenario(ScenarioEvent):
    """S2: Önde betikli araç. Seyir -> hızlanma -> yavaşlama -> ANİ FREN -> toparlanma."""

    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        # Hızlar, K5'in sollama eşiğinin (hedef 25 - 5 = 20 m/s) üstünde tutulur: S2 bir
        # takip senaryosu, ego frene kadar sollamak yerine takip etmeli.
        self.v_cruise = float(rng.uniform(22, 24))
        self.t_fast = float(rng.uniform(4, 6))       # hızlanmaya başla
        self.t_slow = self.t_fast + float(rng.uniform(4, 6))   # yavaşla
        self.t_brake = self.t_slow + float(rng.uniform(4, 7))  # ani fren (rastgele an)
        self.v_brake = float(rng.uniform(2, 6))       # frenle inilen hız
        self.gap0 = float(rng.uniform(35, 45))        # başlangıç mesafesi
        self.t_event = None
        self.placed = False
        self.lead = None

    def profile(self, t):
        if t < self.t_fast:
            return self.v_cruise, False
        if t < self.t_slow:
            return self.v_cruise + 3.0, False
        if t < self.t_brake:
            return self.v_cruise - 1.5, False
        if t < self.t_brake + 4.0:
            return self.v_brake, True
        return 18.0, False

    def describe(self) -> str:
        return f"ÖNDEKİ ARAÇ ANİ FREN yapıyor ({self.lead.speed:.0f} m/s -> {self.v_brake:.0f} m/s)"

    def place(self, env):
        road = env.unwrapped.road
        lane, s_ego = _clear_lane_ahead(env, self.gap0 + 40)
        pos = lane.position(s_ego + self.gap0, 0)
        self.lead = ScriptedLeadVehicle(road, pos, lane.heading_at(s_ego + self.gap0),
                                        self.v_cruise, self.profile)
        road.vehicles.append(self.lead)
        self.placed = True

    def maybe_trigger(self, env, t: float) -> bool:
        if not self.placed:
            self.place(env)
        if self.t_event is None and t >= self.t_brake:
            self.t_event = t
            return True
        return False


class SlowLeadScenario(ScenarioEvent):
    """S3: Ego şeridinde yolu kapatan yavaş bir araç; yan şeritlerde normal trafik."""

    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.v_slow = float(rng.uniform(10, 14))
        self.gap0 = float(rng.uniform(50, 70))
        self.t_event = 0.0   # tehlike baştan beri var
        self.placed = False
        self.lead = None

    def describe(self) -> str:
        return f"Önde YAVAŞ ARAÇ ({self.v_slow:.0f} m/s, {self.gap0:.0f} m önde)"

    def maybe_trigger(self, env, t: float) -> bool:
        if self.placed:
            return False
        road = env.unwrapped.road
        lane, s_ego = _clear_lane_ahead(env, self.gap0 + 40)
        pos = lane.position(s_ego + self.gap0, 0)
        self.lead = ScriptedLeadVehicle(road, pos, lane.heading_at(s_ego + self.gap0),
                                        self.v_slow, lambda t: (self.v_slow, False))
        road.vehicles.append(self.lead)
        self.placed = True
        return True


def make_event(scenario: str, seed: int) -> ScenarioEvent:
    return {"obstacle": ObstacleInjector, "follow": FollowScenario,
            "slowlead": SlowLeadScenario}.get(scenario, lambda s: ScenarioEvent())(seed)
