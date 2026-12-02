# -*- coding: utf-8 -*-
"""
Major-06 任务三/四配套自检脚本（写入报告"自检结果"一节）
=========================================================
把三类自检集中在一起，逐项打印 PASS/FAIL，便于截图存档：
  A. 连接验证（4.1.2）：启停仿真、查询对象、ZMQ 同步模式
  B. 场景自检（4.2.4）：给棱柱关节 +10N 恒力，观察小车 +X 加速、摆杆后倾
  C. 环境接口自检（4.3）：reset/step 五元组、空间维度、终止条件

运行：python selftest.py
"""

import time
import numpy as np
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

from cart_pole3d_env import CartPole3DEnv

SLINE = "-" * 56


def test_A_connection():
    print("\n[A] 连接验证（4.1.2）")
    client = RemoteAPIClient()
    sim = client.require("sim")
    try:
        sim.startSimulation()
        print("  [PASS] startSimulation() 成功")
        handles = {n: sim.getObject("/" + n)
                   for n in ["ground", "cart", "pole", "prismatic_joint", "revolute_joint"]}
        print("  [PASS] 对象句柄查询成功：", handles)
        sim.stopSimulation()
        print("  [PASS] stopSimulation() 成功")
        print("  [INFO] CoppeliaSim 版本 appArg:", sim.getStringParam(sim.stringparam_app_arg1) or "N/A")
    except Exception as e:
        print("  [FAIL] 连接/查询失败：%s" % e)
        print("         检查 CoppeliaSim 是否已启动、ZMQ 端口 23000 是否开放。")


def test_B_scene_force():
    print("\n[B] 场景自检：+10N 恒力观察（4.2.4）")
    env = CartPole3DEnv(render_mode="human")
    obs, _ = env.reset()
    x0, theta0 = obs[0], obs[2]
    # 连续施加 +10N（动作 1）10 个控制步
    for _ in range(10):
        obs, _, ter, tru, _ = env.step(1)
        if ter or tru:
            break
    x1, theta1 = obs[0], obs[2]
    ok_x = x1 > x0
    print("  初始 x=%.4f, theta=%.4f → 10步后 x=%.4f, theta=%.4f" % (x0, theta0, x1, theta1))
    print("  [%s] 小车沿 +X 加速（x 增大）" % ("PASS" if ok_x else "FAIL"))
    print("  [INFO] 摆杆后倾现象请对照主窗口视觉确认并截图存档。")
    env.close()


def test_C_env_api():
    print("\n[C] Gymnasium 接口自检（4.3）")
    env = CartPole3DEnv()
    obs, info = env.reset(seed=42)
    print("  [PASS] reset 返回 (obs, info)：obs.shape=%s, dtype=%s, info=%s"
          % (obs.shape, obs.dtype, info))
    print("  [%s] observation_space 维度=%d, dtype=%s"
          % ("PASS" if env.observation_space.shape == (4,) else "FAIL",
             env.observation_space.shape[0], env.observation_space.dtype))
    print("  [%s] action_space=%s" % ("PASS" if env.action_space.n == 2 else "FAIL",
                                      env.action_space))
    obs, r, ter, tru, info = env.step(1)
    five = (obs, r, ter, tru, info)
    ok = len(five) == 5 and isinstance(r, float) and isinstance(ter, bool) and isinstance(tru, bool)
    print("  [%s] step 返回五元组，reward=%.1f, terminated=%s, truncated=%s, info=%s"
          % ("PASS" if ok else "FAIL", r, ter, tru, info))
    # 跑满 500 步确认 truncated 生效
    env.reset()
    steps, truncated_seen = 0, False
    for _ in range(500):
        _, _, ter, tru, _ = env.step(0)
        steps += 1
        if tru:
            truncated_seen = True
            break
    print("  [%s] 500 步上限触发 truncated（在第 %d 步）"
          % ("PASS" if truncated_seen else "FAIL", steps))
    env.close()
    print(SLINE)
    print("自检结束。请把以上输出截图存档，并写入报告对应小节。")


if __name__ == "__main__":
    print(SLINE)
    print("Major-06 CartPole3DEnv 自检")
    print(SLINE)
    test_A_connection()
    test_B_scene_force()
    test_C_env_api()
