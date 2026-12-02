"""诊断 sim.saveScene 为何未落盘：仿真状态 / ASCII 路径 / 中文路径。"""
import os
import tempfile
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")

print("simState =", s.getSimulationState())
print("sceneName =", s.getStringParam(s.stringparam_scene_name))

# 先停仿真（保存场景通常要求 stopped）
try:
    s.stopSimulation()
    print("stopSimulation OK, state =", s.getSimulationState())
except Exception as e:
    print("stopSimulation ERR", repr(e))

candidates = [
    os.path.join(tempfile.gettempdir(), "cart_pole_3d_ascii_test.ttt"),
    "C:/Users/ADMIN~1/cart_pole_3d_short_test.ttt",
    "C:/Users/Admin（无密码）/WorkBuddy/2026-12-02-09-38-14/Major06_CoppeliaSim_DQN/cart_pole_3d.ttt",
]
for p in candidates:
    try:
        r = s.saveScene(p)
        print("save", repr(p), "-> ret", r, "exists", os.path.exists(p),
              "size", os.path.getsize(p) if os.path.exists(p) else "-")
    except Exception as e:
        print("save ERR", repr(p), repr(e))
