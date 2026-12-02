"""检查关节动态控制模式、对象静态标记、局部位姿。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

c = RemoteAPIClient()
s = c.require("sim")
s.stopSimulation()

pj = s.getObject("/prismatic_joint")
rj = s.getObject("/revolute_joint")
cart = s.getObject("/cart")
pole = s.getObject("/pole")

print("jointdynctrl consts:", [a for a in dir(s) if a.startswith("jointdynctrl_")])
print("shapeintparam consts:", [a for a in dir(s) if "shapeintparam" in a and ("static" in a or "respond" in a)])

for name, h in [("prismatic", pj), ("revolute", rj)]:
    print(name, "dynctrlmode =", s.getObjectInt32Param(h, s.jointintparam_dynctrlmode),
          "motor =", s.getObjectInt32Param(h, s.jointintparam_motor_enabled),
          "ctrl =", s.getObjectInt32Param(h, s.jointintparam_ctrl_enabled))

for name, h in [("cart", cart), ("pole", pole)]:
    print(name, "static =", s.getObjectInt32Param(h, s.shapeintparam_static),
          "local pos =", [round(x, 4) for x in s.getObjectPosition(h, pj if name == "cart" else rj)],
          "world pos =", [round(x, 4) for x in s.getObjectPosition(h, -1)])

# 尝试把 dynctrlmode 设为 force 并重新测试
print("--- set dynctrlmode force ---")
s.setObjectInt32Param(pj, s.jointintparam_dynctrlmode, s.jointdynctrl_force)
s.setObjectInt32Param(pj, s.jointintparam_motor_enabled, 1)
s.setObjectInt32Param(pj, s.jointintparam_ctrl_enabled, 1)
print("dynctrlmode after =", s.getObjectInt32Param(pj, s.jointintparam_dynctrlmode))
print("jointMaxForce =", s.getJointMaxForce(pj))
s.setJointMaxForce(pj, 100.0)
print("jointMaxForce after =", s.getJointMaxForce(pj))

s.setFloatParam(s.floatparam_simulation_time_step, 0.005)
c.setStepping(True)
s.startSimulation()
s.setJointTargetForce(pj, 10.0)
for i in range(5):
    for _ in range(4):
        s.step()
    print("ctrl", i + 1, "x =", round(s.getObjectPosition(cart, -1)[0], 5),
          "z =", round(s.getObjectPosition(cart, -1)[2], 5),
          "vx =", round(s.getObjectVelocity(cart)[0][0], 5))
c.setStepping(False)
s.stopSimulation()
