# -*- coding: utf-8 -*-
"""快速评估：加载 cart_pole2d_checkpoint.pt，纯贪婪跑 20 局看真实水平。"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import numpy as np
import torch
import gymnasium as gym
import torch.nn as nn

class Qnet(nn.Module):
    def __init__(self, obs_dim=4, n_actions=2, hidden_dim=128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, n_actions))
    def forward(self, x):
        return self.net(x)

ckpt = torch.load("cart_pole2d_checkpoint.pt", map_location="cpu", weights_only=False)
model = Qnet(); model.load_state_dict(ckpt["net"]); model.eval()
mean = np.asarray(ckpt["obs_mean"], dtype=np.float32)
std = np.asarray(ckpt["obs_std"], dtype=np.float32)

env = gym.make("CartPole-v1")
scores = []
for ep in range(20):
    obs, _ = env.reset()
    total = 0
    while True:
        o = (obs - mean) / std
        with torch.no_grad():
            a = int(model(torch.tensor(o, dtype=torch.float32).unsqueeze(0)).argmax().item())
        obs, r, ter, tru, _ = env.step(a)
        total += r
        if ter or tru:
            break
    scores.append(total)
env.close()
print("2D 贪婪 20 局:", scores)
print("平均=%.1f 最高=%d 最低=%d" % (np.mean(scores), np.max(scores), np.min(scores)))
