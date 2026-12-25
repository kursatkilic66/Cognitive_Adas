"""Ortak ajan arayüzü (Proje Planı, Bölüm 6.3).

SOAR ve ACT-R ajanları bu sınıfı uygular. Böylece aynı koşturucu (runner)
iki ajanı da birebir aynı şekilde çalıştırır.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

# highway-env DiscreteMetaAction eylem numaraları
ACTIONS = {"LANE_LEFT": 0, "IDLE": 1, "LANE_RIGHT": 2, "FASTER": 3, "SLOWER": 4}


class DriverAgent(ABC):
    @abstractmethod
    def reset(self, seed: int) -> None:
        """Yeni bölüm (episode) başında çağrılır."""

    @abstractmethod
    def decide(self, obs: dict) -> tuple[str, float, list[str]]:
        """Sembolik durumu alır.

        Dönüş: (eylem adı, model süresi [s], karar izi / tetiklenen kurallar)
        """

    def close(self) -> None:
        """Kaynakları serbest bırakır (gerekirse)."""
