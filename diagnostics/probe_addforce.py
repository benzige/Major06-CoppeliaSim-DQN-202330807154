"""直接用 addForceAndTorque 给小车施力，验证动力学是否响应。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()
cart = s.getObject("/cart")
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

for i in range(15):
    s.addForceAndTorque(cart, [10.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    for _ in range(4):
        s.step()
    pos = s.getObjectPosition(cart, -1)
    print("ctrl %2d: x=%.5f vx=%.5f" % (i + 1, pos[0], s.getObjectVelocity(cart)[0][0]))

c.setStepping(False)
s.stopSimulation()
