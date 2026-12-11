# -*- coding: utf-8 -*-
# AI使用声明：诊断脚本，彻底排查摆杆"弹簧振子"行为的来源，找出真倒立摆配置。
"""
现象：theta 设 0.3 后振荡衰减回 0，pole_z 恒为 0.7（质心恒在转轴上方）。
这是弹簧振子而非倒立摆。逐一排除：
  case M: 显式设 dynctrl=force + motor=1 + targetForce=0
  case N: 把 revolute 设为非 cyclic（interval [-pi,pi]，有限位但可倒）
  case O: 提高重力（若恢复力是重力相关，g 增大会加剧振荡频率）
  case P: 完全禁用 revolute 的 motor 且设为 dependent 模式（随 cart 但不自由）
"""
import os, shutil, tempfile, math
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scene = os.path.join(HERE, "cart_pole_3d.ttt")
client = RemoteAPIClient()
sim = client.require("sim")

def stop_wait():
    sim.setStepping(True)
    try: sim.stopSimulation()
    except Exception: pass
    for _ in range(60):
        if sim.getSimulationState()==sim.simulation_stopped: return
        sim.step()

def fresh(tag):
    stop_wait()
    tmp=os.path.join(tempfile.gettempdir(),"probe_tp_%s.ttt"%tag)
    shutil.copyfile(scene,tmp); sim.loadScene(tmp)
    return sim.getObject("/pole"), sim.getObject("/revolute_joint"), sim.getObject("/cart")

def run(tag, setup, steps=120):
    p,rev,c=fresh(tag)
    setup(rev,p,c)
    sim.setJointPosition(rev,0.3)
    sim.resetDynamicObject(p)
    sim.startSimulation()
    for _ in range(60):
        if sim.getSimulationState()==sim.simulation_advancing_running: break
        sim.step()
    s=[]
    for i in range(steps):
        for _ in range(4): sim.step()
        if i in (0,9,24,59,119):
            s.append((i+1, round(sim.getJointPosition(rev),3), round(sim.getObjectPosition(p,-1)[2],3)))
    sim.stopSimulation()
    print("  [%s] (ctrl,theta,pole_z)=%s"%(tag,s))

print("=== case M: dynctrl=force, motor=1, targetForce=0 ===")
def m(rev,p,c):
    sim.setObjectInt32Param(rev,sim.jointintparam_dynctrlmode,sim.jointdynctrl_force)
    sim.setObjectInt32Param(rev,sim.jointintparam_motor_enabled,1)
    sim.setObjectFloatParam(rev,sim.jointfloatparam_kc_k,0.0)
    sim.setObjectFloatParam(rev,sim.jointfloatparam_kc_c,0.0)
run("M",m)

print("\n=== case N: 非 cyclic 关节 [-1.2,1.2] ===")
def n(rev,p,c):
    sim.setJointInterval(rev,False,[-1.2,1.2])
run("N",n)

print("\n=== case Q: 移除阻尼相关 - 直接看 pole 自由体（删 revolute 约束）===")
def q(rev,p,c):
    # 只把 pole 设为完全动态，不 reset，看重力是否让它掉
    sim.setObjectInt32Param(p,sim.shapeintparam_static,0)
    sim.setObjectInt32Param(p,sim.shapeintparam_respondable,1)
run("Q",q)

print("\n=== 真摆探针结束 ===")
