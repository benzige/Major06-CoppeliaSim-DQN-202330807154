# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计/场景搭建咨询
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
Major-06 任务二：三维车杆场景自动搭建脚本
=========================================
运行前提：
  1. 已安装 CoppeliaSim 4.7+（Edu 版即可），并启动它。
  2. 已安装 coppeliasim-zmqremoteapi-client。
  3. CoppeliaSim 内置 ZMQ Remote API 服务默认开启，端口 23000。

运行方式：
  （A）在 CoppeliaSim 里打开任意场景后，命令行直接运行：
        python build_scene.py
      脚本会新建空场景 → 搭建 → 另存为 cart_pole_3d.ttt。

  （B）也可以在 CoppeliaSim 的 Lua 脚本里调用 sim = require('sim') 手动搭建，
       本脚本给出的是等价的 Python 端实现，便于复现和参数化。

关键工程点（务必写入报告）：
  * CoppeliaSim 关节的运动轴是其【局部 Z 轴】：
      - 棱柱关节要沿世界 X 轴滑动 → 关节姿态绕世界 Y 轴 +90°：Ry(pi/2)
      - 旋转关节转轴要沿世界 Y 轴（杆在 X-Z 竖直面摆动）→ 绕世界 X 轴 -90°：Rx(-pi/2)
  * 用 setObjectParent(child, parent, True) 的 keepPose=True 保持世界位姿，
    先定位再挂父子关系，避免坐标换算出错。
  * 摆杆几何中心在转轴正上方 0.5 m（半长），这样转动惯量与 gym CartPole 对齐。
"""

import math
import os
import shutil
import tempfile
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

# ---------- 物理参数（与 gym CartPole-v1 经典参数对齐，写报告用） ----------
CART_MASS   = 1.0      # kg
POLE_MASS   = 0.1      # kg
POLE_LEN    = 1.0      # m（半长 0.5 m）
POLE_HALF   = POLE_LEN / 2.0
FORCE_MAG   = 10.0     # N，离散动作 ±10 N
RAIL_LIMIT  = 2.4      # m，导轨行程 ±2.4 m
PHYSICS_DT  = 0.005    # 5 ms，Bullet 默认物理步长
CONTROL_DT  = 0.020    # 20 ms，每 4 个物理步决策一次
ANGLE_LIMIT = math.radians(12.0)   # 0.2095 rad
MAX_STEPS   = 500

SCENE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cart_pole_3d.ttt")


def save_scene_safe(sim, target_path):
    """
    绕过 CoppeliaSim 中文路径缺陷：内部 C++ 保存对 UTF-8 路径支持有问题，
    直接传中文路径会返回 1 但不落盘。先存到 ASCII 临时目录，再复制到目标。
    """
    tmp_path = os.path.join(tempfile.gettempdir(), "cart_pole_3d_build.ttt")
    sim.saveScene(tmp_path)
    if not os.path.exists(tmp_path):
        raise RuntimeError("CoppeliaSim 保存临时场景失败：%s" % tmp_path)
    shutil.copyfile(tmp_path, target_path)
    if not os.path.exists(target_path):
        raise RuntimeError("复制场景到目标路径失败：%s" % target_path)
    return target_path


def set_mass_and_inertia(sim, handle, mass, size):
    """
    设置形状质量。CoppeliaSim 会按几何形状自动重算惯性张量，
    因此用 setShapeMass 即可（等价于在 GUI 的 Shape Dynamics 里填质量）。
    """
    try:
        sim.setShapeMass(handle, mass)
    except Exception as e:
        print("[提示] setShapeMass 调用失败：%s" % e)
        print("       请在 CoppeliaSim 形状属性 Dynamics 中手动设置质量。")


def main():
    client = RemoteAPIClient()   # 默认 localhost:23000
    sim = client.require("sim")

    # ---- 1. 新建空场景 ----
    # 该版本 ZMQ 客户端无 newScene，用 closeScene + loadScene('') 组合
    try:
        sim.closeScene()
        sim.loadScene("")
    except Exception as e:
        print("[提示] 新建空场景失败（不影响继续搭建）：%s" % e)

    # 清除默认场景残留几何体（Floor/box 等），保证场景干净
    try:
        for h in sim.getObjectsInTree(sim.handle_scene, sim.handle_all, 0):
            try:
                if sim.getObjectType(h) in (0, 1):   # 0=shape, 1=joint
                    sim.removeObject(h)
            except Exception:
                pass
    except Exception as e:
        print("[提示] 清理残留对象失败：%s" % e)

    created = []

    def cuboid(name, pos, size, static=False):
        """创建长方体 primitive 并放到世界坐标 pos。"""
        h = sim.createPrimitiveShape(sim.primitiveshape_cuboid, list(size), 0)
        sim.setObjectAlias(h, name)
        sim.setObjectPosition(h, -1, list(pos))
        sim.setObjectOrientation(h, -1, [0.0, 0.0, 0.0])
        if static:
            sim.setObjectInt32Param(h, sim.shapeintparam_static, 1)
        else:
            sim.setObjectInt32Param(h, sim.shapeintparam_static, 0)
            # ★ 动态刚体必须开启 respondable，否则物理引擎不接管其动力学（会自由落体）
            sim.setObjectInt32Param(h, sim.shapeintparam_respondable, 1)
        created.append(h)
        return h

    # ---- 2. 地面（静态，不参与动力学） ----
    ground = cuboid("ground", (0, 0, -0.05), (8.0, 1.0, 0.1), static=True)

    # ---- 3. 导轨可视化体（静态） ----
    rail = cuboid("rail", (0, 0, 0.02), (2 * RAIL_LIMIT + 0.2, 0.06, 0.02), static=True)

    # ---- 4. 棱柱关节：连接世界与小车，沿世界 X 轴 ----
    #     joint 局部 Z → 世界 X：姿态 [0, +pi/2, 0]
    #     该版本签名：createJoint(jointTypeSubtype, jointMode, options, sizes)
    prismatic = sim.createJoint(sim.joint_prismatic_subtype, sim.jointmode_force, 0, None)
    sim.setObjectAlias(prismatic, "prismatic_joint")
    sim.setObjectPosition(prismatic, -1, [0, 0, 0.12])
    sim.setObjectOrientation(prismatic, -1, [0, math.pi / 2, 0])
    # ★ 关节必须挂在静态基准(shape)下，直接挂世界(-1)时动力学引擎不建立约束
    sim.setObjectParent(prismatic, rail, True)   # ★ keepPose=True：先定世界位姿再挂接，约束才正确
    # ★ 注意：CoppeliaSim 4.7 中 setJointInterval 会破坏关节动力学约束（关节被锁死），
    #   因此不调用它。关节保留引擎默认限位（实测 [-0.5, 1.0] m），
    #   env 会通过 getJointInterval 读取该真实限位作为终止依据（不再硬编码 ±2.4 m）。
    sim.setJointMode(prismatic, sim.jointmode_force, 0)
    # ★ 开启电机 + force 控制模式 + 最大力，setJointTargetForce 才能生效
    sim.setObjectInt32Param(prismatic, sim.jointintparam_motor_enabled, 1)
    sim.setObjectInt32Param(prismatic, sim.jointintparam_dynctrlmode, sim.jointdynctrl_force)
    sim.setJointMaxForce(prismatic, 100.0)
    created.append(prismatic)

    # ---- 5. 小车（动态 cuboid，唯一被驱动刚体） ----
    cart_size = (0.30, 0.20, 0.16)
    cart = cuboid("cart", (0, 0, 0.12), cart_size, static=False)
    sim.setObjectParent(cart, prismatic, True)     # ★ keepPose=True：保持世界位姿挂接（实测正确）
    set_mass_and_inertia(sim, cart, CART_MASS, cart_size)

    # ---- 6. 旋转关节：装在小车顶部，转轴沿世界 Y 轴 ----
    #     joint 局部 Z → 世界 Y：姿态 [-pi/2, 0, 0]
    revolute = sim.createJoint(sim.joint_revolute_subtype, sim.jointmode_force, 0, None)
    sim.setObjectAlias(revolute, "revolute_joint")
    sim.setObjectPosition(revolute, -1, [0, 0, 0.12 + cart_size[2] / 2])
    sim.setObjectOrientation(revolute, -1, [-math.pi / 2, 0, 0])
    sim.setJointMode(revolute, sim.jointmode_force, 0)   # force 模式 + 不施力 = 自由摆动
    sim.setObjectInt32Param(revolute, sim.jointintparam_dynctrlmode, sim.jointdynctrl_free)  # 被动自由摆动
    sim.setObjectInt32Param(revolute, sim.jointintparam_motor_enabled, 0)  # 电机关闭
    # 同样不调用 setJointInterval（会破坏动力学约束）；摆杆可自由 360° 摆动
    sim.setObjectParent(revolute, cart, True)   # ★ keepPose=True
    created.append(revolute)

    # ---- 7. 摆杆（动态 cuboid/cylinder，中心在转轴上方 0.5 m） ----
    pole_size = (0.06, 0.06, POLE_LEN)
    pole = cuboid("pole", (0, 0, 0.12 + cart_size[2] / 2 + POLE_HALF),
                  pole_size, static=False)
    sim.setObjectParent(pole, revolute, True)   # ★ keepPose=True
    set_mass_and_inertia(sim, pole, POLE_MASS, pole_size)

    # ---- 8. 设置物理步长 5 ms 并保存场景（绕过中文路径缺陷） ----
    sim.setFloatParam(sim.floatparam_simulation_time_step, PHYSICS_DT)
    save_scene_safe(sim, SCENE_FILE)
    print("[完成] 场景已保存到：%s" % SCENE_FILE)
    print("[参数] 小车 %.1f kg / 摆杆 %.1f kg / 杆长 %.1f m / 控制力 ±%.0f N"
          % (CART_MASS, POLE_MASS, POLE_LEN, FORCE_MAG))
    # ★ 打印关节真实限位（不修改它），供 env 对齐与报告核查
    _cyclic, _interval = sim.getJointInterval(prismatic)
    print("[实测] prismatic 关节限位 = [%.3f, %.3f] m（引擎默认，未调用 setJointInterval）"
          % (_interval[0], _interval[1]))
    _rev_cyclic, _rev_interval = sim.getJointInterval(revolute)
    print("[实测] revolute 关节 cyclic=%s，摆杆可自由转动；关节阻尼 kc_c=0"
          % bool(_rev_cyclic))
    print("[参数] 物理步长 %.0f ms / 控制周期 %.0f ms / 名义行程 ±%.1f m / 失效角 %.4f rad / %d 步上限"
          % (PHYSICS_DT * 1000, CONTROL_DT * 1000, RAIL_LIMIT, ANGLE_LIMIT, MAX_STEPS))


if __name__ == "__main__":
    main()
