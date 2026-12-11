# -*- coding: utf-8 -*-
"""诊断：为何恒定力下关节位置卡在 0.5 不动。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cart_pole3d_env import CartPole3DEnv

env = CartPole3DEnv(random_init=False)
sim, h = env.sim, env.prismatic

print("=== 关节配置 ===")
for name in ("jointintparam_motor_enabled", "jointintparam_dynctrlmode"):
    try:
        print(" ", name, "=", sim.getObjectInt32Param(h, getattr(sim, name)))
    except Exception as e:
        print(" ", name, "ERR", e)
print("  mode =", sim.getJointMode(h))
print("  maxForce =", sim.getJointMaxForce(h))
print("  interval =", sim.getJointInterval(h))

print("\n=== reset 后 ===")
obs, _ = env.reset()
print("  obs =", obs, " joint_x =", sim.getJointPosition(h))
print("  cart x =", sim.getObjectPosition(env.cart, -1))
print("  pole pos =", sim.getObjectPosition(env.pole, -1))
print("  cart parent =", sim.getObjectParent(env.cart))
print("  pole parent =", sim.getObjectParent(env.pole))

print("\n=== 施加 +10N 后逐步 ===")
env._set_force(1)
for i in range(6):
    env._advance(4)
    print("  step%d joint_x=%+.5f cart_x=%+.5f theta=%+.5f"
          % (i + 1, sim.getJointPosition(h), sim.getObjectPosition(env.cart, -1)[0],
             sim.getJointPosition(env.revolute)))

print("\n=== 换用 setJointTargetForce 直接测（停仿真重设）===")
sim.stopSimulation()
env._wait_simulation_state(sim.simulation_stopped)
sim.setJointPosition(h, -0.4)
sim.resetDynamicObject(env.cart)
sim.setJointTargetForce(h, 10.0)
sim.startSimulation()
env._wait_simulation_state(sim.simulation_advancing_running)
for i in range(6):
    env._advance(4)
    print("  step%d joint_x=%+.5f cart_x=%+.5f"
          % (i + 1, sim.getJointPosition(h), sim.getObjectPosition(env.cart, -1)[0]))
env.close()
