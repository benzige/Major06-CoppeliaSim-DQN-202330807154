# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，探明阻尼来源与关节行程 API，为物理改造提供依据。
"""
综合探针：
  1) 枚举所有 damping / floatparam 相关 sim 常量；
  2) 遍历刚体 float param 代码段，找出非零阻尼；
  3) 实测 setJointInterval 能否把 prismatic 行程真正放开到 ±2.4（不锁死）；
  4) 实测摆杆偏离竖直后，自由摆动是会倒下（真物理）还是自动回正（隐藏阻尼）。
所有修改只作用于临时副本场景，不写回正式 cart_pole_3d.ttt。
"""
import os
import shutil
import tempfile
import math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scene = os.path.join(HERE, "cart_pole_3d.ttt")

client = RemoteAPIClient()
sim = client.require("sim")

# 用非步进模式加载临时副本
sim.setStepping(False)
try:
    sim.stopSimulation()
except Exception:
    pass
tmp = os.path.join(tempfile.gettempdir(), "probe_physics_tuning.ttt")
shutil.copyfile(scene, tmp)
sim.loadScene(tmp)

print("=== 1. damping / floatparam 相关常量 ===")
names = [n for n in dir(sim)
         if any(k in n.lower() for k in ("damp", "floatparam", "friction"))]
for n in sorted(names):
    try:
        print("  %s = %r" % (n, getattr(sim, n)))
    except Exception:
        pass

cart = sim.getObject("/cart")
pole = sim.getObject("/pole")

print("\n=== 2. 刚体 float param 代码段扫描（非零值）===")
for alias, h in (("cart", cart), ("pole", pole)):
    nz = []
    for code in range(3000, 3021):
        try:
            v = sim.getObjectFloatParam(h, code)
            if v is not None and abs(float(v)) > 1e-9:
                nz.append((code, round(float(v), 5)))
        except Exception:
            pass
    print("  %s: nonzero float params = %s" % (alias, nz))

pris = sim.getObject("/prismatic_joint")
rev = sim.getObject("/revolute_joint")
print("\n=== 3. setJointInterval 实测 ===")
print("  before: prismatic interval = %s" %
      [round(v, 4) for v in sim.getJointInterval(pris)[1]])
# CoppeliaSim 4.7 签名：setJointInterval(handle, cyclic, interval)
try:
    sim.setJointInterval(pris, False, [-2.4, 2.4])
    print("  after setJointInterval([-2.4,2.4]): %s" %
          [round(v, 4) for v in sim.getJointInterval(pris)[1]])
except Exception as e:
    print("  setJointInterval FAILED: %s" % e)

# ---- 同步模式物理测试 ----
sim.setStepping(True)
sim.startSimulation()
sim.step()

# 让关节电机进入 force 控制
sim.setObjectInt32Param(pris, sim.jointintparam_motor_enabled, 1)
sim.setObjectInt32Param(pris, sim.jointintparam_dynctrlmode, sim.jointdynctrl_force)
sim.setJointMaxForce(pris, 100.0)

print("\n=== 4. 恒定 +10N 推 150 控制步（每步 4 物理步），看能否越过 0.5 ===")
sim.setJointTargetForce(pris, 10.0)
for i in range(150):
    for _ in range(4):
        sim.step()
    if i in (0, 9, 24, 49, 99, 149):
        jx = sim.getJointPosition(pris)
        cx = sim.getObjectPosition(cart, -1)[0]
        print("  ctrl=%3d joint_x=%+.4f cart_x=%+.4f" % (i + 1, jx, cx))
sim.setJointTargetForce(pris, 0.0)

print("\n=== 5. 摆杆偏离 0.3 rad 后自由摆动 150 控制步，看是否倒下 ===")
sim.stopSimulation()
# 等待停止态
for _ in range(50):
    if sim.getSimulationState() == 0:
        break
    sim.step()
# 设置摆杆关节初始角 0.3 rad（force/free 模式下 stop 态设 position）
sim.setJointPosition(rev, 0.3)
# 重置动态物体速度
for h in (cart, pole):
    try:
        sim.resetDynamicObject(h)
    except Exception:
        pass
sim.startSimulation()
for _ in range(20):
    sim.step()
for i in range(150):
    for _ in range(4):
        sim.step()
    if i in (0, 9, 24, 49, 99, 149):
        th = sim.getJointPosition(rev)
        print("  ctrl=%3d theta=%+.4f rad (%.1f deg)" %
              (i + 1, th, math.degrees(th)))

sim.stopSimulation()
print("\n=== 探针结束 ===")
