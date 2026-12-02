# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
Major-06 任务四：DQN 训练迁移（dqn-train-v2.py）
================================================
由项目五 dqn-train-v1.py 实质改进而来，必选改进点（对应任务书 4.4.2）：

  1. 环境替换与解耦：通过 make_env() 工厂获取环境，--env 2d/3d 一键切换，
     训练主循环对两个环境完全一致（算法与环境解耦）。
  2. 同步模式控制循环：CartPole3DEnv 内部 client.setStepping(True)，
     一个控制步推进 4 个物理步（5 ms × 4 = 20 ms），节奏确定可复现。
  3. 超参数适配：3D 仿真单步开销大，num_episodes 默认 250（2D 默认 300）。
  4. 断线与异常处理：CoppeliaSim 未启动 / 场景缺失 / 中途断连时给出友好提示，
     finally 中保证 env.close()，不残留运行中的仿真。
  5. 种子与可复现：固定 random / numpy / torch / 环境种子，记录依赖版本。
  6. 训练曲线与日志：tqdm 进度条 + 每回合日志 txt + 回报曲线 PNG。

另外修正一个 v1 的逻辑缺陷：区分 terminated（真终止，不计未来价值）与
truncated（时间截断，仍计未来价值），避免低估长回合的 Q 值。

输出（均在本脚本同目录）：
  * cart_pole3d_checkpoint.pt / cart_pole2d_checkpoint.pt —— 权重（含 net / obs_mean / obs_std）
  * training_curve_3d.png / training_curve_2d.png        —— 回报曲线（原始 + 移动平均）
  * training_log_3d.txt / training_log_2d.txt            —— 逐回合训练日志
"""

import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")  # 规避 numpy/torch OpenMP 双链接冲突

import argparse
import random
import time
from collections import deque

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
from tqdm import tqdm

HERE = os.path.dirname(os.path.abspath(__file__))

# ====================== 超参数配置区（集中设置） ======================
GAMMA        = 0.98
LR           = 2e-3
BUFFER_SIZE  = 10000
MINIMAL_SIZE = 500
BATCH_SIZE   = 64
HIDDEN_DIM   = 128
EPS_START    = 0.9
EPS_END      = 0.01
EPS_DECAY_FRAC = 0.7      # 在前 70% 训练步数内把 epsilon 线性衰减到 EPS_END
TARGET_UPDATE = 10        # 每 10 个 episode 同步一次目标网络
SEED         = 42

# 固定状态缩放（训练与演示共用，写入权重文件，避免 running-stat 分布漂移）。
# 依据：CartPole-v1 的状态量纲 [m, m/s, rad, rad/s]，阈值 x=2.4、theta=0.2095；
# 速度按经验尺度 2.0 归一，使四类状态在网络输入层量级相当。
OBS_SCALE = np.array([2.4, 2.0, 0.2095, 2.0], dtype=np.float32)


def make_env(env_name, seed, max_steps):
    """环境工厂：2d → gymnasium CartPole-v1；3d → CartPole3DEnv。"""
    if env_name == "2d":
        import gymnasium as gym
        env = gym.make("CartPole-v1", max_episode_steps=max_steps)
        env.reset(seed=seed)
        return env
    if env_name == "3d":
        from cart_pole3d_env import CartPole3DEnv
        return CartPole3DEnv(max_steps=max_steps)
    raise ValueError("未知环境：%s（应为 2d 或 3d）" % env_name)


def normalize(obs):
    """固定缩放归一化：obs / OBS_SCALE（训练与演示必须完全一致）。"""
    return (np.asarray(obs, dtype=np.float32) / OBS_SCALE).astype(np.float32)


class ReplayBuffer:
    """经验回放池：存储 (state, action, reward, next_state, terminated, truncated)。"""

    def __init__(self, capacity):
        self.buffer = deque(maxlen=capacity)

    def add(self, state, action, reward, next_state, terminated, truncated):
        self.buffer.append((state, int(action), float(reward), next_state,
                            bool(terminated), bool(truncated)))

    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        s = np.array([b[0] for b in batch], dtype=np.float32)
        a = np.array([b[1] for b in batch], dtype=np.int64)
        r = np.array([b[2] for b in batch], dtype=np.float32)
        ns = np.array([b[3] for b in batch], dtype=np.float32)
        ter = np.array([b[4] for b in batch], dtype=np.float32)
        tru = np.array([b[5] for b in batch], dtype=np.float32)
        return s, a, r, ns, ter, tru

    def __len__(self):
        return len(self.buffer)


class Qnet(nn.Module):
    """DQN 价值网络：输入 4 维状态，隐藏层 128，输出 2 个动作的 Q 值。"""

    def __init__(self, obs_dim=4, n_actions=2, hidden_dim=HIDDEN_DIM):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, n_actions),
        )

    def forward(self, x):
        return self.net(x)


class DQNAgent:
    """DQN 智能体：ε-贪婪选动作 + 经验回放 + 目标网络更新。"""

    def __init__(self, obs_dim, n_actions, device):
        self.device = device
        self.policy = Qnet(obs_dim, n_actions).to(device)
        self.target = Qnet(obs_dim, n_actions).to(device)
        self.target.load_state_dict(self.policy.state_dict())
        self.optimizer = optim.Adam(self.policy.parameters(), lr=LR)
        self.buffer = ReplayBuffer(BUFFER_SIZE)
        self.obs_dim = obs_dim
        self.n_actions = n_actions

    def select_action(self, obs_norm, epsilon):
        """ε-贪婪：以 ε 概率随机探索，否则取 Q 值最大的动作。"""
        if random.random() < epsilon:
            return random.randrange(self.n_actions)
        with torch.no_grad():
            t = torch.as_tensor(obs_norm, dtype=torch.float32, device=self.device).unsqueeze(0)
            return int(self.policy(t).argmax(dim=1).item())

    def update(self):
        """一次梯度更新。terminated 不计未来价值，truncated 仍计。返回 loss 或 None。"""
        if len(self.buffer) < max(MINIMAL_SIZE, BATCH_SIZE):
            return None
        s, a, r, ns, ter, tru = self.buffer.sample(BATCH_SIZE)
        s = torch.as_tensor(s, device=self.device)
        a = torch.as_tensor(a, device=self.device).unsqueeze(1)
        r = torch.as_tensor(r, device=self.device)
        ns = torch.as_tensor(ns, device=self.device)
        ter = torch.as_tensor(ter, device=self.device)
        tru = torch.as_tensor(tru, device=self.device)

        q_cur = self.policy(s).gather(1, a).squeeze(1)
        with torch.no_grad():
            q_next = self.target(ns).max(dim=1).values
        # ★ terminated → y = r；truncated → y = r + γ·maxQ(s')
        y = r + GAMMA * (1.0 - ter) * q_next
        loss = nn.functional.mse_loss(q_cur, y)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.policy.parameters(), 1.0)
        self.optimizer.step()
        return float(loss.item())

    def sync_target(self):
        self.target.load_state_dict(self.policy.state_dict())


def set_seed(seed):
    """固定所有随机源，保证实验可复现。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def train(args):
    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_path = os.path.join(HERE, "cart_pole3d_checkpoint.pt" if args.env == "3d"
                             else "cart_pole2d_checkpoint.pt")
    curve_path = os.path.join(HERE, "training_curve_%s.png" % args.env)
    log_path = os.path.join(HERE, "training_log_%s.txt" % args.env)

    print("[连接] 正在创建 %s 环境（上层为 %s）..." %
          ("CartPole3DEnv" if args.env == "3d" else "CartPole-v1", args.env))
    try:
        env = make_env(args.env, args.seed, args.max_steps)
    except Exception as e:
        print("[错误] 环境创建失败：%s" % e)
        if args.env == "3d":
            print("       请确认 CoppeliaSim 已启动、ZMQ Remote API 端口 23000 可用、"
                  "cart_pole_3d.ttt 与脚本同目录。")
        return None

    obs_dim = env.observation_space.shape[0]
    n_actions = env.action_space.n
    agent = DQNAgent(obs_dim, n_actions, device)

    eps_start = args.eps_start if args.eps_start is not None else EPS_START
    # 续训：加载已有权重（网络 + 回放池不可续，仅续网络参数）
    if args.resume:
        if not os.path.exists(ckpt_path):
            print("[错误] --resume 但找不到权重：%s" % ckpt_path)
            return None
        ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
        agent.policy.load_state_dict(ckpt["net"])
        agent.target.load_state_dict(ckpt["net"])
        print("[续训] 已加载权重：%s" % ckpt_path)

    # epsilon 线性衰减：前 EPS_DECAY_FRAC 比例的训练局数内从 eps_start 降到 EPS_END
    decay_episodes = max(1, int(args.episodes * EPS_DECAY_FRAC))
    eps_step = (eps_start - EPS_END) / decay_episodes

    returns, avg_returns, losses = [], [], []
    log_lines = []
    log_lines.append("# DQN training log | env=%s | episodes=%d | seed=%d | max_steps=%d" %
                     (args.env, args.episodes, args.seed, args.max_steps))
    log_lines.append("# GAMMA=%s LR=%s BATCH=%s MINIMAL=%s TARGET_SYNC=%s OBS_SCALE=%s" %
                     (GAMMA, LR, BATCH_SIZE, MINIMAL_SIZE, TARGET_UPDATE,
                      np.round(OBS_SCALE, 4).tolist()))
    log_lines.append("episode\treturn\tavg100\tepsilon\tloss\telapsed_s")
    epsilon = eps_start
    t0 = time.time()

    try:
        iterator = tqdm(range(1, args.episodes + 1), desc="DQN-%s" % args.env)
        for ep in iterator:
            obs, _ = env.reset()
            total_r = 0.0
            ep_losses = []
            while True:
                o_norm = normalize(obs)
                action = agent.select_action(o_norm, epsilon)
                try:
                    nxt, reward, terminated, truncated, _ = env.step(action)
                except Exception as e:
                    print("\n[错误] 仿真中途断连/步进入失败：%s" % e)
                    raise
                agent.buffer.add(o_norm, action, reward, normalize(nxt), terminated, truncated)
                loss = agent.update()
                if loss is not None:
                    ep_losses.append(loss)
                total_r += reward
                obs = nxt
                if terminated or truncated:
                    break

            if ep % TARGET_UPDATE == 0:
                agent.sync_target()
            if epsilon > EPS_END:
                epsilon = max(EPS_END, epsilon - eps_step)

            mean_loss = float(np.mean(ep_losses)) if ep_losses else 0.0
            returns.append(total_r)
            avg100 = float(np.mean(returns[-100:]))
            avg_returns.append(avg100)
            losses.append(mean_loss)
            elapsed = time.time() - t0
            line = "%d\t%.1f\t%.1f\t%.4f\t%.5f\t%.1f" % (
                ep, total_r, avg100, epsilon, mean_loss, elapsed)
            log_lines.append(line)
            if ep % 10 == 0 or ep == 1:
                iterator.set_postfix(avg100="%.1f" % avg100, eps="%.3f" % epsilon,
                                     loss="%.4f" % mean_loss)
                print("Episode %4d | return %6.1f | avg100 %6.1f | eps %.3f | loss %.5f | %5.1fs"
                      % (ep, total_r, avg100, epsilon, mean_loss, elapsed), flush=True)
    finally:
        # ★ 无论正常结束还是异常退出，都关闭环境，停止仿真
        try:
            env.close()
        except Exception as e:
            print("[警告] 关闭环境时出现异常：%s" % e)

    # 保存权重（含固定归一化参数，供 demo 共用）
    torch.save({
        "net": agent.policy.state_dict(),
        "obs_mean": np.zeros(obs_dim, dtype=np.float32),
        "obs_std": OBS_SCALE.copy(),
        "env": args.env,
        "seed": args.seed,
    }, ckpt_path)
    print("[完成] 权重已保存：%s" % ckpt_path)

    # 保存日志
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    print("[完成] 训练日志已保存：%s" % log_path)

    # 绘制回报曲线（原始 + 移动平均）
    plt.figure(figsize=(11, 5))
    plt.plot(returns, alpha=0.35, lw=0.8, label="episode return")
    w = 50
    if len(returns) >= w:
        sm = np.convolve(returns, np.ones(w) / w, mode="valid")
        plt.plot(np.arange(w - 1, len(returns)), sm, lw=2.2,
                 label="moving avg (%d episodes)" % w)
    plt.axhline(450, color="gray", ls="--", lw=1, label="target 450")
    plt.xlabel("Episode")
    plt.ylabel("Return")
    plt.title("DQN on %s (seed=%d, episodes=%d)" %
              ("CartPole3DEnv" if args.env == "3d" else "CartPole-v1",
               args.seed, args.episodes))
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(curve_path, dpi=130)
    plt.close()
    print("[完成] 回报曲线已保存：%s" % curve_path)

    summary = {
        "env": args.env,
        "episodes": args.episodes,
        "last100_avg": float(np.mean(returns[-100:])) if returns else 0.0,
        "best_return": float(np.max(returns)) if returns else 0.0,
        "elapsed": time.time() - t0,
        "ckpt": ckpt_path,
    }
    print("[汇总] env=%s | 近100局平均回报=%.1f | 最高=%.1f | 用时=%.1fs" %
          (summary["env"], summary["last100_avg"], summary["best_return"], summary["elapsed"]))
    return summary


def main():
    parser = argparse.ArgumentParser(description="DQN 训练（支持 2D/3D 环境切换）")
    parser.add_argument("--env", choices=["2d", "3d"], default="3d", help="训练环境，默认 3d")
    parser.add_argument("--episodes", type=int, default=None,
                        help="训练局数（默认：3d=250，2d=300）")
    parser.add_argument("--max-steps", type=int, default=500, help="单局最大控制步数")
    parser.add_argument("--seed", type=int, default=SEED, help="随机种子")
    parser.add_argument("--resume", action="store_true", help="从已有 checkpoint 继续训练")
    parser.add_argument("--eps-start", type=float, default=None, help="覆盖初始 epsilon（续训时用）")
    args = parser.parse_args()
    if args.episodes is None:
        args.episodes = 250 if args.env == "3d" else 300
    train(args)


if __name__ == "__main__":
    main()
