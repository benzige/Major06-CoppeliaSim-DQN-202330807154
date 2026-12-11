# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，测试 revolute 关节自由摆动的正确模式设置。
"""
假设：build_scene 里 revolute 用 jointmode_force + motor_enabled=0 + dynctrl_free 会锁死关节。
测试哪种组合能让摆杆在 theta0=0.3 后真实倒下（重力驱动，角速度增大）。

CoppeliaSim 关节模式：
  sim.jointmode_force      = 0  力/力矩模式
  sim.jointmode_velocity   = 1  速度模式
  sim.jointmode_position   = 2  位置模式
dynctrl:
  sim.jointdynctrl_free    = 0
  sim.jointdynctrl_position= 1
  sim.jointdynctrl_force   = 2
  sim.jointdynctrl_velocity= 3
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
    tmp = os.path.join(tempfile.gettempdir(), "probe_free_%s.ttt" % tag)
    shutil.copyfile(scene, tmp)
    sim.loadScene(tmp)
    return sim.getObject("/pole"), sim.getObject("/revolute_joint")


def swing(tag, mode, dynctrl, motor, theta0=0.3, steps=100):
    pole, rev = fresh(tag)
    # 停止态改关节模式
    sim.setJointMode(rev, mode, 0)
    sim.setObjectInt32Param(rev, sim.jointintparam_dynctrlmode, dynctrl)
    sim.setObjectInt32Param(rev, sim.jointintparam_motor_enabled, motor)
    sim.setJointPosition(rev, theta0)
    sim.resetDynamicObject(pole)
    sim.startSimulation()
    for _ in range(60):
        if sim.getSimulationState() == sim.simulation_advancing_running:
            break
        sim.step()
    samples = []
    for i in range(steps):
        for _ in range(4):
            sim.step()
        if i in (0, 9, 24, 49, 99):
            th = sim.getJointPosition(rev)
            om = sim.getJointVelocity(rev)
            samples.append((i + 1, round(th, 4), round(om, 4)))
    sim.stopSimulation()
    print("  [%s] mode=%s dynctrl=%s motor=%s" % (tag, mode, dynctrl, motor))
    print("    (ctrl, theta, omega) = %s" % samples)


print("=== 各关节模式下的摆杆自由摆动（theta0=0.3）===")
print("  常量: force/dynamic=%d passive/kinematic=%d dependent=%d" %
      (sim.jointmode_force, sim.jointmode_passive, sim.jointmode_dependent))
print("  dynctrl: free=%d pos=%d force=%d vel=%d spring=%d" %
      (sim.jointdynctrl_free, sim.jointdynctrl_position,
       sim.jointdynctrl_force, sim.jointdynctrl_velocity, sim.jointdynctrl_spring))
swing("force_free0", sim.jointmode_force, sim.jointdynctrl_free, 0)
swing("force_force1", sim.jointmode_force, sim.jointdynctrl_force, 1)
swing("force_spring", sim.jointmode_force, sim.jointdynctrl_spring, 0)
swing("passive_free", sim.jointmode_passive, sim.jointdynctrl_free, 0)
swing("dep_free", sim.jointmode_dependent, sim.jointdynctrl_free, 0)

print("\n=== 自由关节探针结束 ===")
