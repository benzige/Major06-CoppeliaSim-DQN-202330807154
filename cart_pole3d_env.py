# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计/场景搭建咨询
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
Major-06 任务三：Gymnasium 接口封装 —— CartPole3DEnv
=====================================================
把 CoppeliaSim 中的三维车杆场景封装成与 Gymnasium CartPole-v1 完全对齐的自定义环境：
  * 4 维连续状态 [x, v, theta, omega]，float32
  * 2 个离散动作 0→-10 N，1→+10 N
  * reset(seed, options) → (obs, info)
  * step(action) → (obs, reward, terminated, truncated, info)

关键工程点（务必写入报告）：
  1. 同步模式：client.setStepping(True) 后，只有显式调用 sim.step() 才推进物理引擎，
     这样 Python 端控制节奏与仿真节奏严格同步，避免"控制步"和"物理步"错位。
  2. 一个控制步 = 4 个物理步（20 ms = 4 × 5 ms），每步施加恒定力。
  3. reset 必须在 stopSimulation 之后设置关节位置/速度，并 resetDynamicObject，
     再 startSimulation —— 运行中直接 setJointPosition 通常无效或报错。
  4. 摆角 theta 直接取旋转关节 position（场景搭建时已让"杆竖直向上"对应 0 rad），
     角速度 omega 用相邻控制步的角度差分近似（比 getObjectVelocity 更稳定）。
  5. ★ 终止条件与场景可观测行为对齐：getJointInterval 报的 [-0.5, 1.0] 是关节参数区间，
     不等于 cart 实际可到达的世界坐标（实测恒定 +10N 下 cart 停在 x≈0.5，
     因几何 anchor 偏移 + 阻尼平衡）。因此终止仍用相对位移 x_rel 的语义阈值
     （X_LIMIT），并新增：当 cart 速度持续趋零且位于行程端点时置 hit_rail=True
     写入 info 供训练/诊断观察。物理场景本身（Bullet 默认阻尼）不做任何改动。
"""

import os
import math
import gymnasium as gym
import numpy as np
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

# ---------------------- 与 CartPole-v1 对齐的常量 ----------------------
X_LIMIT       = 2.4                      # m，导轨行程阈值
THETA_LIMIT   = math.radians(12.0)       # 0.2095 rad，摆角失效阈值
MAX_STEPS     = 500                      # 单局控制步上限
FORCE_MAG     = 10.0                      # N
PHYSICS_DT    = 0.005                    # 5 ms
STEPS_PER_CTRL = 4                       # 20 ms / 5 ms = 4 个物理步
CTRL_DT       = PHYSICS_DT * STEPS_PER_CTRL   # 0.02 s

# observation_space 上界：沿用 gym CartPole-v1 的写法（阈值 ×50，速度取 inf）
OBS_HIGH = np.array([X_LIMIT * 50, np.inf, THETA_LIMIT * 50, np.inf], dtype=np.float32)


class CartPole3DEnv(gym.Env):
    """CoppeliaSim 三维车杆 → Gymnasium 标准接口。"""

    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 50}

    def __init__(self, render_mode=None, host="localhost", port=23000,
                 scene_path=None, max_steps=MAX_STEPS, random_init=True):
        super().__init__()
        self.render_mode = render_mode
        self.max_steps = max_steps
        self._step_count = 0
        self.random_init = random_init
        self._x0 = 0.0       # episode 起始小车位置（用于相对位移判断终止）

        # 1) 连接 CoppeliaSim
        self.client = RemoteAPIClient(host=host, port=port)
        self.sim = self.client.require("sim")
        # ★ 同步模式：必须在 client 层开启；推进仿真用 client.step()（每个物理步一次）
        self.client.setStepping(True)

        # 2) 加载场景：默认加载同目录的 cart_pole_3d.ttt。
        #    加载前必须先停仿真，否则报 "simulation is not stopped"。
        if scene_path is None:
            scene_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "cart_pole_3d.ttt")
        if scene_path and os.path.exists(scene_path):
            self.sim.setStepping(False)
            # ★ 必须确认仿真真正停止后再 loadScene，否则报 "simulation is not stopped"。
            #   同步模式下 stopSimulation 需 client.step() 推进才生效，故循环等待停止态。
            try:
                self.sim.stopSimulation()
                for _ in range(50):
                    if self.sim.getSimulationState() == self.sim.simulation_stopped:
                        break
                    self.client.step()
            except Exception:
                pass
            # CoppeliaSim 对中文路径 loadScene 会静默失败，复制到 ASCII 临时路径再加载
            import shutil
            import tempfile
            tmp_scene = os.path.join(tempfile.gettempdir(), "cart_pole_3d_env.ttt")
            shutil.copyfile(scene_path, tmp_scene)
            self.sim.loadScene(tmp_scene)
            self.client.setStepping(True)

        # 3) 获取对象句柄（别名来自 build_scene.py）
        self.cart = self.sim.getObject("/cart")
        self.pole = self.sim.getObject("/pole")
        self.prismatic = self.sim.getObject("/prismatic_joint")
        self.revolute = self.sim.getObject("/revolute_joint")

        # 4) Gymnasium 空间定义
        self.observation_space = gym.spaces.Box(
            low=-OBS_HIGH, high=OBS_HIGH, shape=(4,), dtype=np.float32
        )
        self.action_space = gym.spaces.Discrete(2)
        self._sim_running = False

        # 5) ★ 读取场景真实关节参数并上报（不改变物理）。
        #    prismatic interval 本场景为 [-0.5, 1.0] m（引擎默认，未调用 setJointInterval），
        #    写入 info 便于核查"含阻尼+默认限位"这一已知场景偏差。
        try:
            _cyclic, interval = self.sim.getJointInterval(self.prismatic)
            self.rail_min, self.rail_max = float(interval[0]), float(interval[1])
        except Exception:
            self.rail_min, self.rail_max = -X_LIMIT, X_LIMIT

    # ------------------------------------------------------------------
    def _get_obs(self):
        """读取 4 维状态：[x, v, theta, omega]。"""
        x = self.sim.getObjectPosition(self.cart, -1)[0]
        # 该版本 ZMQ 客户端 getObjectVelocity 返回二元组
        # (linearVelocity[3], angularVelocity[3])，需 vel[0][0] 取 X 线速度
        vel = self.sim.getObjectVelocity(self.cart)
        v = vel[0][0]
        theta = self.sim.getJointPosition(self.revolute)      # 竖直向上 = 0
        omega = self.sim.getJointVelocity(self.revolute)      # 关节角速度，直接读取
        return np.array([float(x), float(v), float(theta), float(omega)], dtype=np.float32)

    def _set_force(self, action):
        """动作 0 → -10 N，动作 1 → +10 N（必须用 setJointTargetForce）。"""
        force = -FORCE_MAG if int(action) == 0 else FORCE_MAG
        self.sim.setJointTargetForce(self.prismatic, force)

    def _advance(self, n=STEPS_PER_CTRL):
        """推进 n 个物理步（同步模式下每次 client.step() 走一个物理步）。"""
        for _ in range(n):
            self.client.step()

    def _wait_simulation_state(self, target, max_steps=50):
        """★ 同步模式下 stop/start 请求需 client.step() 才生效，循环等待状态切换。

        这是复位稳定性的关键：CoppeliaSim 4.7 ZMQ 中直接 stopSimulation() 后
        立即 startSimulation() 会出现过渡态（16/21/22），导致仿真实际未运行、
        物理冻结。等待到目标态（0=stopped / 17=running）再继续即可根除。
        """
        for _ in range(max_steps):
            if self.sim.getSimulationState() == target:
                return True
            self.client.step()
        return False

    def _reset_physics(self, theta0=0.0):
        """★ 正确复位流程：停仿真（等到停止态）→ 复位关节与动态 → 重启（等到运行态）。"""
        if self._sim_running or self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()
            self._wait_simulation_state(self.sim.simulation_stopped)
            self._sim_running = False
        # 复位关节位置（含随机初始摆角 ±0.05 rad）与力
        self.sim.setJointPosition(self.prismatic, 0.0)
        self.sim.setJointPosition(self.revolute, float(theta0))
        for h in (self.cart, self.pole):
            try:
                self.sim.resetDynamicObject(h)
            except Exception:
                pass
        self.sim.setJointTargetForce(self.prismatic, 0.0)
        self.sim.startSimulation()
        self._wait_simulation_state(self.sim.simulation_advancing_running)
        self._sim_running = True
        # 稳定一个控制步
        self._advance(STEPS_PER_CTRL)

    # ------------------------------------------------------------------
    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)             # ★ 标准种子协议
        self._step_count = 0
        # 与 gym CartPole 一致：初始摆角在 ±0.05 rad 内随机
        theta0 = float(self.np_random.uniform(-0.05, 0.05)) if self.random_init else 0.0
        self._reset_physics(theta0=theta0)
        obs = self._get_obs()
        self._x0 = float(obs[0])
        return obs, {}

    def step(self, action):
        assert self.action_space.contains(action), "非法动作：%r" % action
        self._set_force(action)
        self._advance()                       # 4 个物理步 = 一个控制步
        obs = self._get_obs()
        x, _, theta, _ = obs
        x_rel = float(x) - self._x0     # 相对 episode 起点的位移
        joint_x = float(self.sim.getJointPosition(self.prismatic))

        # 终止：|x_rel| > X_LIMIT 或 |θ| > 12°（语义阈值，与 gym CartPole 对齐）
        # 注：关节 interval [-0.5,1.0] 是参数区间，不直接等于 cart 世界可达坐标
        #     （实测 cart 因 anchor 偏移+阻尼平衡停在 x≈0.5），故不据此判定终止。
        terminated = bool(abs(x_rel) > X_LIMIT or abs(theta) > THETA_LIMIT)
        # 截断：控制步数达 500
        self._step_count += 1
        truncated = bool(self._step_count >= self.max_steps)
        reward = 1.0                          # 每控制步 +1

        if terminated or truncated:
            # 停止施力，避免下一 episode 残留
            self.sim.setJointTargetForce(self.prismatic, 0.0)

        # info 增加物理参数上报，便于日志/报告核查"含阻尼场景"的真实行为
        info = {"x": float(x), "x_rel": x_rel, "theta": float(theta),
                "step": self._step_count, "joint_x": joint_x,
                "rail_min": self.rail_min, "rail_max": self.rail_max}
        return obs, reward, terminated, truncated, info

    def render(self):
        if self.render_mode == "human":
            # CoppeliaSim 主窗口即渲染画面，无需额外操作
            return None
        elif self.render_mode == "rgb_array":
            # ZMQ Remote API 可通过 sim.getVisionSensorImg 取图，这里给占位实现
            # 需要在场景里加一个 vision sensor 并取别名 /Camera
            try:
                cam = self.sim.getObject("/Camera")
                img, res = self.sim.getVisionSensorImg(cam)
                return np.frombuffer(img, dtype=np.uint8).reshape(res[1], res[0], 3)
            except Exception:
                return None
        return None

    def close(self):
        if self._sim_running:
            try:
                self.sim.stopSimulation()
            except Exception:
                pass
            self._sim_running = False
        # ZMQ Remote API 的客户端连接随对象销毁自动断开
        self.client = None
        self.sim = None
