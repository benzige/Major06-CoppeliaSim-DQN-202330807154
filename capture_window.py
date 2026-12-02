# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计/场景搭建咨询
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
CoppeliaSim 主窗口真实截图（任务书 4.2.4 场景自检 / 报告场景截图）。
GUI 模式下通过 Windows API 定位 CoppeliaSim 窗口并屏幕抓取，
得到真实的三维视图 + 场景层级树（含物理引擎与仿真步长叠加信息）。

输出：
  scene_gui_view.png   —— 自建场景完整侧视图（静态）
  scene_gui_force.png  —— 施加 +10N 恒力 60 控制步后（小车右移、摆杆倾倒）
"""
import os
import math
import shutil
import ctypes
import tempfile
from ctypes import wintypes

from PIL import ImageGrab
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "cart_pole_3d.ttt")
user32 = ctypes.windll.user32
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def find_coppelia_window():
    """枚举顶层窗口，找到标题含 CoppeliaSim 且可见的那个。"""
    hits = []

    def cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if "CoppeliaSim" in buf.value:
            hits.append((hwnd, buf.value))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return hits


def grab_window(hwnd, out_path):
    """把窗口置前后抓取其屏幕矩形。"""
    try:
        user32.SetForegroundWindow(hwnd)
    except Exception:
        pass
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    box = (max(0, rect.left), max(0, rect.top), rect.right, rect.bottom)
    img = ImageGrab.grab(bbox=box, all_screens=True)
    img.save(out_path)
    print("[截图] %s  (%d x %d)" % (out_path, img.width, img.height), flush=True)


def main():
    wins = find_coppelia_window()
    if not wins:
        raise RuntimeError("未找到可见的 CoppeliaSim 窗口（需以 GUI 模式启动，不带 -h）")
    hwnd = wins[0][0]
    print("[窗口] %s" % wins[0][1], flush=True)

    client = RemoteAPIClient()
    sim = client.require("sim")
    client.setStepping(True)

    # 用【保持原文件名的 ASCII 路径】加载，避免中文路径缺陷，同时让窗口标题显示正确场景名
    tmp_dir = os.path.join(tempfile.gettempdir(), "cp3d_scene")
    os.makedirs(tmp_dir, exist_ok=True)
    tmp_scene = os.path.join(tmp_dir, "cart_pole_3d.ttt")
    shutil.copyfile(SCENE, tmp_scene)
    sim.loadScene(tmp_scene)
    print("[场景] 已加载 cart_pole_3d.ttt（ASCII 中转路径）", flush=True)

    # 设定默认相机为完整侧视：从 -Y 看向 +Y，观察 X-Z 竖直平面
    cam = sim.getObject("/DefaultCamera")
    sim.setObjectPosition(cam, -1, [0.0, -3.6, 0.55])
    sim.setObjectOrientation(cam, -1, [math.pi / 2, 0.0, 0.0])
    try:
        sim.cameraFitToView(0)   # 让引擎把场景对象适配进视口
    except Exception as e:
        print("[提示] cameraFitToView 跳过：%s" % e, flush=True)

    for _ in range(2):
        client.step()

    # ---- 1. 静态场景完整侧视图 ----
    grab_window(hwnd, os.path.join(HERE, "scene_gui_view.png"))

    # ---- 2. +10N 恒力自检 ----
    prismatic = sim.getObject("/prismatic_joint")
    cart = sim.getObject("/cart")
    if sim.getSimulationState() != 17:
        sim.startSimulation()
        for _ in range(10):
            client.step()
    for _ in range(60 * 4):                 # 60 控制步 × 4 物理步
        sim.setJointTargetForce(prismatic, 10.0)
        client.step()
    x_end = sim.getObjectPosition(cart, -1)[0]
    theta = sim.getJointPosition(sim.getObject("/revolute_joint"))
    print("[自检] +10N 推进 60 控制步：小车 x = %.4f m，摆角 theta = %.4f rad" %
          (x_end, theta), flush=True)
    grab_window(hwnd, os.path.join(HERE, "scene_gui_force.png"))

    sim.setJointTargetForce(prismatic, 0.0)
    sim.stopSimulation()
    print("[完成] GUI 场景截图已保存，仿真已停止。", flush=True)


if __name__ == "__main__":
    main()
