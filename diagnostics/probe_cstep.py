"""决定性测试：用 client.step() 而非 sim.step() 推进仿真。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)

c.setStepping(True)
s.startSimulation()
print("start t =", s.getSimulationTime())

# 用 client.step()
for i in range(5):
    c.step()
print("after 5 client.step(): t =", s.getSimulationTime())

# 设力并用 client.step()
s.setJointTargetForce(pj, 20.0)
print("targetForce =", s.getJointTargetForce(pj))
for i in range(40):
    c.step()
    if (i+1) % 10 == 0:
        print("step %2d: x=%.5f jp=%.5f jf=%.4f t=%.2f"
              % (i+1, s.getObjectPosition(cart,-1)[0], s.getJointPosition(pj),
                 s.getJointForce(pj), s.getSimulationTime()))

c.setStepping(False)
s.stopSimulation()
