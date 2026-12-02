"""诊断同步模式：client.setStepping vs sim.setStepping，以及 sim.step 是否推进物理。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")

print("client methods:", [a for a in dir(c) if not a.startswith("_")])
print("sim.setStepping exists:", hasattr(s, "setStepping"))
print("sim.step exists:", hasattr(s, "step"))

s.startSimulation()
print("state after start =", s.getSimulationState(), "time =", s.getSimulationTime())

# ---- 测试 A：sim.setStepping(True) ----
try:
    s.setStepping(True)
    t0 = s.getSimulationTime()
    for _ in range(10):
        s.step()
    t1 = s.getSimulationTime()
    print("A sim.setStepping: t0=%.4f t1=%.4f advanced=%.4f" % (t0, t1, t1 - t0))
except Exception as e:
    print("A ERR", repr(e))

# ---- 测试 B：client.setStepping(True) ----
try:
    c.setStepping(True)
    t0 = s.getSimulationTime()
    for _ in range(10):
        s.step()
    t1 = s.getSimulationTime()
    print("B client.setStepping: t0=%.4f t1=%.4f advanced=%.4f" % (t0, t1, t1 - t0))
except Exception as e:
    print("B ERR", repr(e))

# ---- 测试 C：力是否生效 ----
try:
    pj = s.getObject("/prismatic_joint")
    s.setJointForce(pj, 10.0)
    print("jointForce set ->", s.getJointForce(pj))
    cart = s.getObject("/cart")
    x0 = s.getObjectPosition(cart, -1)[0]
    for _ in range(40):
        s.step()
    x1 = s.getObjectPosition(cart, -1)[0]
    print("force test: x0=%.4f x1=%.4f dx=%.4f" % (x0, x1, x1 - x0))
    print("jointVelocity =", s.getJointVelocity(pj))
    print("objectVelocity cart =", s.getObjectVelocity(cart))
except Exception as e:
    print("C ERR", repr(e))

s.setJointForce(s.getObject("/prismatic_joint"), 0.0)
c.setStepping(False)
s.stopSimulation()
