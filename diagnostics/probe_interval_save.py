# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，验证「停止态改限位→保存→重载」能否既放开行程又不锁死关节。
"""
case E: 停止态 setJointInterval([-2.4,2.4]) → saveScene → loadScene → 推 cart
case F: 直接用 sim.bullet_body_* 常量名读刚体阻尼，并测试设为 0
"""
import os
import shutil
import tempfile
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scene = os.path.join(HERE, "cart_pole_3d.ttt")
client = RemoteAPIClient()
sim = client.require("sim")


def stop_wait():
    sim.setStepping(True)
    try:
        sim.stopSimulation()
    except Exception:
        pass
    for _ in range(60):
        if sim.getSimulationState() == sim.simulation_stopped:
            return
        sim.step()


def fresh(tag):
    stop_wait()
    tmp = os.path.join(tempfile.gettempdir(), "probe_sav_%s.ttt" % tag)
    shutil.copyfile(scene, tmp)
    sim.loadScene(tmp)
    return tmp


print("=== 阻尼参数（用常量名读） ===")
fresh("damp")
for alias in ("cart", "pole"):
    h = sim.getObject("/" + alias)
    for nm in ("bullet_body_lineardamping", "bullet_body_angulardamping"):
        code = getattr(sim, nm, None)
        try:
            v = sim.getObjectFloatParam(h, code)
            print("  %s.%s (code=%s) = %r" % (alias, nm, code, v))
        except Exception as e:
            print("  %s.%s -> %s" % (alias, nm, e))

print("\n=== case E: 停止态改限位→保存→重载→推 cart ===")
tmp = fresh("E")
pris = sim.getObject("/prismatic_joint")
cart = sim.getObject("/cart")
print("  interval before:", [round(v, 3) for v in sim.getJointInterval(pris)[1]])
sim.setJointInterval(pris, False, [-2.4, 2.4])
print("  interval after set:", [round(v, 3) for v in sim.getJointInterval(pris)[1]])
# 保存到另一个 ASCII 路径再重载，强制物理约束重建
tmp2 = os.path.join(tempfile.gettempdir(), "probe_sav_E_modified.ttt")
sim.saveScene(tmp2)
stop_wait()
sim.loadScene(tmp2)
pris = sim.getObject("/prismatic_joint")
cart = sim.getObject("/cart")
print("  interval after reload:", [round(v, 3) for v in sim.getJointInterval(pris)[1]])

sim.setStepping(True)
sim.startSimulation()
for _ in range(60):
    if sim.getSimulationState() == sim.simulation_advancing_running:
        break
    sim.step()
sim.setObjectInt32Param(pris, sim.jointintparam_motor_enabled, 1)
sim.setObjectInt32Param(pris, sim.jointintparam_dynctrlmode, sim.jointdynctrl_force)
sim.setJointMaxForce(pris, 100.0)
sim.setJointTargetForce(pris, 10.0)
samples = []
for i in range(120):
    for _ in range(4):
        sim.step()
    if i in (0, 24, 59, 119):
        samples.append((i + 1, round(sim.getJointPosition(pris), 4),
                        round(sim.getObjectPosition(cart, -1)[0], 4)))
print("  push result (ctrl, joint_x, cart_x) = %s" % samples)
sim.setJointTargetForce(pris, 0.0)
sim.stopSimulation()

print("\n=== 探针结束 ===")
