"""诊断 env 的力控与复位行为。"""
from cart_pole3d_env import CartPole3DEnv
import numpy as np

env = CartPole3DEnv(random_init=False)
print("=== reset(random_init=False) ===")
obs, _ = env.reset(seed=0)
print("obs0 =", obs)
print("sim running =", env._sim_running)
print("jointTargetForce =", env.sim.getJointTargetForce(env.prismatic))

print("=== 连续动作 1（+10N）===")
for i in range(10):
    obs, r, ter, tru, info = env.step(1)
    print("step %2d: x=%.5f v=%.5f theta=%.5f jf=%.2f tf=%.2f"
          % (i+1, obs[0], obs[1], obs[2],
             env.sim.getJointForce(env.prismatic),
             env.sim.getJointTargetForce(env.prismatic)))
env.close()
