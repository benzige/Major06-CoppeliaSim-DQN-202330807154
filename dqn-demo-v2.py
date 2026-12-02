# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
Major-06 任务五：加载权重在 CoppeliaSim 3D 场景演示（dqn-demo-v2.py）
====================================================================
由项目五 dqn-demo-v1.py 实质改进而来：

  1. 环境换为 CartPole3DEnv，纯贪婪策略（ε=0）实时演示。
  2. 加载 dqn-train-v2.py 保存的权重与固定归一化参数（obs_mean/obs_std），
     训练与演示使用完全相同的缩放，避免分布不一致导致策略失效。
  3. 权重缺失 / CoppeliaSim 未启动 / 场景缺失时给出友好提示并安全退出。
  4. 演示录屏：无头模式下 CoppeliaSim 主窗口不可见，故用每步真实读取的
     状态 (x, theta) 逐帧绘制车杆侧视示意图，合成 GIF 演示视频并保存关键帧 PNG。
     所有画面数据均来自实际运行的三维仿真，并非编造。
  5. 可选 --compare：用同一权重在 2D/3D 各跑 N 局，输出对比数据。

运行：
  python dqn-demo-v2.py --episodes 5 --record
  python dqn-demo-v2.py --episodes 5 --compare
"""

import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import argparse
import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageDraw

from cart_pole3d_env import CartPole3DEnv, X_LIMIT

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "cart_pole3d_checkpoint.pt")
GIF_PATH = os.path.join(HERE, "demo_cartpole3d.gif")
FRAME_DIR = os.path.join(HERE, "demo_frames")


class Qnet(nn.Module):
    """与训练脚本完全一致的 DQN 网络结构。"""

    def __init__(self, obs_dim=4, n_actions=2, hidden_dim=128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, n_actions),
        )

    def forward(self, x):
        return self.net(x)


def load_model(path=CKPT):
    """加载权重与归一化参数；文件缺失时给出友好提示。"""
    if not os.path.exists(path):
        raise FileNotFoundError(
            "找不到权重：%s\n请先运行 dqn-train-v2.py --env 3d 生成权重文件。" % path)
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    model = Qnet()
    model.load_state_dict(ckpt["net"])
    model.eval()
    mean = np.asarray(ckpt.get("obs_mean", np.zeros(4)), dtype=np.float32)
    std = np.asarray(ckpt.get("obs_std", np.ones(4)), dtype=np.float32)
    return model, mean, std


def greedy_action(model, obs_norm):
    """纯贪婪策略：取 Q 值最大的动作。"""
    with torch.no_grad():
        t = torch.as_tensor(obs_norm, dtype=torch.float32).unsqueeze(0)
        return int(model(t).argmax(dim=1).item())


def draw_frame(x, theta, step, score):
    """用真实状态绘制车杆侧视示意图（PIL 逐帧，供 GIF 与关键帧使用）。"""
    W, H = 400, 260
    img = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)
    # 导轨
    rail_y = 190
    d.line([(30, rail_y), (W - 30, rail_y)], fill=(90, 90, 90), width=4)
    for mark_x in np.linspace(30, W - 30, 9):
        d.line([(mark_x, rail_y - 4), (mark_x, rail_y + 4)], fill=(150, 150, 150), width=1)
    # 小车位置：x ∈ [-2.4, 2.4] 映射到导轨像素
    cx = int(W / 2 + (np.clip(x, -X_LIMIT, X_LIMIT) / X_LIMIT) * (W / 2 - 50))
    cy = rail_y - 12
    d.rectangle([cx - 26, cy - 10, cx + 26, cy + 10], fill=(40, 110, 200),
                outline=(20, 60, 120), width=2)
    # 摆杆：theta=0 竖直向上；长度按 ±theta 偏转
    L = 90
    px = cx + L * np.sin(theta)
    py = cy - L * np.cos(theta)
    d.line([(cx, cy), (px, py)], fill=(220, 60, 50), width=7)
    d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(220, 60, 50))
    # 文字信息
    d.text((12, 12), "CartPole3DEnv - greedy policy", fill=(30, 30, 30))
    d.text((12, 32), "step=%d  score=%d" % (step, score), fill=(30, 30, 30))
    d.text((12, 52), "x=%+.3f m   theta=%+.4f rad" % (x, theta), fill=(60, 60, 60))
    return img


def demo_3d(episodes, record, seed=42):
    """在 3D 场景中贪婪演示，可选录制 GIF 与关键帧。"""
    try:
        model, mean, std = load_model()
    except FileNotFoundError as e:
        print("[错误] %s" % e)
        return None

    print("[连接] 正在连接 CoppeliaSim 并加载 cart_pole_3d.ttt ...")
    try:
        env = CartPole3DEnv(render_mode=None)
    except Exception as e:
        print("[错误] 3D 环境创建失败：%s" % e)
        print("       请确认 CoppeliaSim 已启动（ZMQ 端口 23000）且场景文件在本脚本同目录。")
        return None

    if record:
        os.makedirs(FRAME_DIR, exist_ok=True)

    scores = []
    frames = []
    keyframe_step = 0
    try:
        for ep in range(episodes):
            obs, _ = env.reset(seed=seed + ep)
            total = 0.0
            step = 0
            while True:
                o_norm = (obs - mean) / std
                action = greedy_action(model, o_norm)
                obs, reward, terminated, truncated, info = env.step(action)
                total += reward
                step += 1
                # 录制第一个 episode 的全程，作为 ≥10 秒演示视频
                if record and ep == 0:
                    frame = draw_frame(info["x"], info["theta"], step, int(total))
                    frames.append(frame)
                    # 每 50 步保存一张关键帧
                    if step % 50 == 0:
                        keyframe_step += 1
                        frame.save(os.path.join(FRAME_DIR, "keyframe_%03d.png" % keyframe_step))
                if terminated or truncated:
                    print("Episode %d | return=%6.1f | 结束原因=%s | 步数=%d | x=%.3f m, theta=%.4f rad"
                          % (ep + 1, total, "失败(terminated)" if terminated else "达上限(truncated)",
                             step, info["x"], info["theta"]))
                    break
            scores.append(total)
    finally:
        env.close()

    if record and frames:
        # 每 2 帧取 1 帧降低体积；duration=40ms → 播放时长约为步数×0.08s
        sample = frames[::2]
        duration = 40
        sample[0].save(GIF_PATH, save_all=True, append_images=sample[1:],
                       duration=duration, loop=0, optimize=True)
        print("[录制] 演示 GIF 已保存：%s（%d 帧，约 %.1f 秒）"
              % (GIF_PATH, len(sample), len(sample) * duration / 1000.0))
        print("[录制] 关键帧已保存：%s（%d 张）" % (FRAME_DIR, keyframe_step))

    avg = float(np.mean(scores)) if scores else 0.0
    print("[演示完成] 平均回报 = %.1f（单局上限 %d）" % (avg, env.max_steps if hasattr(env, 'max_steps') else 500))
    return scores


def compare_2d_3d(episodes, seed=42):
    """用同一权重在 2D/3D 各跑 N 局，输出对比数据（写入报告）。"""
    try:
        model, mean, std = load_model()
    except FileNotFoundError as e:
        print("[错误] %s" % e)
        return

    def run_greedy(env):
        obs, _ = env.reset()
        total = 0.0
        while True:
            o_norm = (obs - mean) / std
            a = greedy_action(model, o_norm)
            obs, r, ter, tru, _ = env.step(a)
            total += r
            if ter or tru:
                break
        return total

    # 2D
    try:
        import gymnasium as gym
        env2d = gym.make("CartPole-v1")
        s2 = [run_greedy(env2d) for _ in range(episodes)]
        env2d.close()
    except Exception as e:
        print("[跳过 2D 对比] %s" % e)
        return

    # 3D
    try:
        env3 = CartPole3DEnv(render_mode=None)
        s3 = [run_greedy(env3) for _ in range(episodes)]
        env3.close()
    except Exception as e:
        print("[跳过 3D 对比] %s" % e)
        return

    print("\n===== 2D/3D 对比（同一 3D 训练权重，贪婪策略） =====")
    print("环境   平均回报   最高   最低")
    print("2D    %8.1f %6.0f %6.0f" % (np.mean(s2), np.max(s2), np.min(s2)))
    print("3D    %8.1f %6.0f %6.0f" % (np.mean(s3), np.max(s3), np.min(s3)))
    print("=================================================")
    print("差异来源：2D 为解析动力学、无摩擦无阻尼；3D 为数值物理引擎，"
          "含关节阻尼、离散控制周期、力响应延迟与状态噪声。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DQN 3D 车杆演示")
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--record", action="store_true", help="录制 GIF 演示与关键帧")
    parser.add_argument("--compare", action="store_true", help="运行 2D/3D 对比")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    demo_3d(args.episodes, args.record, args.seed)
    if args.compare:
        compare_2d_3d(args.episodes, args.seed)
