"""排查力未生效：ctrl_enabled、force API 组合、质量。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

print("before: ctrl=", s.getObjectInt32Param(pj, s.jointintparam_ctrl_enabled),
      "motor=", s.getObjectInt32Param(pj, s.jointintparam_motor_enabled),
      "dynctrl=", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode),
      "maxForce=", s.getJointMaxForce(pj),
      "mass=", s.getShapeMass(cart))

# 开启 ctrl_enabled
s.setObjectInt32Param(pj, s.jointintparam_ctrl_enabled, 1)
s.setObjectInt32Param(pj, s.jointintparam_motor_enabled, 1)
s.setObjectInt32Param(pj, s.jointintparam_dynctrlmode, s.jointdynctrl_force)
s.setJointMaxForce(pj, 100.0)
print("after : ctrl=", s.getObjectInt32Param(pj, s.jointintparam_ctrl_enabled),
      "motor=", s.getObjectInt32Param(pj, s.jointintparam_motor_enabled),
      "dynctrl=", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode),
      "maxForce=", s.getJointMaxForce(pj))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

# 同时设两个力 API
s.setJointTargetForce(pj, 10.0)
s.setJointForce(pj, 10.0)
print("target=", s.getJointTargetForce(pj), "force=", s.getJointForce(pj))

for i in range(20):
    for _ in range(4):
        s.step()
    if i % 4 == 0:
        pos = s.getObjectPosition(cart, -1)
        print("ctrl %2d: x=%.5f z=%.5f vx=%.5f t=%.2f"
              % (i + 1, pos[0], pos[2], s.getObjectVelocity(cart)[0][0], s.getSimulationTime()))

c.setStepping(False)
s.stopSimulation()
