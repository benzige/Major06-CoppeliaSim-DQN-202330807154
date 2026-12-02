# -*- coding: utf-8 -*-
"""验证稳健 reset：stop/start 后循环 client.step() 等待状态真正切换。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
c.setStepping(True)
P = s.getObject("/prismatic_joint")
R = s.getObject("/revolute_joint")

STOPPED, RUNNING = s.simulation_stopped, s.simulation_advancing_running

def wait_state(target, max_steps=50):
    for i in range(max_steps):
        if s.getSimulationState() == target:
            return True, i
        c.step()
    return False, max_steps

for rnd in range(10):
    # --- reset ---
    s.stopSimulation()
    ok1, n1 = wait_state(STOPPED)
    s.setJointPosition(P, 0.0)
    s.setJointPosition(R, 0.0)
    s.setJointTargetForce(P, 0.0)
    s.startSimulation()
    ok2, n2 = wait_state(RUNNING)
    # 推进 4 步稳定
    for _ in range(4):
        c.step()
    st = s.getSimulationState()
    t0 = s.getSimulationTime()
    # 施加 +10N 推进 10 步
    s.setJointTargetForce(P, 10.0)
    for _ in range(10):
        c.step()
    x = s.getObjectPosition(s.getObject("/cart"), -1)[0]
    t1 = s.getSimulationTime()
    print("round %2d | stop_ok=%s(%d) start_ok=%s(%d) state=%d | dt=%.3f x=%.4f"
          % (rnd + 1, ok1, n1, ok2, n2, st, t1 - t0, x))

s.stopSimulation()
