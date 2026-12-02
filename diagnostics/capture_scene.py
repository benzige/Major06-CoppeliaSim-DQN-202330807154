# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计/场景搭建咨询
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
场景截图工具（任务书 4.2.4 / 报告"场景搭建说明"）
==================================================
用 CoppeliaSim 视觉传感器捕获【真实 3D 场景渲染画面】：
  * scene_side_view.png  —— 侧视图（+10N 自检前，摆杆竖直静止）
  * scene_force_view.png —— 施加 +10N 恒力若干步后（小车右移、摆杆后倾）
  * scene_iso_view.png   —— 斜视图，展示三维结构

CoppeliaSim 4.7 的 createVisionSensor 实测签名：
  createVisionSensor(options:int, intParams:table>=4, floatParams:table>=11)
相机默认朝其局部 -Z 看；绕世界 X 轴 +pi/2 后局部 -Z 指向世界 +Y，
放在 (0,-3,z) 即可正对 X-Z 竖直平面（与 CartPole 摆动平面一致）。
"""
import os
import math
import shutil
import tempfile

import numpy as np
from PIL import Image
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "cart_pole_3d.ttt")
RES = [640, 400]


def ascii_path(src):
    """中文路径下 loadScene 会失败，先复制到 ASCII 临时路径。"""
    dst = os.path.join(tempfile.gettempdir(), "cp3d_capture.ttt")
    shutil.copyfile(src, dst)
    return dst


def make_cam(sim, pos, orient, ortho_size=3.2):
    """创建正交视觉传感器；intParams=[resX,resY,0,0]，floatParams 长度 11。"""
    int_params = [RES[0], RES[1], 0, 0]
    float_params = [0.05, 20.0, 45.0, ortho_size] + [0.0] * 7
    cam = sim.createVisionSensor(1, int_params, float_params)  # options=1 → orthographic
    sim.setObjectAlias(cam, "__capture_cam__")
    sim.setObjectPosition(cam, -1, list(pos))
    sim.setObjectOrientation(cam, -1, list(orient))
    return cam


def grab(sim, cam, out_path):
    img, res = sim.getVisionSensorImg(cam, 0)
    w, h = int(res[0]), int(res[1])
    arr = np.frombuffer(img, dtype=np.uint8).reshape(h, w, 3)[::-1]
    Image.fromarray(arr).save(out_path)
    print("[截图] %s  (%d x %d)" % (out_path, w, h), flush=True)


def main():
    client = RemoteAPIClient()
    sim = client.require("sim")
    client.setStepping(True)

    # 确保加载的是我们自建的场景（直接用句柄探测，避免 getObjects 参数差异）
    try:
        sim.getObject("/prismatic_joint")
    except Exception:
        sim.loadScene(ascii_path(SCENE))
        print("[场景] 已加载 cart_pole_3d.ttt", flush=True)

    # 启动仿真（视觉传感器需要渲染帧）
    if sim.getSimulationState() != 17:
        sim.startSimulation()
        for _ in range(10):
            client.step()
    for _ in range(3):
        client.step()

    # ---- 1. 静态场景侧视图 ----
    cam = make_cam(sim, (0.0, -3.0, 0.40), (math.pi / 2, 0.0, 0.0))
    client.step()
    grab(sim, cam, os.path.join(HERE, "scene_side_view.png"))
    sim.removeObject(cam)

    # ---- 2. 斜视图（展示三维结构）----
    cam = make_cam(sim, (2.2, -3.0, 1.5), (math.pi / 2 - 0.35, 0.0, 0.45), ortho_size=4.0)
    client.step()
    grab(sim, cam, os.path.join(HERE, "scene_iso_view.png"))
    sim.removeObject(cam)

    # ---- 3. +10N 恒力自检：推进 60 个控制步后的画面 ----
    prismatic = sim.getObject("/prismatic_joint")
    cam = make_cam(sim, (0.0, -3.0, 0.40), (math.pi / 2, 0.0, 0.0))
    for _ in range(60 * 4):          # 60 控制步 × 4 物理步
        sim.setJointTargetForce(prismatic, 10.0)
        client.step()
    grab(sim, cam, os.path.join(HERE, "scene_force_view.png"))
    cart = sim.getObject("/cart")
    print("[自检] 施加 +10N 后小车 x = %.4f m" % sim.getObjectPosition(cart, -1)[0], flush=True)
    sim.setJointTargetForce(prismatic, 0.0)
    sim.removeObject(cam)

    sim.stopSimulation()
    print("[完成] 三张真实场景截图已保存，仿真已停止。", flush=True)


if __name__ == "__main__":
    main()
