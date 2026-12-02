"""检查关节 locked 状态、interval、以及重置为 force 后的响应。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

print("jointMode =", s.getJointMode(pj))
print("interval =", s.getJointInterval(pj))
print("position =", s.getJointPosition(pj))
print("dynctrl =", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode))
print("velocity_lock =", s.getObjectInt32Param(pj, s.jointintparam_velocity_lock))
print("shape mass cart =", s.getShapeMass(cart), "inertia =", s.getShapeInertia(cart))

# 尝试 setJointPosition 看是否真的能动（判断关节是否 locked）
s.setJointPosition(pj, 0.5)
print("after setJointPosition(0.5):", s.getJointPosition(pj), "cart x =", s.getObjectPosition(cart, -1)[0])
s.setJointPosition(pj, 0.0)

# 重置关节为纯 force 模式
s.setJointMode(pj, s.jointmode_force, 0)
s.setObjectInt32Param(pj, s.jointintparam_dynctrlmode, s.jointdynctrl_force)
s.setObjectInt32Param(pj, s.jointintparam_motor_enabled, 1)
s.setJointMaxForce(pj, 500.0)
print("after reset jointMode =", s.getJointMode(pj), "dynctrl =", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()
s.setJointTargetForce(pj, 20.0)
for i in range(12):
    for _ in range(4):
        s.step()
    pos = s.getObjectPosition(cart, -1)
    print("ctrl %2d: x=%.5f vx=%.5f jointF=%s"
          % (i + 1, pos[0], s.getObjectVelocity(cart)[0][0], s.getJointForce(pj)))
c.setStepping(False)
s.stopSimulation()
