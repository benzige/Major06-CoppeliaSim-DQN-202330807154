"""测试 setJointTargetForce 与关节实际朝向矩阵。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()

pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")

print("=== 关节方向矩阵（第3列=局部Z）===")
m = s.getObjectMatrix(pj, -1)
print("matrix =", [round(v, 3) for v in m])
print("local Z in world =", [round(m[2], 3), round(m[6], 3), round(m[10], 3)])
print("joint interval =", s.getJointInterval(pj))

s.setObjectInt32Param(pj, s.jointintparam_motor_enabled, 1)
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)

c.setStepping(True)
s.startSimulation()
s.setJointTargetForce(pj, 10.0)
print("targetForce =", s.getJointTargetForce(pj), "force =", s.getJointForce(pj))

for i in range(10):
    for _ in range(4):
        s.step()
    pos = s.getObjectPosition(cart, -1)
    print("ctrl %2d: x=%.5f y=%.5f z=%.5f vx=%.5f"
          % (i + 1, pos[0], pos[1], pos[2], s.getObjectVelocity(cart)[0][0]))

s.setJointTargetForce(pj, 0.0)
c.setStepping(False)
s.stopSimulation()
