# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，验证摆杆自动回正是否由关节刚度 kc_k 的恢复力矩造成。
"""
case J: 默认 kc_k=0.1，theta0=0.3 → 已观测会回正
case K: revolute kc_k=0，theta0=0.3，自由摆动 → 若持续倒下=刚度是元凶
case L: revolute kc_k=0 + 用 setJointTargetForce 反向施力 → 关节是否还能被动摆动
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
    tmp = os.path.join(tempfile.gettempdir(), "probe_stiff_%s.ttt" % tag)
    shutil.copyfile(scene, tmp)
    sim.loadScene(tmp)
    return sim.getObject("/cart"), sim.getObject("/pole"), \
        sim.getObject("/prismatic_joint"), sim.getObject("/revolute_joint")


def swing(tag, rev, pole, theta0=0.3, steps=150):
    # 停止态设角度，不 resetDynamicObject（避免清掉关节角）
    sim.setJointPosition(rev, theta0)
    sim.startSimulation()
    for _ in range(60):
        if sim.getSimulationState() == sim.simulation_advancing_running:
            break
        sim.step()
    samples = []
    for i in range(steps):
        for _ in range(4):
            sim.step()
        if i in (0, 9, 24, 49, 99, 149):
            th = sim.getJointPosition(rev)
            samples.append((i + 1, round(th, 4), round(math.degrees(th), 1)))
    sim.stopSimulation()
    print("  [%s] (ctrl, theta_rad, theta_deg) = %s" % (tag, samples))


print("=== 刚度参数当前值 ===")
fresh("kv")
rev = sim.getObject("/revolute_joint")
for nm in ("jointfloatparam_kc_k", "jointfloatparam_kc_c"):
    code = getattr(sim, nm)
    print("  rev.%s = %r" % (nm, sim.getObjectFloatParam(rev, code)))

print("\n=== case J: 默认 kc_k=0.1，theta0=0.3 ===")
c, p, pris, rev = fresh("J")
swing("J", rev, p)

print("\n=== case K: revolute kc_k=0，theta0=0.3 ===")
c, p, pris, rev = fresh("K")
sim.setObjectFloatParam(rev, sim.jointfloatparam_kc_k, 0.0)
print("  rev.kc_k after set = %r" %
      sim.getObjectFloatParam(rev, sim.jointfloatparam_kc_k))
swing("K", rev, p)

print("\n=== case L: kc_k=0 + kc_c=0，theta0=0.3（完全自由） ===")
c, p, pris, rev = fresh("L")
sim.setObjectFloatParam(rev, sim.jointfloatparam_kc_k, 0.0)
sim.setObjectFloatParam(rev, sim.jointfloatparam_kc_c, 0.0)
swing("L", rev, p)

print("\n=== 刚度探针结束 ===")
