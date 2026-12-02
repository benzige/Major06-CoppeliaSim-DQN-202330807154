"""测试 kinematic 模式的位置控制是否可靠（兜底方案）。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
rj = s.getObject("/revolute_joint")
cart = s.getObject("/cart")
pole = s.getObject("/pole")
s.stopSimulation()

# 棱柱关节设为 kinematic
s.setJointMode(pj, s.jointmode_kinematic, 0)
print("prismatic jointMode after =", s.getJointMode(pj))
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

for i in range(10):
    target = 0.1 * (i + 1)
    s.setJointPosition(pj, target)
    for _ in range(4): s.step()
    print("target=%.2f -> jp=%.4f cart_x=%.4f pole_theta=%.4f"
          % (target, s.getJointPosition(pj), s.getObjectPosition(cart,-1)[0],
             s.getJointPosition(rj)))

c.setStepping(False)
s.stopSimulation()
