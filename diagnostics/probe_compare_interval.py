# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，对照实验确认 setJointInterval 是否锁死关节，并找可行的行程放开方式。
"""
对照实验（每个 case 都用全新加载的临时场景，避免状态污染）：
  case A: 不改 interval，恒定 +10N 推 cart  → 基准（应能移动到约 0.5）
  case B: 改 interval=[-2.4,2.4]，恒定推力 → 对照（若不动=setJointInterval 锁死）
  case C: 改 interval 后再 setJointMode+resetDynamicObject 恢复，恒定推力 → 找解法
  case D: 不改 interval，摆杆设 0.3 rad（不 resetDynamicObject）自由摆动 → 看是否真倒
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

# 枚举 bullet / shape 阻尼相关常量
print("=== bullet / shape damping 常量 ===")
for n in sorted(dir(sim)):
    low = n.lower()
    if ("damp" in low and ("bullet" in low or "shape" in low or "body" in low)):
        try:
            print("  %s = %r" % (n, getattr(sim, n)))
        except Exception:
            pass


def fresh_scene(tag):
    # 停止后必须用 client.step() 推进到真正的停止态，否则 loadScene 报 "simulation is not stopped"
    sim.setStepping(True)
    try:
        sim.stopSimulation()
    except Exception:
        pass
    for _ in range(60):
        if sim.getSimulationState() == sim.simulation_stopped:
            break
        sim.step()
    tmp = os.path.join(tempfile.gettempdir(), "probe_cmp_%s.ttt" % tag)
    shutil.copyfile(scene, tmp)
    sim.loadScene(tmp)
    return sim.getObject("/cart"), sim.getObject("/pole"), \
        sim.getObject("/prismatic_joint"), sim.getObject("/revolute_joint")


def setup_force(pris):
    sim.setObjectInt32Param(pris, sim.jointintparam_motor_enabled, 1)
    sim.setObjectInt32Param(pris, sim.jointintparam_dynctrlmode, sim.jointdynctrl_force)
    sim.setJointMaxForce(pris, 100.0)


def push_cart(tag, pris, cart, force=10.0, steps=120):
    sim.setStepping(True)
    sim.startSimulation()
    for _ in range(10):
        sim.step()
    setup_force(pris)
    sim.setJointTargetForce(pris, force)
    samples = []
    for i in range(steps):
        for _ in range(4):
            sim.step()
        if i in (0, 24, 59, 119):
            samples.append((i + 1, round(sim.getJointPosition(pris), 4),
                            round(sim.getObjectPosition(cart, -1)[0], 4)))
    sim.setJointTargetForce(pris, 0.0)
    sim.stopSimulation()
    print("  [%s] (ctrl, joint_x, cart_x) = %s" % (tag, samples))


print("\n=== case A: 不改 interval，恒定 +10N ===")
c, p, pris, rev = fresh_scene("A")
push_cart("A", pris, c)

print("\n=== case B: interval=[-2.4,2.4]，恒定 +10N ===")
c, p, pris, rev = fresh_scene("B")
print("  interval before:", [round(v, 3) for v in sim.getJointInterval(pris)[1]])
sim.setJointInterval(pris, False, [-2.4, 2.4])
print("  interval after :", [round(v, 3) for v in sim.getJointInterval(pris)[1]])
push_cart("B", pris, c)

print("\n=== case C: interval 放开 + 重建关节模式/复位 ===")
c, p, pris, rev = fresh_scene("C")
sim.setJointInterval(pris, False, [-2.4, 2.4])
sim.setJointMode(pris, sim.jointmode_force, 0)
setup_force(pris)
try:
    sim.resetDynamicObject(c)
except Exception:
    pass
push_cart("C", pris, c)

print("\n=== case D: 摆杆初始 0.3 rad（停止态设角度）自由摆动 ===")
c, p, pris, rev = fresh_scene("D")
# 停止态设关节角 + resetDynamicObject（与 env._reset_physics 一致），再启动
sim.setJointPosition(rev, 0.3)
try:
    sim.resetDynamicObject(p)
except Exception:
    pass
sim.setStepping(True)
sim.startSimulation()
for _ in range(60):
    if sim.getSimulationState() == sim.simulation_advancing_running:
        break
    sim.step()
for _ in range(4):
    sim.step()
samples = []
for i in range(120):
    for _ in range(4):
        sim.step()
    if i in (0, 9, 24, 59, 119):
        th = sim.getJointPosition(rev)
        samples.append((i + 1, round(th, 4), round(math.degrees(th), 1)))
print("  (ctrl, theta_rad, theta_deg) = %s" % samples)
sim.stopSimulation()

print("\n=== 对照实验结束 ===")
