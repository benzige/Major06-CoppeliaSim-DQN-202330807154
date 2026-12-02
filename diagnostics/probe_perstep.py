"""每个物理步都设力（而非只在开始时设一次），验证 CoppeliaSim 力控。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")
s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()

for i in range(20):
    # 每个物理步都重新设力
    s.setJointTargetForce(pj, 10.0)
    s.step()
    if i % 4 == 3:
        print("phys %2d: x=%.5f jp=%.5f jf=%.3f tf=%.1f"
              % (i+1, s.getObjectPosition(cart,-1)[0], s.getJointPosition(pj),
                 s.getJointForce(pj), s.getJointTargetForce(pj)))

c.setStepping(False)
s.stopSimulation()
