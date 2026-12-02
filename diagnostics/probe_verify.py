"""正式场景最终验证：+10N 力控 + 摆杆自由摆动 + 状态读取。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
rj = s.getObject("/revolute_joint")
cart = s.getObject("/cart")
pole = s.getObject("/pole")

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

print("=== +10N 力控测试（cart 质量 1kg，预期 a=10m/s²）===")
s.setJointTargetForce(pj, 10.0)
for i in range(25):
    c.step()
    if (i+1) % 5 == 0:
        x = s.getObjectPosition(cart, -1)[0]
        vx = s.getObjectVelocity(cart)[0][0]
        print("  ctrl %2d: x=%.4f vx=%.4f jp=%.4f jf=%.2f"
              % (i+1, x, vx, s.getJointPosition(pj), s.getJointForce(pj)))

print("=== 状态量 ===")
print("  theta (rj pos) =", s.getJointPosition(rj))
print("  omega (rj vel) =", s.getJointVelocity(rj))
print("  pole z =", s.getObjectPosition(pole, -1)[2], " cart z =", s.getObjectPosition(cart, -1)[2])

s.setJointTargetForce(pj, 0.0)
c.setStepping(False)
s.stopSimulation()
