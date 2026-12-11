# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，决定性测试——0.5 停住是硬限位还是阻尼平衡；改 interval 后能否恢复关节。
"""
case G: 默认限位 + 100N 大力推 200 步 → 若停在 0.5=硬限位；若继续走=阻尼平衡
case H: 改 interval 后 setJointPosition(0)+resetDynamicObject+重建 motor → 能否解锁
case I: 改 interval 但用 sim.jointmode_position + 直接 setJointPosition(1.5) → 关节本身能否到 1.5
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
    tmp = os.path.join(tempfile.gettempdir(), "probe_dec_%s.ttt" % tag)
    shutil.copyfile(scene, tmp)
    sim.loadScene(tmp)
    return sim.getObject("/cart"), sim.getObject("/pole"), \
        sim.getObject("/prismatic_joint")


def enable_force(pris):
    sim.setObjectInt32Param(pris, sim.jointintparam_motor_enabled, 1)
    sim.setObjectInt32Param(pris, sim.jointintparam_dynctrlmode, sim.jointdynctrl_force)
    sim.setJointMaxForce(pris, 500.0)


def run_push(tag, pris, cart, force, steps=200):
    sim.startSimulation()
    for _ in range(60):
        if sim.getSimulationState() == sim.simulation_advancing_running:
            break
        sim.step()
    enable_force(pris)
    sim.setJointTargetForce(pris, force)
    samples = []
    for i in range(steps):
        for _ in range(4):
            sim.step()
        if i in (0, 24, 59, 119, 199):
            samples.append((i + 1, round(sim.getJointPosition(pris), 3)))
    sim.setJointTargetForce(pris, 0.0)
    sim.stopSimulation()
    print("  [%s] F=%.0fN (ctrl, joint_x) = %s" % (tag, force, samples))


print("=== case G: 默认限位 + 100N 大力推 ===")
c, p, pris = fresh("G")
run_push("G", pris, c, 100.0)

print("\n=== case H: 改 interval 后多重恢复 ===")
c, p, pris = fresh("H")
sim.setJointInterval(pris, False, [-2.4, 2.4])
sim.setJointPosition(pris, 0.0)
sim.resetDynamicObject(c)
enable_force(pris)
run_push("H", pris, c, 100.0)

print("\n=== case I: 改 interval 后用 position 模式直接设 1.5 ===")
c, p, pris = fresh("I")
sim.setJointInterval(pris, False, [-2.4, 2.4])
sim.startSimulation()
for _ in range(60):
    if sim.getSimulationState() == sim.simulation_advancing_running:
        break
    sim.step()
sim.setObjectInt32Param(pris, sim.jointintparam_motor_enabled, 1)
sim.setObjectInt32Param(pris, sim.jointintparam_dynctrlmode, sim.jointdynctrl_position)
sim.setJointTargetPosition(pris, 1.5)
for i in range(120):
    for _ in range(4):
        sim.step()
    if i in (0, 24, 59, 119):
        print("    ctrl=%3d joint_x=%.3f" % (i + 1, sim.getJointPosition(pris)))
sim.stopSimulation()

print("\n=== 决定性探针结束 ===")
