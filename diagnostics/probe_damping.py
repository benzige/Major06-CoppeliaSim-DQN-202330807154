# -*- coding: utf-8 -*-
"""探查当前 cart_pole_3d.ttt 的关节限位与阻尼参数（一次性诊断脚本）。"""
import os
import shutil
import tempfile
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scene = os.path.join(HERE, "cart_pole_3d.ttt")

client = RemoteAPIClient()
sim = client.require("sim")
sim.setStepping(False)
sim.stopSimulation()
tmp = os.path.join(tempfile.gettempdir(), "probe_damping_scene.ttt")
shutil.copyfile(scene, tmp)
sim.loadScene(tmp)

print("=== 可用阻尼/摩擦相关 sim 常量 ===")
names = [n for n in dir(sim) if any(k in n.lower() for k in ("damp", "frict", "interval", "jointfloatparam"))]
for n in sorted(names):
    print("  %s = %r" % (n, getattr(sim, n)))

print("\n=== 关节限位 ===")
for alias in ("prismatic_joint", "revolute_joint"):
    h = sim.getObject("/" + alias)
    cyclic, interval = sim.getJointInterval(h)
    print("  %s: cyclic=%s interval=%s" % (alias, cyclic, [round(v, 4) for v in interval]))

print("\n=== 关节 float 参数 ===")
float_names = [n for n in dir(sim) if n.startswith("jointfloatparam_")]
for alias in ("prismatic_joint", "revolute_joint"):
    h = sim.getObject("/" + alias)
    print("  " + alias + ":")
    for n in float_names:
        try:
            val = sim.getObjectFloatParam(h, getattr(sim, n))
            print("    %s = %r" % (n, val))
        except Exception:
            pass
