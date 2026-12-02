# -*- coding: utf-8 -*-
"""测试正确的 reset 时序：stop 后是否要 step 一次让状态切换生效。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
c = RemoteAPIClient()
s = c.require("sim")
c.setStepping(True)

def st():
    return s.getSimulationState()

def try_start(n=5):
    for i in range(n):
        s.startSimulation()
        if st() == 17:
            return True, i
    return False, n

for rnd in range(4):
    print("--- round %d ---" % rnd)
    print("  init state=", st())
    # 确保在 running
    if st() != 17:
        ok, i = try_start()
        print("  start -> ok=%s tries=%d state=%s" % (ok, i, st()))
    # stop
    s.stopSimulation()
    print("  after stop(): state=", st())
    # 尝试用 client.step() 推进后看状态
    c.step()
    print("  after client.step(): state=", st(), "simTime=", s.getSimulationTime())
    # 设置关节
    s.setJointPosition(s.getObject("/prismatic_joint"), 0.0)
    s.setJointPosition(s.getObject("/revolute_joint"), 0.0)
    # start
    s.startSimulation()
    print("  after start(): state=", st())
    if st() != 17:
        c.step()
        print("  after extra step: state=", st())
    # 推进几步看是否动
    for _ in range(4):
        c.step()
    print("  after 4 steps: state=", st(), "simTime=", s.getSimulationTime())
try:
    s.stopSimulation()
except Exception:
    pass
