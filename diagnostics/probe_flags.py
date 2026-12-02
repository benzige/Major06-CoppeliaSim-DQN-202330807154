"""一次性 dump 动力学相关标志位、引擎、常量值。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")

print("=== dynctrl 常量值 ===")
for a in sorted(x for x in dir(s) if x.startswith("jointdynctrl_")):
    print(" ", a, "=", getattr(s, a))

print("=== bool/int params 中动力学相关 ===")
for a in sorted(x for x in dir(s) if x.startswith(("boolparam_", "intparam_")) and any(
        k in x for k in ("dynamic", "physic", "engine", "gravity", "step"))):
    try:
        v = s.getBoolParam(getattr(s, a)) if a.startswith("boolparam_") else s.getInt32Param(getattr(s, a))
        print(" ", a, "=", v)
    except Exception as e:
        print(" ", a, "ERR", e)

pj = s.getObject("/prismatic_joint")
cart = s.getObject("/cart")
pole = s.getObject("/pole")
print("=== shape flags ===")
for name, h in [("cart", cart), ("pole", pole)]:
    print(name, "static =", s.getObjectInt32Param(h, s.shapeintparam_static),
          "respondable =", s.getObjectInt32Param(h, s.shapeintparam_respondable))
print("=== joint flags ===")
for name, h in [("prismatic", pj)]:
    print(name, "dynctrlmode =", s.getObjectInt32Param(h, s.jointintparam_dynctrlmode),
          "motor =", s.getObjectInt32Param(h, s.jointintparam_motor_enabled),
          "ctrl =", s.getObjectInt32Param(h, s.jointintparam_ctrl_enabled))

print("=== 引擎 ===")
for a in sorted(x for x in dir(s) if "engine" in x.lower() and "name" in x.lower()):
    print(" ", a)
try:
    print("getCurrentEngine =", s.getCurrentPhysicsEngine())
except Exception as e:
    print("engine ERR", e)
