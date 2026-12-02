"""最终综合测试：每物理步设力 + 关节类型 + addForceAndTorque 沿轴。"""
import math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

print("joint type =", s.getJointType(pj), "prismatic_subtype =", s.joint_prismatic_subtype)
print("child of joint =", [s.getObjectName(h) for h in s.getObjectsInTree(pj, s.handle_all, 1)])
print("jointMode =", s.getJointMode(pj), "dynctrl =", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

# 方案 A：每物理步设目标力
print("--- A: per-physics-step setJointTargetForce ---")
for i in range(30):
    s.setJointTargetForce(pj, 20.0)
    s.step()
print("A: x =", round(s.getObjectPosition(cart,-1)[0],5), "jp =", round(s.getJointPosition(pj),5))

# 方案 B：addForceAndTorque 沿世界 X（每物理步）
print("--- B: per-physics-step addForceAndTorque on cart ---")
s.setJointTargetForce(pj, 0.0)
for i in range(30):
    s.addForceAndTorque(cart, [20.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    s.step()
print("B: x =", round(s.getObjectPosition(cart,-1)[0],5), "jp =", round(s.getJointPosition(pj),5))

# 方案 C：setJointForce 每步
print("--- C: per-physics-step setJointForce ---")
for i in range(30):
    s.setJointForce(pj, 20.0)
    s.step()
print("C: x =", round(s.getObjectPosition(cart,-1)[0],5), "jp =", round(s.getJointPosition(pj),5),
      "jf =", s.getJointForce(pj))

c.setStepping(False)
s.stopSimulation()
