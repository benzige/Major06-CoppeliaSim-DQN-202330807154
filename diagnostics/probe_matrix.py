"""决定性测试：运行中设关节位置、设目标力、直接设对象位置，逐一验证。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

def x(): return round(s.getObjectPosition(cart, -1)[0], 5)
def jp(): return round(s.getJointPosition(pj), 5)

print("init x=", x(), "jp=", jp())

# 1) 运行中设关节位置
s.setJointPosition(pj, 0.3)
for _ in range(4): s.step()
print("after setJointPosition(0.3) [running]: x=", x(), "jp=", jp())

# 2) 运行中设目标力
s.setJointTargetForce(pj, 50.0)
print("targetForce=", s.getJointTargetForce(pj))
for _ in range(20): s.step()
print("after targetForce(50) 20 steps: x=", x(), "jp=", jp())

# 3) 运行中直接设对象位置
s.setObjectPosition(cart, -1, [1.0, 0, 0.12])
for _ in range(4): s.step()
print("after setObjectPosition(1.0): x=", x(), "jp=", jp())

c.setStepping(False)
s.stopSimulation()
