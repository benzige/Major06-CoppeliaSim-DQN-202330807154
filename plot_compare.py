# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：代码调试/逻辑梳理
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""把 2D/3D 训练日志的回报曲线绘制在同一张图，附移动平均，供报告对比分析。"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "comparison_2d_3d_curve.png")


def load_log(env):
    path = os.path.join(HERE, "training_log_%s.txt" % env)
    eps, rets = [], []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.strip().startswith("episode"):
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                eps.append(int(parts[0]))
                rets.append(float(parts[1]))
    return np.array(eps), np.array(rets)


def moving_avg(x, w=50):
    if len(x) < w:
        return np.arange(len(x)), x
    sm = np.convolve(x, np.ones(w) / w, mode="valid")
    return np.arange(w - 1, len(x)), sm


def main():
    plt.figure(figsize=(12, 6))
    colors = {"2d": "#1f77b4", "3d": "#d62728"}
    for env in ("2d", "3d"):
        try:
            eps, rets = load_log(env)
        except FileNotFoundError:
            print("[跳过] 缺少 training_log_%s.txt" % env)
            continue
        plt.plot(eps, rets, alpha=0.25, lw=0.8, color=colors[env])
        me, mv = moving_avg(rets, 50)
        plt.plot(eps[me], mv, lw=2.2, color=colors[env],
                 label="%s (50-ep MA, final=%.1f)" % (env.upper(), mv[-1]))
    plt.axhline(450, color="gray", ls="--", lw=1, label="达标线 450")
    plt.xlabel("Episode")
    plt.ylabel("Return (每步 +1)")
    plt.title("DQN 训练对比：CartPole-v1 (2D) vs CartPole3DEnv (3D)")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT, dpi=140)
    plt.close()
    print("[完成] 对比曲线已保存：%s" % OUT)


if __name__ == "__main__":
    main()
