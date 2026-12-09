# sim_tutorial：PMSM FOC 逐步仿真工程

这是配套教程 [Python电机控制仿真实战教程](../notes/Python电机控制仿真实战教程.md)
的可运行工程。目标不是做完整产品，而是让你按步骤跑通：

```text
RL 电路
  → Clarke/Park + SVPWM
  → PMSM 开环
  → 有感 FOC 双闭环
  → SMO + PLL 无感观测
  → 参数扫描
```

## 1. 快速开始

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial

py -3.12 -m venv .venv

# 如果 Activate.ps1 报“禁止运行脚本”，先执行一次（不需要管理员）：
# Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e ".[dev]"

python -m pytest -q
python scripts/step01_rl.py
python scripts/step02_transforms.py
python scripts/step03_open_loop.py
python scripts/step04_sensored.py
python scripts/step05_sensorless.py
python scripts/step06_sweep.py
```

每一步的详细操作、预期结果和排错方法，见：

- [Python电机控制仿真_逐步骤操作手册](../notes/Python电机控制仿真_逐步骤操作手册.md)
- [Python电机控制仿真_从零搭建与离线开发参考](../notes/Python电机控制仿真_从零搭建与离线开发参考.md)
- [Python语法与编程方法_面向电机控制仿真](../notes/Python语法与编程方法_面向电机控制仿真.md)
- [Python电机控制仿真实战教程](../notes/Python电机控制仿真实战教程.md)

## 2. 日常使用（装好一次之后）

同一个工程、同一个 `.venv` 不需要每次重新安装依赖。以后只需要：

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python scripts/step04_sensored.py
```

只有下面这些情况才需要重新安装：

- 新建了一个**新的虚拟环境**（新工程/新电脑/删除了 `.venv`）；
- `pyproject.toml` 里新增/升级了依赖；
- 从别的机器克隆工程（`.venv` 不应该提交到 Git）。

如果只是新增/修改 `src/mcsim` 里的代码，因为安装时用了 `-e`（editable），**不需要重新安装**，直接运行即可。

## 3. 文件说明

| 路径 | 作用 |
|---|---|
| `src/mcsim/params.py` | 电机/逆变器/仿真参数 |
| `src/mcsim/transforms.py` | Clarke/Park 变换 |
| `src/mcsim/svpwm.py` | SVPWM + 平均逆变器 |
| `src/mcsim/pmsm.py` | SPMSM αβ 模型 + RK4 |
| `src/mcsim/pi.py` | 离散 PI + 抗饱和 |
| `src/mcsim/observers.py` | SMO + PLL |
| `src/mcsim/foc.py` | 有感/无感 FOC 主循环 |
| `src/mcsim/plots.py` | 波形保存 |
| `scripts/step0*.py` | 每一步的运行入口 |
| `tests/` | 变换、SVPWM、电机、闭环、观测器测试 |

## 4. 注意

- 代码中的参数是**教学示例**，不是你的真实电机参数。
- 本工程只做正转、SPMSM、平均逆变器；IPMSM、反转、死区、开关级、HFI/EKF 是后续扩展。
- 修改参数前先看 `notes/Python电机控制仿真_逐步骤操作手册.md` 的“参数替换”一节。

## 5. 常见问题

### `Activate.ps1` 被禁止运行

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

如公司策略锁死，直接用 `.\.venv\Scripts\python.exe ...`，不需要激活。

### `pytest` 无法识别

说明依赖还没装进当前 `.venv`：

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
```

### `ModuleNotFoundError: mcsim`

确认当前目录是 `sim_tutorial`，并执行过 `python -m pip install -e ".[dev]"`。

更多环境、离线安装和排错见：
[Python电机控制仿真_从零搭建与离线开发参考](../notes/Python电机控制仿真_从零搭建与离线开发参考.md)。
