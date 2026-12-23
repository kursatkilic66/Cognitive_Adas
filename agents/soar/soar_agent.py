"""SOAR sürüş ajanı: Python <-> Soar köprüsü (SML).

Her adımda:
  1) sembolik durum (adapter çıktısı)  -> input-link'e yazılır (^car ...)
  2) Soar karar döngüsü çalıştırılır   -> öner -> değerlendir -> seç -> uygula
  3) output-link'teki ^command okunur  -> eylem adı + tetiklenen kural
Model süresi = harcanan karar döngüsü sayısı x 50 ms (Newell'in bilişsel zaman ölçeği).
"""
from __future__ import annotations

import os
import re

import soar_sml as sml

from agents.base import DriverAgent

RULES_PATH = os.path.join(os.path.dirname(__file__), "rules", "driving.soar")
CYCLE_TIME = 0.050  # s, bir karar döngüsünün varsayılan bilişsel süresi

# Eşik profilleri. "normal" = driving.soar içindeki değerler (deneyler bununla koşuldu).
# "close" yalnızca gösterim içindir: öndeki araca daha çok yaklaşır, daha sık karar çatışması yaşar.
PROFILES = {
    "normal": {},
    "close": {"min-headway": 0.8, "brake-ttc": 2.0, "free-distance": 22.0},
    # "risky": çok yakın takip ve geç fren; çarpışma ihtimali bilerek yüksek (gösterim için)
    "risky": {"min-headway": 0.4, "brake-ttc": 1.2, "free-distance": 12.0, "emergency-ttc": 0.8},
}

# input-link alanları: adaptördeki ad -> Soar'daki ad
NUMERIC_FIELDS = {
    "ego_speed": "ego-speed", "target_speed": "target-speed",
    "lane": "lane", "lane_count": "lane-count",
    "front_distance": "front-distance", "front_speed": "front-speed",
    "ttc_front": "ttc-front", "headway": "headway",
    "left_gap": "left-gap", "right_gap": "right-gap",
    "left_front_distance": "left-front-distance", "right_front_distance": "right-front-distance",
}
BOOL_FIELDS = {
    "lane_changing": "lane-changing", "obstacle_ahead": "obstacle-ahead",
    "left_lane_free": "left-lane-free", "right_lane_free": "right-lane-free",
}


class SoarDriverAgent(DriverAgent):
    def __init__(self, rules_path: str = RULES_PATH, watch: int = 0, debugger: bool = False,
                 learning: bool = False, profile: str = "normal"):
        # Debugger istenmedikçe ağ dinleyicisi kapalı: birden çok ajan paralel koşabilir.
        port = sml.Kernel.kDefaultSMLPort if debugger else sml.Kernel.kSuppressListener
        self.kernel = sml.Kernel.CreateKernelInNewThread(port)
        if self.kernel.HadError():
            raise RuntimeError(self.kernel.GetLastErrorDescription())
        self.agent = self.kernel.CreateAgent("driver")
        self.rules_path = rules_path
        self._load_rules()
        self._apply_params(PROFILES[profile])
        # Chunking: alt hedefteki akıl yürütmeyi yeni kurallara derler (procedural öğrenme).
        # Öğrenilen kurallar bölümler arasında korunur (init-soar onları silmez).
        self.learning = learning
        self.agent.ExecuteCommandLine("chunk always" if learning else "chunk never")
        self.agent.ExecuteCommandLine(f"watch {watch}")
        if watch:
            self.agent.RegisterForPrintEvent(sml.smlEVENT_PRINT, lambda *a: print(a[-1], end=""), None)
        if debugger:
            # Soar Java Debugger'ı açar (Java kurulu olmalı); kuralları adım adım izlemek için
            self.agent.SpawnDebugger()
        self.step = 0
        self._wmes = {}
        self._car = None

    def _load_rules(self):
        path = self.rules_path.replace("\\", "/")
        result = self.agent.ExecuteCommandLine(f'source "{path}"')
        if not self.agent.GetLastCommandLineResult():
            raise RuntimeError(f"Soar kuralları yüklenemedi:\n{result}")

    def _apply_params(self, params: dict) -> None:
        """Eşikleri değiştirir: ^params'ı kuran başlatma kuralını yeni değerlerle yeniden yükler."""
        if not params:
            return
        with open(self.rules_path, encoding="utf-8") as f:
            text = f.read()
        rule = re.search(r"^sp \{driving\*apply\*initialize$.*?(?=^###|^sp )", text, re.S | re.M).group(0)
        rule = re.sub(r"#.*", "", rule)
        for name, value in params.items():
            rule, n = re.subn(rf"(\^{re.escape(name)}) [\d.]+", rf"\g<1> {value}", rule)
            if n != 1:
                raise ValueError(f"driving.soar içinde ^{name} eşiği bulunamadı")
        out = self.agent.ExecuteCommandLine(rule)
        if not self.agent.GetLastCommandLineResult():
            raise RuntimeError(f"Eşikler uygulanamadı:\n{out}")

    # ---- DriverAgent arayüzü ------------------------------------------------
    def reset(self, seed: int) -> None:
        # Eski girdiyi sil, sonra çalışma belleğini sıfırla (kurallar = procedural bellek korunur)
        if self._car is not None:
            self._car.DestroyWME()
            self.agent.Commit()
        self.agent.ExecuteCommandLine("init-soar")
        self.agent.RunSelf(1)   # initialize-driving; ilk sürüş kararının süresine karışmasın
        self._car = None
        self._wmes = {}
        self.step = 0

    def decide(self, obs: dict) -> tuple[str, float, list[str]]:
        self.step += 1
        self._write_input(obs)

        cycles_before = self.agent.GetDecisionCycleCounter()
        self.agent.RunSelfTilOutput()
        cycles = self.agent.GetDecisionCycleCounter() - cycles_before

        action, rule, candidates = self._read_output()
        trace = [f"{rule}->{action}"] + [f"aday:{c}" for c in sorted(candidates)]
        return action, cycles * CYCLE_TIME, trace

    def chunk_count(self) -> int:
        """Şimdiye kadar öğrenilen chunk (yeni kural) sayısı."""
        out = self.agent.ExecuteCommandLine("print --chunks")
        return sum(1 for line in out.splitlines() if line.strip().startswith("chunk"))

    def learned_rules(self) -> str:
        """Öğrenilen kuralların tam metni (rapor eki için)."""
        out = []
        for line in self.agent.ExecuteCommandLine("print --chunks").splitlines():
            name = line.strip().split(" ")[0]
            if name.startswith("chunk"):
                out.append(self.agent.ExecuteCommandLine(f"print {name}"))
        return "\n".join(out)

    def close(self) -> None:
        self.kernel.DestroyAgent(self.agent)
        self.kernel.Shutdown()

    # ---- input-link / output-link -------------------------------------------
    def _write_input(self, obs: dict) -> None:
        il = self.agent.GetInputLink()
        if self._car is None:
            self._car = il.CreateIdWME("car")
            self._wmes["step"] = self._car.CreateIntWME("step", self.step)
            for py, soar in NUMERIC_FIELDS.items():
                self._wmes[py] = self._car.CreateFloatWME(soar, float(obs[py]))
            for py, soar in BOOL_FIELDS.items():
                self._wmes[py] = self._car.CreateStringWME(soar, "yes" if obs[py] else "no")
        else:
            self._wmes["step"].Update(self.step)
            for py in NUMERIC_FIELDS:
                self._wmes[py].Update(float(obs[py]))
            for py in BOOL_FIELDS:
                self._wmes[py].Update("yes" if obs[py] else "no")
        self.agent.Commit()

    def _read_output(self) -> tuple[str, str, list[str]]:
        ol = self.agent.GetOutputLink()
        if ol is None:
            return "IDLE", "none", []
        action, rule, candidates = "IDLE", "none", []   # Soar çıktı üretmezse güvenli varsayılan
        for i in range(ol.GetNumberChildren()):
            child = ol.GetChild(i)
            if not child.IsIdentifier():
                continue
            wme = child.ConvertToIdentifier()
            if wme.GetParameterValue("step") != str(self.step):
                continue
            if child.GetAttribute() == "command":
                action, rule = wme.GetParameterValue("action"), wme.GetParameterValue("rule")
            elif child.GetAttribute() == "candidate":
                candidates.append(wme.GetParameterValue("rule"))
        return action, rule, candidates
