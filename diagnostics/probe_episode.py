# -*- coding: utf-8 -*-
"""诊断：打印单个 episode 每步状态/动作/终止原因，检查为何回报固定在 44。"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import numpy as np
from cart_pole3d_env import CartPole3DEnv

env = CartPole3DEnv(max_steps=500)
np.random.seed(0)
for ep in range(3):
    obs, _ = env.reset(seed=ep)
    print("=== Episode %d 初始 obs=%s ===" % (ep + 1, np.round(obs, 4)))
    for step in range(1, 80):
        action = int(np.random.randint(2))
        obs, r, ter, tru, info = env.step(action)
        if step <= 5 or ter or tru or step % 10 == 0:
            print("  step=%3d act=%d x=%7.3f xrel=%7.3f v=%7.3f th=%7.4f om=%7.3f ter=%s tru=%s"
                  % (step, action, info["x"], info["x_rel"], obs[1], info["theta"], obs[3], ter, tru))
        if ter or tru:
            print("  -> 结束于 step=%d, 回报=%d, 原因=%s" %
                  (step, step, "terminated" if ter else "truncated"))
            break
env.close()
