# -*- coding: utf-8 -*-
"""诊断 reset 后仿真是否真正推进：连续 10 次 reset，记录 simTime 状态推进与状态变化。"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import numpy as np
from cart_pole3d_env import CartPole3DEnv

env = CartPole3DEnv(max_steps=500)
sim, client = env.sim, env.client
for ep in range(10):
    obs, _ = env.reset(seed=ep)
    # reset 内部 _advance(4) 已推进，这里记录起始 simTime 与 obs
    t0 = sim.getSimulationTime()
    state0 = sim.getSimulationState()
    # 再推进 10 个控制步（恒定动作 1）
    o = obs
    for _ in range(10):
        o, _, _, _, _ = env.step(1)
    t1 = sim.getSimulationTime()
    moved = abs(float(o[0]) - float(obs[0]))
    print("reset %2d | t0=%.4f t1=%.4f dt=%.4f | state=%s | x0=%8.4f x1=%8.4f moved=%.4f | theta0=%7.4f theta1=%7.4f"
          % (ep + 1, t0, t1, t1 - t0, state0, obs[0], o[0], moved, obs[2], o[2]))
env.close()
