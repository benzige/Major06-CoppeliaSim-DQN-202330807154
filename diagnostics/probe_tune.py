# -*- coding: utf-8 -*-
"""2D DQN 超参数快测：找出能让 CartPole 收敛到 450+ 的配置，供 v2 训练脚本采用。
不占用 CoppeliaSim。可并行跑多组配置。"""
import os, sys, random, argparse
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import numpy as np
import torch, torch.nn as nn, torch.optim as optim
import gymnasium as gym
from collections import deque

class Qnet(nn.Module):
    def __init__(self, hidden=128):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(4,hidden), nn.ReLU(), nn.Linear(hidden,hidden), nn.ReLU(), nn.Linear(hidden,2))
    def forward(self,x): return self.net(x)

def run(cfg):
    seed, gamma, lr, eps_mode, eps_val, decay, both_done, hidden, n_ep = cfg
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    env = gym.make("CartPole-v1")
    pol, tgt = Qnet(hidden), Qnet(hidden); tgt.load_state_dict(pol.state_dict())
    opt = optim.Adam(pol.parameters(), lr=lr)
    buf = deque(maxlen=10000)
    eps = 1.0
    rets=[]
    for ep in range(1, n_ep + 1):
        obs,_ = env.reset()
        tot=0
        while True:
            if random.random() < eps: a = random.randrange(2)
            else:
                with torch.no_grad(): a = int(pol(torch.tensor(obs,dtype=torch.float32).unsqueeze(0)).argmax())
            nxt,r,ter,tru,_ = env.step(a)
            done = ter or tru
            buf.append((obs,a,r,nxt,ter,tru,done))
            tot+=r; obs=nxt
            if done: break
        # update
        if len(buf)>=500:
            b=random.sample(buf,64)
            s=torch.tensor([x[0] for x in b],dtype=torch.float32)
            a=torch.tensor([x[1] for x in b]).unsqueeze(1)
            r=torch.tensor([x[2] for x in b],dtype=torch.float32)
            ns=torch.tensor([x[3] for x in b],dtype=torch.float32)
            ter=torch.tensor([x[4] for x in b],dtype=torch.float32)
            tru=torch.tensor([x[5] for x in b],dtype=torch.float32)
            q=pol(s).gather(1,a).squeeze(1)
            with torch.no_grad(): nq=tgt(ns).max(1).values
            if both_done:
                mask = 1.0 - (ter*0 + tru*0 + torch.tensor([x[6] for x in b],dtype=torch.float32))
            else:
                mask = 1.0 - ter
            y=r+gamma*mask*nq
            loss=nn.functional.mse_loss(q,y)
            opt.zero_grad(); loss.backward(); opt.step()
        if ep%10==0: tgt.load_state_dict(pol.state_dict())
        if eps_mode=='exp': eps=max(eps_val, eps*decay)
        elif eps_mode=='linear': eps=max(eps_val, 1.0-(1.0-eps_val)*min(1.0,ep/(n_ep*0.6)))
        else: eps=eps_val
        rets.append(tot)
        if ep%100==0: print("  ep=%d avg100=%.1f eps=%.3f"%(ep,np.mean(rets[-100:]),eps),flush=True)
    # 贪婪评估
    sc=[]
    for _ in range(20):
        o,_=env.reset(); t=0
        while True:
            with torch.no_grad(): a=int(pol(torch.tensor(o,dtype=torch.float32).unsqueeze(0)).argmax())
            o,r,ter,tru,_=env.step(a); t+=r
            if ter or tru: break
        sc.append(t)
    env.close()
    print("CONFIG",cfg,"=> greedy avg=%.1f max=%d last100=%.1f"%(np.mean(sc),np.max(sc),np.mean(rets[-100:])),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--gamma",type=float,default=0.98)
    p.add_argument("--lr",type=float,default=1e-3)
    p.add_argument("--eps-mode",default="exp",choices=["exp","linear","fixed"])
    p.add_argument("--eps-val",type=float,default=0.01)
    p.add_argument("--decay",type=float,default=0.995)
    p.add_argument("--both-done",action="store_true")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--hidden",type=int,default=128)
    p.add_argument("--episodes",type=int,default=500)
    a=p.parse_args()
    run((a.seed,a.gamma,a.lr,a.eps_mode,a.eps_val,a.decay,a.both_done,a.hidden,a.episodes))
