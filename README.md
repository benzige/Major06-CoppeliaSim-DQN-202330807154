# Major-06 项目交付说明

阶段性项目六：基于 CoppeliaSim 的三维车杆场景搭建与 DQN 智能控制迁移。

> **提交提示**：作业上传题仅限 PDF（≤10 MB）。请提交 `202330807154_陈本深_项目报告.pdf`
> （学号：202330807154，姓名：陈本深，已同步填写至报告首页）。
> 该 PDF 已包含完整报告、全部截图与曲线、以及**附录 A 五个核心源文件全文**。
> `cart_pole_3d.ttt`、`.pt` 权重、演示 GIF 等二进制文件随本目录一并提供。

## 运行环境（实测）

- Windows 11；CoppeliaSim Edu 4.7.0 rev4（物理引擎 Bullet 2.78，dt = 5.0 ms）
- Conda 环境 `ros_env`：Python 3.12.16 / torch 2.14.1+cu126 / numpy 2.5.4 /
  gymnasium 1.4.0 / matplotlib 3.11.2 / tqdm 4.70.1 /
  coppeliasim-zmqremoteapi-client 2.0.4

## 核心交付文件

| 文件 | 用途 |
|------|------|
| `cart_pole_3d.ttt` | 自建三维车杆场景（地面/导轨/棱柱关节/小车/旋转关节/摆杆） |
| `cart_pole3d_env.py` | Gymnasium 接口封装 `CartPole3DEnv` |
| `env_check.py` | 环境与接口自检（5 组检查，全部通过） |
| `dqn-train-v2.py` | DQN 训练，`--env 2d/3d` 切换，支持 `--resume` 续训 |
| `dqn-demo-v2.py` | 贪婪策略演示、GIF/关键帧录制、2D/3D 迁移对比 |
| `build_scene.py` | 场景自动搭建（复现用） |
| `capture_window.py` | GUI 模式真实场景截图（生成 `scene_gui_*.png`） |
| `plot_compare.py` / `md2pdf.py` | 2D/3D 对比曲线 / 报告 PDF 生成 |
| `cart_pole3d_checkpoint.pt` | 3D 训练权重（含固定归一化参数 `obs_std`） |
| `cart_pole2d_checkpoint.pt` | 2D 对照训练权重 |
| `实验报告.pdf` / `202330807154_陈本深_项目报告.pdf` | 32 页完整报告（含截图、曲线、源码附录） |

## 运行记录

| 文件 | 内容 |
|------|------|
| `env_check_output.txt` | 环境自检逐项输出 |
| `training_log_3d.txt` / `training_log_2d.txt` | 逐回合训练日志 |
| `training_curve_3d.png` / `training_curve_2d.png` | 回报曲线（原始 + 移动平均） |
| `comparison_2d_3d_curve.png` | 2D/3D 同图对比曲线 |
| `demo_cartpole3d.gif` / `demo_frames/` | 10 秒演示 GIF + 10 张关键帧 |
| `scene_gui_view.png` / `scene_gui_force.png` | 真实 CoppeliaSim 场景截图 / +10 N 自检截图 |

`diagnostics/` 内存放排查过程中的一次性探针脚本与调参记录，非交付物，可忽略。

## 运行结果摘要（均为实际运行）

- `env_check.py`：5 组自检全部通过；随机策略 5 局平均回报 33.8，恒定 +10 N 时 Δx = 0.1864 m。
- 3D 训练：首轮 400 局（近 100 局平均 263.9）+ 续训 300 局（近 100 局平均 288.3）。
- 纯贪婪演示：连续 5 局满 500 步，平均回报 500（训练期 avg100 受 ε 探索拖累，见报告 5.3 节）。
- 迁移实验：3D 权重直接用于 2D 环境平均回报仅 23，印证 sim2sim gap。
- 场景物理偏差（如实披露，见报告 3.4 节）：棱柱关节默认限位 `[-0.5, 1.0] m`，
  Bullet 默认关节阻尼使摆杆受扰后衰减回正，与解析倒立摆存在差异。

## 运行顺序

```bash
# 前置：启动 CoppeliaSim（GUI 模式，ZMQ 端口 23000 默认开启）
python build_scene.py                       # 1. 搭建场景 → cart_pole_3d.ttt
python env_check.py                         # 2. 环境自检
python dqn-train-v2.py --env 3d --episodes 400   # 3. 训练（无头模式可加速）
python dqn-train-v2.py --env 3d --episodes 300 --resume --eps-start 0.10  # 可选续训
python dqn-demo-v2.py --episodes 5 --record      # 4. 演示 + 录制
python dqn-demo-v2.py --episodes 5 --compare     # 5. 2D/3D 迁移对比
python capture_window.py                   # 6. GUI 模式场景截图
python plot_compare.py && python md2pdf.py # 7. 生成曲线与报告 PDF
```

**注意**：CoppeliaSim 4.7 对中文路径支持有缺陷，`saveScene` / `loadScene` 会静默失败，
本项目所有场景读写均通过 ASCII 临时路径中转（详见报告"问题与解决"第 1 条）。
