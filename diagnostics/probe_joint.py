"""深入诊断关节模式、电机、父子关系与物理步长。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")

print("=== joint mode 常量 ===")
for attr in sorted(a for a in dir(s) if a.startswith("jointmode_")):
    print(" ", attr, "=", getattr(s, attr))

print("=== joint int params 常量（含 motor） ===")
for attr in sorted(a for a in dir(s) if "jointintparam" in a):
    print(" ", attr, "=", getattr(s, attr))

pj = s.getObject("/prismatic_joint")
rj = s.getObject("/revolute_joint")
cart = s.getObject("/cart")
pole = s.getObject("/pole")

print("=== 当前关节属性 ===")
for name, h in [("prismatic", pj), ("revolute", rj)]:
    print(name, "jointMode =", s.getJointMode(h), "pos =", s.getJointPosition(h))
    for attr in sorted(a for a in dir(s) if "jointintparam" in a):
        try:
            v = s.getObjectInt32Param(h, getattr(s, attr))
            if v:
                print("   ", attr, "=", v)
        except Exception:
            pass

print("=== 父子关系 ===")
for name, h in [("cart", cart), ("pole", pole), ("prismatic", pj), ("revolute", rj)]:
    try:
        parent = s.getObjectParent(h)
        print(name, "parent =", parent, s.getObjectName(parent) if parent >= 0 else "None")
    except Exception as e:
        print(name, "parent ERR", e)

print("=== 物理步长 ===")
for fn in ("getSimulationTimeStep", "getEngineInt32Param"):
    try:
        if fn == "getSimulationTimeStep":
            print("dt =", s.getSimulationTimeStep())
        else:
            print("engine dt =", s.getEngineInt32Param(s.getObject("/cart"), 0))
    except Exception as e:
        print(fn, "ERR", e)
