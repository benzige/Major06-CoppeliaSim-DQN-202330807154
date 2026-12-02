"""测试开启关节电机 + 设置物理步长后，+10N 是否让小车沿 +X 运动。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")

# 先停仿真再改场景参数
s.stopSimulation()
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

print("motor before =", s.getObjectInt32Param(pj, s.jointintparam_motor_enabled))
s.setObjectInt32Param(pj, s.jointintparam_motor_enabled, 1)
print("motor after  =", s.getObjectInt32Param(pj, s.jointintparam_motor_enabled))
print("dt before =", s.getSimulationTimeStep())
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
print("dt after  =", s.getSimulationTimeStep())

c.setStepping(True)
s.startSimulation()
s.setJointForce(pj, 10.0)
print("jointForce =", s.getJointForce(pj))

for i in range(10):
    for _ in range(4):
        s.step()
    pos = s.getObjectPosition(cart, -1)
    vel = s.getObjectVelocity(cart)[0]
    print("ctrl %2d: x=%.5f y=%.5f z=%.5f vx=%.5f t=%.3f"
          % (i + 1, pos[0], pos[1], pos[2], vel[0], s.getSimulationTime()))

s.setJointForce(pj, 0.0)
c.setStepping(False)
s.stopSimulation()
