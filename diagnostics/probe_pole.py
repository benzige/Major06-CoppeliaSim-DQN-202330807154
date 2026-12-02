"""测试摆杆旋转关节是否自由摆动（验证动力学链是否整体工作）。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
import math

c = RemoteAPIClient()
s = c.require("sim")
rj = s.getObject("/revolute_joint")
pole = s.getObject("/pole")
cart = s.getObject("/cart")

s.stopSimulation()
# 把杆扳倒 30 度（停止状态下设关节位置）
print("stopped: rj mode =", s.getJointMode(rj))
s.setJointTargetPosition(rj, math.radians(30)) if hasattr(s, "setJointTargetPosition") else None
s.setObjectOrientation(pole, -1, [0, 0, math.radians(30)])
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)

c.setStepping(True)
s.startSimulation()
print("init theta =", round(s.getJointPosition(rj), 4))
for i in range(100):
    c.step()
    if (i + 1) % 20 == 0:
        print("step %3d t=%.2f theta=%.4f pole_z=%.4f"
              % (i+1, s.getSimulationTime(), s.getJointPosition(rj),
                 s.getObjectPosition(pole, -1)[2]))
c.setStepping(False)
s.stopSimulation()
