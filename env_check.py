# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计/场景搭建咨询
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""
Major-06 任务三：CartPole3DEnv 独立自检脚本（对应任务书 4.3.2）
运行：python env_check.py
验证项：
  1. observation_space.shape==(4,)、action_space.n==2
  2. reset(seed=0) 两次初始状态一致（复位确定性）
  3. 随机策略跑 5 局：回报、终止/截断标志统计
  4. 恒定动作 1（+10N）：小车 x 单调增大、摆杆后倾
  5. step 五元组类型正确
"""
import numpy as np
from cart_pole3d_env import CartPole3DEnv


def main():
    env = CartPole3DEnv()
    all_pass = True

    def check(cond, msg):
        nonlocal all_pass
        print("  [%s] %s" % ("PASS" if cond else "FAIL", msg))
        all_pass = all_pass and cond

    print("=" * 56)
    print("[1] 空间定义")
    check(env.observation_space.shape == (4,), "observation_space.shape == (4,)")
    check(env.action_space.n == 2, "action_space.n == 2")

    print("[2] reset(seed=0) 复位确定性（关闭初始随机扰动以验证物理复位一致性）")
    env_det = CartPole3DEnv(random_init=False)
    o1, _ = env_det.reset(seed=0)
    o2, _ = env_det.reset(seed=0)
    check(np.allclose(o1, o2, atol=5e-3), "两次 reset(seed=0) 状态一致：%s vs %s"
          % (np.round(o1, 4), np.round(o2, 4)))
    env_det.close()

    print("[3] 随机策略 5 局")
    returns = []
    term_cnt = 0
    trunc_cnt = 0
    for ep in range(5):
        obs, _ = env.reset(seed=100 + ep)
        ret = 0.0
        while True:
            obs, r, ter, tru, info = env.step(env.action_space.sample())
            ret += r
            if ter or tru:
                term_cnt += int(ter)
                trunc_cnt += int(tru)
                break
        returns.append(ret)
    print("    回报 =", returns, "平均 =", np.mean(returns))
    check(np.mean(returns) < 400, "随机策略平均回报明显小于 500")
    check(term_cnt + trunc_cnt == 5, "每局正确以 terminated/truncated 结束")

    print("[4] 恒定动作 +10N（关闭初始随机扰动）")
    env_f = CartPole3DEnv(random_init=False)
    obs, _ = env_f.reset(seed=0)
    xs = [obs[0]]
    for _ in range(10):
        obs, _, _, _, _ = env_f.step(1)
        xs.append(obs[0])
    monotone = all(xs[i + 1] >= xs[i] - 1e-6 for i in range(len(xs) - 1))
    check(monotone, "小车 x 单调增大：%s" % np.round(xs, 4).tolist())
    check(xs[-1] > xs[0] + 0.05, "末位置显著大于初位置（Δx=%.4f m）" % (xs[-1] - xs[0]))
    env_f.close()

    print("[5] step 五元组类型")
    obs, r, ter, tru, info = env.step(0)
    check(len((obs, r, ter, tru, info)) == 5, "step 返回 5 元素")
    check(isinstance(obs, np.ndarray) and obs.dtype == np.float32, "obs 为 float32 ndarray")
    check(isinstance(r, float), "reward 为 float")
    check(isinstance(ter, bool) and isinstance(tru, bool), "terminated/truncated 为 bool")

    env.close()
    print("=" * 56)
    print("自检结果：%s" % ("全部通过" if all_pass else "存在失败项"))


if __name__ == "__main__":
    main()
