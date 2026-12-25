"""Kurulum testi: Soar ve highway-env çalışıyor mu? (python test_soar_kurulum.py)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import soar_sml  # noqa: E402

k = soar_sml.Kernel.CreateKernelInNewThread()
a = k.CreateAgent("test")
print("Soar sürümü:", a.ExecuteCommandLine("version").splitlines()[0])
k.Shutdown()

from agents.soar.soar_agent import SoarDriverAgent  # noqa: E402
from env.adapter import adapter  # noqa: E402
from env.scenarios import make_env, reset_env  # noqa: E402

env = make_env()
agent = SoarDriverAgent()
reset_env(env, seed=0, start_speed=25)
agent.reset(0)
obs = adapter(env, 25)
action, t_model, trace = agent.decide(obs)
print("Sembolik durum:", obs)
print(f"Soar kararı: {action}  (model süresi {t_model * 1000:.0f} ms, iz: {trace})")
agent.close()
env.close()
print("\nKurulum tamam.")
