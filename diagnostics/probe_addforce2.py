"""验证 addForceAndTorque 持续施力的加速效果（符合 F=ma）。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
cart = s.getObject("/cart")
pj = s.getObject("/prismatic_joint")
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

print("F=10N, m=1kg, 理论 a=10m/s^2, 0.5s 后 x≈1.25m")
for i in range(100):   # 100 物理步 = 0.5 s
    s.addForceAndTorque(cart, [10.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    s.step()
    if (i+1) % 20 == 0:
        pos = s.getObjectPosition(cart, -1)
        print("step %3d t=%.2f x=%.4f vx=%.4f jp=%.4f"
              % (i+1, s.getSimulationTime(), pos[0], s.getObjectVelocity(cart)[0][0],
                 s.getJointPosition(pj)))
c.setStepping(False)
s.stopSimulation()
