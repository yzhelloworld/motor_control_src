# 在 Windows + VS Code + Python 中搭建 PMSM/BLDC FOC 仿真与算法验证平台

> **文档性质**：方案分析与实施路线（阶段 0，先确定架构，不写正式仿真代码）
>
> **状态**：方案分析完成，待进入 `sim/` 工程实现
>
> **配套实战教程**：[从零实现 PMSM FOC 仿真：写给 C 程序员的 Python 实战教程](Python电机控制仿真实战教程.md)
>
> **逐步骤操作手册**：[Python电机控制仿真_逐步骤操作手册](Python电机控制仿真_逐步骤操作手册.md)
>
> **离线开发参考**：[Python电机控制仿真_从零搭建与离线开发参考](Python电机控制仿真_从零搭建与离线开发参考.md)
>
> **Python 语法**：[Python语法与编程方法_面向电机控制仿真](Python语法与编程方法_面向电机控制仿真.md)
>
> **可运行工程**：[sim_tutorial](../sim_tutorial/README.md)
>
> **更新**：2026-12-06
>
> **目标**：不依赖 MATLAB/Simulink 图形化建模，在 Windows 上用 VS Code + Python 建立一套可版本控制、可批量运行、可自动回归的电机控制仿真平台，覆盖：
>
> - PMSM / BLDC 的 FOC 双闭环控制
> - SVPWM、采样、延迟、限幅、抗积分饱和等数字实现细节
> - 有传感器与无传感器控制
> - Luenberger、SMO + PLL、EKF、HFI 等观测器
> - 控制参数整定、鲁棒性测试、故障场景与报告输出
>
> **结论先行**：可行。Python 很适合做“算法级 + 系统级”的电机控制仿真与验证，能复刻 Simulink 的大部分**离线算法验证**工作流；但它不是 Simulink 的图形化替代品，也不等同于实时 HIL 或量产代码生成工具。推荐采用“**Python 负责建模、调度、测试和报告，控制算法保持可移植，关键工况再与 Simulink/实测对照**”的路线。

---

## 0. 结论摘要

| 问题 | 结论 |
|---|---|
| 能否不用 Simulink，只用 Python 做 FOC 仿真？ | 可以。PMSM/BLDC 的电磁、机械、逆变器、控制器和观测器都可以用 Python 建模。 |
| 能否达到“类似 Simulink”的效果？ | 能复刻**分层模型、信号记录、Scope 曲线、参数扫描、测试台架、批处理报告**；不需要复刻方块图编辑器。 |
| 适不适合无感观测器验证？ | 很适合。观测器最需要的是可重复的电压/电流/角度数据和自动化误差统计，Python 比手工拖 Scope 更适合。 |
| 能否直接生成单片机代码？ | 不建议把 Python 仿真代码直接当固件。应把控制/观测算法写成可移植的纯函数，再用 C 移植和“同输入对比”保证一致性。 |
| 最大风险是什么？ | 不是“能不能算”，而是**模型约定不统一、采样/延迟没建模、观测器验证作弊、数值积分不稳定、仿真速度不够**。 |
| 推荐的第一条闭环路线 | **SPMSM → 平均电压逆变器 → 离散电流环/速度环 → SMO + PLL → 无感闭环 → 鲁棒性与 Simulink 对照**。 |

**推荐策略：先把“可验证的最小闭环”做对，再扩展 BLDC、HFI、EKF、开关级逆变器和代码生成。**

---

## 1. 需求拆解与边界

### 1.1 需要覆盖的能力

| 能力 | 具体要求 | 优先级 |
|---|---|---|
| 电机本体模型 | PMSM（SPMSM/IPMSM）、BLDC；dq 与 αβ 两种视角 | P0 |
| 功率级模型 | 平均电压逆变器、SVPWM、母线电压、限幅；后期开关级、死区 | P0/P2 |
| 控制算法 | 电流环、速度环、解耦前馈、限幅、抗积分饱和、状态机 | P0 |
| 数字实现 | 固定采样周期、PWM 更新延迟、ADC 采样、量化/噪声 | P0 |
| 有感控制 | 编码器/Hall 角度与速度测量 | P1 |
| 无感控制 | Luenberger、SMO + PLL；后期 EKF、HFI、I/f 启动 | P0/P1 |
| 验证 | 阶跃、负载扰动、正反转、低速、参数失配、噪声、母线跌落 | P0 |
| 自动化 | pytest 回归、批量扫描、指标判定、曲线和报告 | P0 |
| 代码落地 | 控制/观测算法可移植到 C，Python 与 C 同输入对比 | P1/P2 |
| 图形界面 | 非必需；Jupyter/HTML 报告/可选 Streamlit 即可 | P2 |

### 1.2 明确不把以下内容作为第一阶段目标

- 不做“Python 版 Simulink”方块图编辑器。
- 不追求开关器件级电磁暂态、EMI、热场、FEA 的完整耦合。
- 不在第一阶段做实时 HIL；实时性后期用 C/C++ 或 HIL 平台解决。
- 不把 Python 直接当作量产 MCU 的代码生成器。
- 不追求一开始就覆盖所有观测器；先把一种观测器验证链跑通。

### 1.3 与 Simulink 工作流的对应关系

| Simulink 中的做法 | Python 中的替代 |
|---|---|
| 方块图/子系统 | Python 模块、类、纯函数组合 |
| Scope / To Workspace | HDF5/Parquet/CSV 记录 + Matplotlib/Plotly 出图 |
| Model Workspace / Data Dictionary | dataclass + YAML/TOML 配置，带单位和范围校验 |
| Solver 配置 | 固定步长调度器 + RK4/精确 ZOH/变步长参考解 |
| Test Harness | pytest 场景夹具 + 指标断言 |
| Parameter Sweep / Monte Carlo | CLI + joblib/multiprocessing + 配置组合 |
| Simulink Test / Coverage | pytest + pytest-cov + 场景覆盖矩阵 |
| Scope 截图/报告 | 自动保存 PNG/SVG + Markdown/HTML 报告 |
| Embedded Coder | 手工 C 移植或 C++ 核心 + pybind11；用同一组输入做等价测试 |
| Simulink Real-Time / HIL | 后期 C/C++、dSPACE/Speedgoat/自研 HIL，不由 Python 单独承担 |

> **关键认识**：Simulink 的真正价值不只是“图形”，而是**分层模型、信号语义、求解器、测试与代码生成**。Python 方案要把这些能力用代码和工程规范补上，而不是只画几条曲线。

---

## 2. 技术路线选择

### 2.1 三种可行路线

| 路线 | 组成 | 优点 | 缺点 | 适用阶段 |
|---|---|---|---|---|
| A. 纯 Python | NumPy/SciPy + Matplotlib + pytest | 上手快、迭代快、生态好、易做数据分析 | 大规模开关级仿真慢；无原生实时性 | 算法验证、教学、前期研发 |
| B. Python 调度 + C/C++ 核心 | Python 做配置/场景/分析，C++ 做求解器和算法 | 速度快、便于移植固件 | 开发和调试成本高 | 大量 Monte Carlo、开关级、HIL 前 |
| C. Python + Simulink 混合 | Simulink 作“黄金参考”，Python 做批量验证；FMU/MATLAB Engine 互调 | 兼顾现有模型与自动化 | 依赖 MATLAB 许可证，接口有成本 | 已有可信 Simulink 模型时 |

**建议**：

1. 第一阶段走 **A**，但接口按 B 设计：控制与观测算法不依赖绘图、文件系统或全局变量。
2. 保留 `mc_module/mc_foc.slx` 作为参考模型；同一工况下导出 CSV，与 Python 结果对比。
3. 当单次仿真成为瓶颈时，只把热点（电磁积分、开关级逆变器、Monte Carlo）下沉到 Numba/C++，不重写整个平台。

### 2.2 为什么不建议自己造“方块图引擎”

一个真正的方块图工具需要处理：

- 采样时间继承与多速率调度
- 代数环检测与求解
- 信号维度/数据类型传播
- 子系统、库、掩码、变体
- 图形编辑、撤销、序列化

这些成本远高于电机控制算法本身。**用“函数/类 + 显式数据流 + 统一调度器”即可获得 90% 的可维护性**，同时代码更适合 Git diff、单元测试和代码审查。

### 2.3 可参考的现成 Python 工具

不必从零造所有轮子，但也不要把某个框架当成“唯一真相”：

| 工具 | 用途 | 建议 |
|---|---|---|
| [`motulator`](https://github.com/Aalto-Electric-Drives/motulator) | 电机驱动系统级仿真：连续时间 plant + 离散控制、PMSM/IM、无感观测器、信号注入 | **强烈建议阅读/对照**，可用来交叉验证自己的 plant 和观测器；它的控制结构和时序不一定与目标固件一致，不要直接照搬 |
| `python-control` | 传递函数、状态空间、Bode、根轨迹、离散化 | 用于电流环/速度环的频域设计和稳定性检查 |
| `scipy.signal` | 滤波器设计与频响 | 用于 LPF/BPF/Notch、PLL 前置滤波 |
| `casadi` | 非线性优化、自动微分、EKF/MPC | 用于 EKF 雅可比和优化型控制器，不是第一版必需 |
| `fmpy` | FMU 联合仿真 | 只在需要和 Simulink/Modelica 对接时使用 |

> `motulator` 的价值在于“看一个成熟的 Python 电机仿真工程如何分层”，而不是替你完成目标电机的参数、时序和代码移植。**先读懂它的模型假设，再决定借用哪一部分。**

---

## 3. Windows + VS Code + Python 环境

### 3.1 版本与工具

| 项目 | 建议 |
|---|---|
| 操作系统 | Windows 10/11 64 位 |
| Python | **3.12.x**（轮子兼容性好；不建议一上来用最新预览版） |
| 包管理 | **uv**（快、锁文件稳定）；不习惯可用 `venv + pip` |
| 编辑器 | VS Code + Python + Pylance + Jupyter + Ruff |
| 终端 | PowerShell 7 |
| 版本控制 | Git；仿真配置、代码、测试入库，结果数据按需入库 |
| 可选 | MATLAB Engine for Python（仅当需要与 Simulink 联调） |

### 3.2 初始化命令（PowerShell）

先安装 Python 3.12（python.org 安装包，勾选 “Add python.exe to PATH”）。以下命令在激活虚拟环境后执行；若 `python` 没有指向 3.12，用 `py -3.12` 代替。

```powershell
# 如首次使用 PowerShell 脚本，按需设置当前用户策略
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 安装 uv（已安装可跳过）；也可用 pipx install uv；安装后重开终端
winget install --id=astral-sh.uv -e

cd D:\yzhelloworld_github\motor_control_src
mkdir sim
cd sim

# 方案 1：uv（推荐）
uv init --bare --python 3.12
uv venv --python 3.12
.\.venv\Scripts\Activate.ps1
uv add numpy scipy matplotlib pandas pyyaml h5py control sympy
uv add --dev pytest pytest-cov hypothesis ruff jupyterlab
```

如果不用 uv：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install numpy scipy matplotlib pandas pyyaml h5py pytest pytest-cov hypothesis ruff control sympy jupyterlab
```

VS Code 中选择解释器：

1. `Ctrl+Shift+P`
2. `Python: Select Interpreter`
3. 选择 `sim\.venv\Scripts\python.exe`

### 3.3 依赖的职责

| 包 | 用途 | 是否必需 |
|---|---|---|
| `numpy` | 数组、矩阵、数值运算 | 必需 |
| `scipy` | 积分、信号处理、线性系统、优化 | 必需 |
| `matplotlib` | 曲线、Bode、相图、报告图 | 必需 |
| `pandas` | 信号表、指标统计、CSV | 必需 |
| `pyyaml` | 参数文件 | 必需 |
| `h5py` | 大批量信号记录 | 推荐 |
| `pytest` / `pytest-cov` | 单元与回归测试 | 必需 |
| `hypothesis` | 属性测试（变换、角度归一化等） | 推荐 |
| `control` | 传递函数、Bode、根轨迹、离散化 | 推荐 |
| `sympy` | 公式推导、雅可比、代码生成辅助 | 推荐 |
| `ruff` | 格式与静态检查 | 推荐 |
| `numba` | 加速热点循环 | 按需 |
| `casadi` | 非线性优化、EKF/MPC 自动微分 | 按需 |
| `motulator` | 成熟电机驱动仿真框架，作对照/参考 | 按需 |
| `fmpy` | FMU 联合仿真 | 按需 |
| `streamlit` / `plotly` | 可选交互面板 | 按需 |

> 不要一开始引入十几个框架。**NumPy + SciPy + Matplotlib + pytest 已经足够搭出第一版。**

### 3.4 推荐 `pyproject.toml`

```toml
[project]
name = "mcsim"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "numpy",
  "scipy",
  "matplotlib",
  "pandas",
  "pyyaml",
  "h5py",
  "control",
  "sympy",
]

[project.optional-dependencies]
fast = ["numba"]
gui = ["streamlit", "plotly"]

[dependency-groups]
dev = ["pytest", "pytest-cov", "hypothesis", "ruff", "jupyterlab"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra"
markers = [
  "unit: fast unit tests",
  "sim: closed-loop simulation tests",
  "slow: long-running robustness tests",
]

[tool.ruff]
line-length = 100
target-version = "py312"
```

### 3.5 VS Code 建议设置

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}\\sim\\.venv\\Scripts\\python.exe",
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": ["sim/tests"],
  "editor.formatOnSave": true,
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff"
  },
  "files.encoding": "utf8",
  "files.eol": "\n"
}
```

### 3.6 Windows 下容易踩的坑

- **路径中有空格/中文**：Python 本身没问题，但某些 C 扩展、MATLAB Engine、HIL 工具可能出问题；工程路径尽量短。
- **OneDrive 同步**：不要放在 OneDrive 实时同步目录，`.venv` 和结果文件会造成大量同步。
- **长路径**：开启 Windows 长路径支持，或把工程放在 `D:\` 根目录附近。
- **PowerShell 执行策略**：`Activate.ps1` 被拦截时，按上面的策略命令处理，不要直接改系统级策略。
- **控制台编码**：统一 UTF-8；日志和 CSV 不要混用 GBK。
- **多进程**：Windows 使用 `spawn`，`if __name__ == "__main__":` 保护必须写；大批量扫描优先用 `joblib`。
- **杀毒软件**：`.venv`、`results` 可加入排除项，避免大量小文件扫描拖慢测试。

---

## 4. 总体仿真架构

### 4.1 分层数据流

```mermaid
flowchart LR
    SC["场景/配置<br/>Scenario + YAML"] --> SCH["主调度器<br/>固定步长 + 多速率"]
    SCH --> CTRL["控制器<br/>速度环 / 电流环 / 状态机"]
    CTRL --> OBS["观测器<br/>Luenberger / SMO+PLL / EKF / HFI"]
    CTRL --> PWM["SVPWM / PWM<br/>占空比 + 饱和"]
    PWM --> INV["逆变器<br/>平均模型 / 开关模型"]
    INV --> MOT["电机<br/>PMSM / BLDC + 负载"]
    MOT --> SEN["传感器<br/>ADC / 编码器 / Hall"]
    SEN --> CTRL
    MOT --> LOG["信号记录"]
    CTRL --> LOG
    LOG --> ANA["指标计算 / 出图 / 报告"]
```

### 4.2 多速率时间基准

| 环节 | 典型频率 | 说明 |
|---|---:|---|
| 开关级电磁暂态 | 0.1～1 µs 步长 | 只有 L3 开关模型需要 |
| 平均模型电磁积分 | 1～10 µs 子步 | 或直接用精确 ZOH 按控制周期更新 |
| 电流环 / 观测器 | 10～20 kHz（50～100 µs） | 与 PWM 周期同步 |
| 速度环 | 0.5～2 kHz（0.5～2 ms） | 通常为电流环的 1/10～1/20 |
| 机械/负载 | 与速度环同 or 更慢 | 刚性耦合时可与电磁一起积分 |
| 记录/绘图 | 控制周期或抽点 | 原始数据与降采样数据分开 |

**建议第一版参数**：

- PWM/控制频率：20 kHz（`Ts = 50 µs`）
- 电流环带宽：500～1000 Hz（具体受采样、延迟、母线电压限制）
- 速度环带宽：50～100 Hz
- 电磁积分子步：`Ts/10 = 5 µs` 或精确 ZOH
- 机械参数：按样机 `J`、`B` 和负载折算

这些只是起点，最终由电机参数、开关频率和电压余量决定。

### 4.3 采样、计算、应用的时序

数字 FOC 的时序必须显式建模，否则会把带宽“算得很好看”，一到实物就振荡：

```text
PWM 周期 k：       |----------- Ts -----------|
ADC 采样：         ↑ t_k
控制器计算：        |-- 计算 --|
PWM 比较值更新：                 ↑ t_{k+1}
实际电压作用：                   |---- 下一个周期 ----|
```

第一版采用下面的简化约定：

- `i_meas[k]`：第 k 个周期开始时的电流采样；
- `v_cmd[k]`：控制器在本周期算出的电压指令；
- `v_applied[k+1] = v_cmd[k]`：由于计算和寄存器更新，电压从下一个周期才真正作用；
- 观测器使用 `v_applied[k]`（或上一拍指令），不要使用“当前刚算出的指令”，否则会形成代数环并高估观测器性能；
- PWM 采用零阶保持（ZOH），平均逆变器输出在 `[t_{k+1}, t_{k+2})` 内保持不变；
- 电流环设计要包含**一拍延迟 + 零阶保持**，不能只按连续域 `Kp = αL` 设计后就宣布带宽。

> **这是整个仿真平台最容易被忽略、也最容易造成“仿真很好、实物不行”的地方。**

### 4.4 调度器设计

推荐“主时钟 + 任务表”的方式，而不是在每个模块里各自 `sleep`：

```python
# 伪代码：固定步长调度器
t = 0.0
for k in range(n_steps):
    if k % n_ctrl == 0:
        meas = sensors.sample(plant.state, t)
        u = controller.step(meas, t)          # 含观测器
        pwm.update(u)                          # 写入比较值
    if k % n_speed == 0:
        controller.speed_step(meas)
    v = inverter.output(pwm.duty, vdc)         # 平均或开关模型
    plant.integrate(v, load.torque(t), dt)
    logger.record(t, plant.state, controller.debug)
    t += dt
```

实现要点：

- 所有状态显式传递，避免模块内部藏全局变量。
- 控制器只使用“当前可获得的测量”和“上一拍已应用的电压”。
- 调度频率用整数分频，避免浮点累加导致节拍漂移。
- 记录每个任务的执行顺序和采样时刻，方便与 Simulink 对齐。
- 仿真结束时间、步长、场景名写入结果元数据。

### 4.5 模型接口约定

控制与观测模块建议统一为：

```python
class Observer:
    def reset(self, theta0: float = 0.0) -> None: ...
    def update(self, v_ab: np.ndarray, i_ab: np.ndarray, dt: float) -> ObserverOutput: ...
```

```python
@dataclass
class ObserverOutput:
    theta_e: float       # rad，电角度
    omega_e: float       # rad/s，电角速度
    omega_m: float       # rad/s，机械角速度 = omega_e / p
    valid: bool
    confidence: float    # 0~1，用于切换/诊断
```

这样 Luenberger、SMO+PLL、EKF、HFI 可以互换，测试代码不需要改。控制器只依赖接口，不依赖具体观测器。

> 观测器内部通常以电角速度积分，速度环需要机械角速度。**务必在接口处把 `omega_e` 和 `omega_m` 分开**，不要用同一个 `omega` 变量到处传；这是仅次于角度符号的常见错误。

---

## 5. 电机与功率级模型

### 5.1 先固定符号、单位与正方向

这是比“选哪个库”更重要的事。建议全工程统一：

| 符号 | 含义 | 单位 | 约定 |
|---|---|---|---|
| `theta_m` | 机械角 | rad | 连续累积，显示时再取模 |
| `theta_e` | 电角度 | rad | `theta_e = p * theta_m` |
| `omega_m` | 机械角速度 | rad/s | 正方向与 `theta_m` 一致 |
| `omega_e` | 电角速度 | rad/s | `omega_e = p * omega_m` |
| `id, iq` | d/q 轴电流 | A | 电动机惯例，流入电机为正 |
| `vd, vq` | d/q 轴电压 | V | 与电流同正方向 |
| `Te` | 电磁转矩 | N·m | 驱动转子为正 |
| `TL` | 负载转矩 | N·m | 阻碍运动为正 |
| `psi_f` | 永磁磁链 | Wb | 常数（第一阶段） |
| `p` | 极对数 | - | 不是极数 |
| `J` | 转动惯量 | kg·m² | 电机 + 折算负载 |
| `B` | 粘滞摩擦系数 | N·m·s/rad | 第一阶段可很小 |
| `Vdc` | 直流母线电压 | V | 实际值，不是 311 V 的硬编码 |

**约定一旦确定，所有变换、观测器、测试和 C 代码都必须遵守。** 90% 的“观测器角度差 90°/180°”“正转正常反转飞车”都源于符号或角度定义不统一。

#### Clarke 变换（幅值不变）

$$
\begin{aligned}
i_\alpha &= \frac{2}{3}\left(i_a - \frac{1}{2}i_b - \frac{1}{2}i_c\right) \\
i_\beta  &= \frac{1}{\sqrt{3}}(i_b - i_c)
\end{aligned}
$$

反变换：

$$
\begin{aligned}
i_a &= i_\alpha \\
i_b &= -\frac{1}{2}i_\alpha + \frac{\sqrt{3}}{2}i_\beta \\
i_c &= -\frac{1}{2}i_\alpha - \frac{\sqrt{3}}{2}i_\beta
\end{aligned}
$$

#### Park 变换

$$
\begin{aligned}
i_d &= i_\alpha \cos\theta_e + i_\beta \sin\theta_e \\
i_q &= -i_\alpha \sin\theta_e + i_\beta \cos\theta_e
\end{aligned}
$$

反变换：

$$
\begin{aligned}
i_\alpha &= i_d \cos\theta_e - i_q \sin\theta_e \\
i_\beta  &= i_d \sin\theta_e + i_q \cos\theta_e
\end{aligned}
$$

> 也有“功率不变”的 Clarke 版本，矩阵中含 $\sqrt{2/3}$ 系数。两种都正确，但**不要混用**；本方案统一采用幅值不变版本，转矩公式为 $T_e = 1.5p[\psi_f i_q + (L_d-L_q)i_d i_q]$。

### 5.2 PMSM 的 dq 模型

电压方程（电动机惯例）：

$$
\begin{aligned}
v_d &= R_s i_d + L_d \frac{di_d}{dt} - \omega_e L_q i_q \\
v_q &= R_s i_q + L_q \frac{di_q}{dt} + \omega_e(L_d i_d + \psi_f)
\end{aligned}
$$

写成状态方程：

$$
\begin{aligned}
\frac{di_d}{dt} &= \frac{v_d - R_s i_d + \omega_e L_q i_q}{L_d} \\
\frac{di_q}{dt} &= \frac{v_q - R_s i_q - \omega_e(L_d i_d + \psi_f)}{L_q}
\end{aligned}
$$

电磁转矩：

$$
T_e = \frac{3}{2}p\left[\psi_f i_q + (L_d - L_q)i_d i_q\right]
$$

机械方程：

$$
J\frac{d\omega_m}{dt} = T_e - T_L - B\omega_m,\qquad
\frac{d\theta_m}{dt} = \omega_m
$$

**建模建议**：

- 第一版用 SPMSM（`Ld = Lq`），先把电流环、速度环和观测器链路跑通。
- IPMSM 再打开 `Ld != Lq`，增加 MTPA、凸极性和 HFI 测试。
- 磁饱和、温度对 `psi_f` 的影响、铁损、齿槽转矩作为第二阶段扩展，不要一开始全部塞入。
- 若做无感，plant 最好用 **αβ 状态**（`i_alpha, i_beta, omega_m, theta_m`），控制器再用估计角度做 Park 变换；这样“真实角度”和“估计角度”不会混在一起。

αβ 形式（SPMSM，`Ld=Lq=L`）：

$$
\begin{aligned}
\frac{di_\alpha}{dt} &= \frac{v_\alpha - R_s i_\alpha - e_\alpha}{L} \\
\frac{di_\beta}{dt}  &= \frac{v_\beta - R_s i_\beta - e_\beta}{L}
\end{aligned}
$$

反电动势：

$$
e_\alpha = -\psi_f\omega_e\sin\theta_e,\qquad
e_\beta = \psi_f\omega_e\cos\theta_e
$$

于是：

$$
\theta_e = \operatorname{atan2}(-e_\alpha, e_\beta),\qquad
|e_{\alpha\beta}| = \psi_f|\omega_e|
$$

> 上式默认**正转**（$\omega_e>0$）。反转时反电动势矢量反向旋转，`atan2(-e_alpha, e_beta)` 会得到 $\theta_e+\pi$；实现时要按转速符号修正（例如反转时对结果加 $\pi$），或使用对转向不敏感的角度提取结构。正反转必须单独验证，不能只在正转下调参。

> 这组符号与仓库中的 [无感 FOC 估算方法详解](FOC与算法/无感FOC估算方法详解_SMO_PLL_HFI.md) 一致。若你采用相反的反电动势符号，观测器和 PLL 的误差符号也必须同步翻转。

### 5.3 BLDC 模型

BLDC 与 PMSM 的核心差异是**反电动势波形和换相方式**：

| 类型 | 反电动势 | 常见控制 | 建模重点 |
|---|---|---|---|
| BLDC（梯形波） | 120° 平顶梯形 | 六步换相、Hall、BEMF 过零 | 相变量模型、换相表、中性点 |
| BLDC + 正弦 FOC | 梯形波近似正弦 | FOC | 用相变量/谐波模型才能看到转矩脉动 |
| SPMSM（正弦波） | 正弦 | FOC | dq 模型足够 |
| IPMSM | 正弦 + 凸极 | FOC + MTPA/弱磁 | dq 模型 + `Ld != Lq` |

BLDC 星形连接相变量模型：

$$
\begin{aligned}
v_a &= R_s i_a + L\frac{di_a}{dt} + e_a(\theta_e) + v_n \\
v_b &= R_s i_b + L\frac{di_b}{dt} + e_b(\theta_e) + v_n \\
v_c &= R_s i_c + L\frac{di_c}{dt} + e_c(\theta_e) + v_n
\end{aligned}
$$

其中 `v_n` 为中性点电压，`i_a + i_b + i_c = 0`。六步换相时只有两相导通，第三相悬空，适合做反电动势过零检测。

**BLDC 建议分两条线**：

1. **六步换相基线**：Hall 状态/换相表、120° 导通、PWM 调制、BEMF 过零、30° 延迟。
2. **BLDC 正弦 FOC**：与 PMSM 共用电流环/SVPWM，但 plant 用相变量或带谐波的反电动势，否则看不到梯形波带来的转矩脉动。

不要用理想正弦 dq 模型去证明“BLDC FOC 转矩很平”，那只是模型假设，不是电机事实。

### 5.4 逆变器模型

#### 平均电压模型（第一阶段）

用占空比直接计算一个 PWM 周期内的平均相电压：

$$
v_{abc} = V_{dc}\left(d_{abc} - \frac{1}{3}(d_a+d_b+d_c)\right)
$$

其中 `d_abc ∈ [0,1]`。这个模型计算快，适合控制环和观测器的大部分测试。

SVPWM 可用等效的“最小-最大注入”实现：

$$
v_{offset} = -\frac{\max(v_a,v_b,v_c)+\min(v_a,v_b,v_c)}{2}
$$

$$
d_x = 0.5 + \frac{v_x + v_{offset}}{V_{dc}},\qquad x=a,b,c
$$

然后做 `[0,1]` 饱和。它与七段式 SVPWM 在电压利用率和线电压上等价，代码更短，便于先跑通。注意这里的 `v_a,v_b,v_c` 是**期望的相电压（相对中性点）**，不要直接拿线电压代入。

**必须用已知电压矢量测试**：幅值、相位、三相和、线性区边界都要对。

SVPWM 线性调制区（相电压基波幅值）：

$$
|v_{phase}| \le \frac{V_{dc}}{\sqrt{3}}
$$

不同资料对“调制比”的定义不同（有的按相电压峰值，有的按线电压），工程上统一用**实际相电压幅值 / (Vdc/√3)** 描述，避免歧义。

#### 开关级模型（后期）

需要以下细节时再上：

- 三相半桥、互补 PWM、死区
- 开关管/二极管导通压降
- 死区导致的电压误差
- 电流过零畸变
- 母线电压纹波
- PWM 边沿与 ADC 采样时刻

死区平均电压误差的粗略估计：

$$
\Delta v_x \approx -\operatorname{sign}(i_x)\frac{T_d}{T_s}V_{dc}
$$

其中 `T_d` 为死区时间，`T_s` 为 PWM 周期。它会让低速电流过零附近出现“平台”，对 SMO 和低速观测器影响很大。**只在 L2/L3 打开，不要在第一版就引入。**

#### 母线、器件与保护

- 第一版：`Vdc` 常数。
- 第二版：`Vdc(t)` 可跌落/上升，测试欠压、过压和弱磁边界。
- 第三版：母线电容、整流/电池内阻、制动能量回馈（按需）。
- 过流、过压、欠压、过温、堵转作为状态机故障输入。

### 5.5 传感器与测量链

| 测量 | 需要建模的非理想因素 | 对谁有影响 |
|---|---|---|
| 相电流 | 偏置、增益误差、量化、噪声、采样时刻、ADC 延迟 | 电流环、SMO、HFI |
| 母线电压 | 分压误差、纹波、采样延迟 | SVPWM 归一化、观测器电压 |
| 转子位置 | 编码器分辨率、安装偏置、Hall 60° 分辨率 | Park 变换、速度计算 |
| 转速 | 差分噪声、滤波延迟、量化 | 速度环、观测器 |
| 温度 | 电阻/磁链变化（后期） | 参数鲁棒性 |

第一版可以先用理想传感器，但**至少保留接口和噪声开关**。观测器验证如果只用干净电流，结论没有工程意义。

采样拓扑也要留接口：

- 三电阻/双电阻：低占空比时有最小脉宽/采样窗口限制；
- 单电阻：需要相电流重构，存在不可观测扇区/盲区；
- 低侧采样与高侧采样、ADC 触发时刻不同，会改变电流环和观测器看到的“瞬时电流”；
- 这些非理想因素在 L1 可关闭，在 L2 打开，否则低速无感会过于乐观。

### 5.6 负载与机械

第一版支持：

```python
# 外部负载转矩；B 是电机转子粘滞摩擦，已在机械方程中单独扣除
TL = constant_torque + k_fan * omega_m * abs(omega_m) + k_linear * omega_m
```

- 恒转矩：额定负载、突加/突卸
- 风机/泵类：`TL ∝ ω²`
- 线性负载：`TL ∝ ω`（`k_linear` 是外部负载阻尼，不要和电机 `B` 重复计算）
- 惯性：`J` 可配置，含联轴器/减速箱折算
- 初始角、初始速度、对齐过程

后期可加：

- 弹性联轴器（双质量系统）
- 齿槽转矩/转矩脉动
- 减速箱背隙
- 堵转/卡死
- 负载参数不确定性

### 5.7 数值积分

电机电气时间常数：

$$
\tau_e = \frac{L}{R_s}
$$

例如 `L=1.7 mH, R=6.97 Ω` 时 `τ_e ≈ 0.24 ms`，和 20 kHz 的 50 µs 周期同量级，**不能用很大的步长粗糙积分**。

建议：

| 场景 | 方法 | 步长 |
|---|---|---|
| 线性 RL/SPMSM 平均模型 | 精确 ZOH 或矩阵指数 | 控制周期 50 µs，内部可精确更新 |
| 非线性 dq（饱和、凸极） | RK4 | `min(Ts/10, τ_e/10)` |
| 开关级 | RK4/梯形 | 0.1～1 µs |
| 仅做参考解 | `scipy.integrate.solve_ivp`（RK45/Radau） | 自适应 |

一阶 RL 的精确离散更新：

$$
i_{k+1} = a i_k + \frac{1-a}{R}(v_k - e_k),\qquad
a = e^{-R\Delta t/L}
$$

它没有前向欧拉的稳定性限制，适合固定步长快速仿真。对 dq 交叉耦合项，可在每个子步冻结转速，或用小步长 RK4。

**数值检查**：

- 步长减半，结果变化应小于设定阈值。
- 能量平衡：输入电功率 ≈ 铜耗 + 机械功率 + 磁场储能变化率。
- 不应出现 NaN/Inf；角度应能正常取模；电流不应因积分器发散而爆炸。
- 开关模型与平均模型在低纹波工况下应趋势一致（不是逐点相等）。

---

## 6. 控制系统实现

### 6.1 双闭环结构

```mermaid
flowchart LR
    WREF["速度给定"] --> SPD["速度 PI<br/>+ 限幅/抗饱和"]
    SPD --> IQREF["iq*"]
    SPD --> IDREF["id* = 0 / MTPA"]
    IQREF --> CURL["电流环 d/q<br/>PI + 解耦 + 电压限幅"]
    IDREF --> CURL
    CURL --> INV["反 Park + SVPWM"]
    INV --> MOT["PMSM/BLDC"]
    MOT --> SENS["电流/角度/速度"]
    SENS --> PARK["Clarke/Park"]
    PARK --> CURL
    SENS --> SPD
```

### 6.2 离散 PI 的标准写法

位置式：

$$
e[k] = r[k] - y[k]
$$

$$
u[k] = K_p e[k] + I[k] + u_{ff}[k]
$$

$$
I[k] = I[k-1] + K_i T_s e[k]
$$

其中 `K_i` 的单位是“输出/(误差·s)”，`K_i * Ts` 才是每个周期的积分增量。

工程实现必须加：

- 输出限幅（电压/电流/转矩）
- 积分限幅
- 条件积分/反算抗饱和（back-calculation）
- 参数切换时积分保持（bumpless transfer）
- 饱和时不要继续积分（或按反算量回退）

反算形式：

$$
I[k] = I[k-1] + K_iT_se[k] + K_b(u_{sat}[k]-u_{unsat}[k])
$$

`K_b` 常取 `1/T_t`，`T_t` 为跟踪时间常数；也可以先用简单的“饱和则停止积分”，再升级。

> 不要用“输出限幅了但积分还在涨”的写法。速度环输出是 `iq*`，电流环输出是电压；两级都可能饱和，必须分别处理。

### 6.3 电流环

连续域 IMC 设计给出：

$$
K_p = \alpha L,\qquad K_i = \alpha R_s
$$

其中 `α` 是期望闭环带宽（rad/s）。若按 1 kHz 带宽：

$$
\alpha = 2\pi \times 1000 \approx 6283\ \text{rad/s}
$$

则 `Kp = αL`，`Ki = αR`。这和仓库中 [电流环 PI 参数整定（IMC）](<PI参数整定/电流环PI参数整定(IMC).md>) 的结论一致。

但实际数字系统还有：

- PWM 零阶保持
- 一拍计算/更新延迟
- 电流采样滤波
- 逆变器死区/饱和
- dq 交叉耦合

因此：

1. 先用 IMC 得到初值；
2. 在**离散闭环模型**中扫 `α`，看相位裕度、超调、噪声放大；
3. 用实际 `Ts` 和延迟修正，不要迷信连续域公式；
4. 电流环带宽通常取开关频率的 `1/10～1/20`，并受母线电压/反电动势余量限制。

解耦前馈（注意符号）：

$$
v_d = v_{d,PI} - \omega_e L_q i_q
$$

$$
v_q = v_{q,PI} + \omega_e(L_d i_d + \psi_f)
$$

其中 `v_d,PI`、`v_q,PI` 是 PI 输出。若把前馈符号写反，轻载可能还能跑，加载/高速就会出问题。

电压限幅：

- 先算 `v_d*`、`v_q*`；
- 若 `sqrt(vd² + vq²) > Vmax`，按矢量比例缩放，保持电压矢量角度；
- `Vmax` 由 SVPWM 线性区和母线电压决定，并留出死区/器件压降余量；
- 电流环饱和时，速度环/电流环的积分要抗饱和。

### 6.4 速度环

速度环对象近似：

$$
G_\omega(s) = \frac{\omega_m(s)}{i_q(s)} = \frac{1.5p\psi_f}{Js+B}
$$

若忽略 `B`：

$$
G_\omega(s) \approx \frac{K_t}{Js},\qquad K_t = 1.5p\psi_f
$$

速度环 PI 可按“期望带宽 + 相位裕度”设计，也可用对称最优/内模思路。若把电流环近似为 1、忽略 `B`，按二阶系统配置：

$$
K_{p,\omega} = \frac{2\zeta\omega_n J}{K_t},\qquad
K_{i,\omega} = \frac{\omega_n^2 J}{K_t}
$$

其中 `ω_n` 是期望速度环自然频率，`ζ` 取 0.7～1.0。这个公式只用于给初值；实际还要把电流环带宽、速度滤波和采样延迟算进去。

工程上：

- 速度环带宽取电流环的 `1/5～1/10`；
- 速度反馈加低通滤波，但滤波会带来相位滞后，必须计入稳定性；
- 速度环输出 `iq*` 要限幅到 `I_max`，并考虑弱磁时 `id` 占用的电流；
- 加减速限制（S 曲线/斜坡）可减少冲击和过流；
- 低速时速度测量分辨率差，考虑 M/T 法、PLL 或观测器速度。

### 6.5 状态机与启动

至少定义：

```text
IDLE → ALIGN → OPEN_LOOP → CLOSED_LOOP → FAULT
```

| 状态 | 作用 | 关键点 |
|---|---|---|
| IDLE | 封锁 PWM、清积分 | 故障复位 |
| ALIGN | 通 d 轴电流/电压，把转子拉到已知角 | 时间、电流、发热 |
| OPEN_LOOP | I/f 或电压/频率拖动 | 频率斜坡、电流限幅 |
| CLOSED_LOOP | 切换到编码器/观测器角度 | 角度差小于阈值、观测器置信度足够 |
| FAULT | 封锁输出、记录故障 | 过流/过压/堵转/观测器发散 |

无感启动不能“一上来就用 SMO”。低速反电动势太小，必须先对齐 + 开环拖动，等反电动势/观测器收敛后再切闭环。切换时要做角度/速度的平滑处理，避免转矩冲击。

### 6.6 BLDC 六步换相

需要实现：

- Hall 状态读取与去抖
- 六步换相表（正/反转）
- 120° 导通，PWM 调制方式（上管 PWM/下管 PWM/双管）
- 反电动势过零检测（虚拟中性点或端电压）
- 过零后 30° 电角度延迟换相
- 低速 I/f 启动、高速 BEMF 自同步
- 过流/堵转保护

六步换相的电流纹波和转矩脉动本来就比正弦 FOC 大，仿真指标要和拓扑匹配，不能拿 FOC 的平滑度要求六步。

**BLDC 做正弦 FOC 时**：

- 电流环、速度环、SVPWM 与 PMSM 基本共用；
- 角度可来自编码器、Hall 插值/观测器或无感观测器；
- Hall 只有 60° 电角度分辨率，直接拿 Hall 边沿做 Park 会引入角度量化，需插值或观测器平滑；
- plant 最好保留梯形反电动势/谐波，否则转矩脉动会被理想正弦模型“抹平”；
- 评估指标应同时看平均转矩、转矩脉动、相电流 THD 和效率，而不只是速度环响应。

### 6.7 算法代码的可移植性

从第一天就区分：

| 层 | 是否可含 NumPy/SciPy | 说明 |
|---|---|---|
| 仿真调度/绘图/分析 | 可以 | 只服务离线 |
| 电机/逆变器 plant | 可以 | 不进入固件 |
| 控制/观测算法 | **尽量不依赖** | 用标量、定长数组、显式状态 |
| 硬件抽象 | 不依赖 | ADC/PWM/GPIO 接口 |

建议把控制和观测写成“输入结构体 + 状态结构体 + step 函数”，避免在算法里读文件、画图、用全局配置。这样后续 C 移植可以直接对照。

---

## 7. 无感观测器方案

### 7.1 统一接口与验证原则

所有观测器统一输出：

```python
theta_hat, omega_e_hat, omega_m_hat, valid, confidence
```

验证时严格区分：

- **真实角度**：只用于 plant 的 Park 变换和误差统计；
- **估计角度**：控制器实际使用的角度；
- **观测器输入**：`v_alpha_beta`、`i_alpha_beta`、`dt`，以及可能的母线电压/温度；
- **禁止作弊**：不能一边用真实角度做控制，一边把同一个真实角度送给观测器，然后宣称“无感验证通过”。

正确的无感闭环测试：

1. plant 用真实角度旋转；
2. 控制器只用 `theta_hat` 做 Park/反 Park；
3. 观测器只用电压、电流（和估计转速）；
4. 真实角度只进入误差记录；
5. 启动阶段允许开环 I/f，但切换后必须完全使用估计角度。

### 7.2 Luenberger 观测器（入门基线）

以 SPMSM 的 αβ 电流方程为基础：

$$
\frac{d\hat{i}_\alpha}{dt} = \frac{-R_s\hat{i}_\alpha + v_\alpha - \hat{e}_\alpha}{L} + k_1(i_\alpha-\hat{i}_\alpha)
$$

$$
\frac{d\hat{i}_\beta}{dt} = \frac{-R_s\hat{i}_\beta + v_\beta - \hat{e}_\beta}{L} + k_2(i_\beta-\hat{i}_\beta)
$$

一种常用的扩维模型把反电动势当作慢变状态：

$$
\mathbf{x} = [i_\alpha,\ i_\beta,\ e_\alpha,\ e_\beta]^T
$$

$$
\dot{\mathbf{x}} = A\mathbf{x} + B\mathbf{u},\qquad
\mathbf{y} = C\mathbf{x}
$$

$$
A =
\begin{bmatrix}
-R/L & 0 & -1/L & 0\\
0 & -R/L & 0 & -1/L\\
0 & 0 & 0 & -\omega_e\\
0 & 0 & \omega_e & 0
\end{bmatrix},\quad
B =
\begin{bmatrix}
1/L & 0\\
0 & 1/L\\
0 & 0\\
0 & 0
\end{bmatrix}
$$

离散观测器：

$$
\hat{\mathbf{x}}[k+1] = A_d\hat{\mathbf{x}}[k] + B_d\mathbf{u}[k] + L_o(\mathbf{y}[k]-C\hat{\mathbf{x}}[k])
$$

设计要点：

- 极点配置使 `A_d - L_o C` 的极点落在单位圆内；
- 观测器带宽一般高于电流环，但过高会放大噪声；
- 反电动势“慢变”假设在高速时误差变大，需要旋转模型或 PLL 辅助；
- 角度：正转时 `theta_hat = atan2(-e_alpha_hat, e_beta_hat)`；反转时需按 `sign(omega_e_hat)` 修正（否则会差 180°）；
- 速度：可对角度差分 + 滤波，或用 PLL 跟踪反电动势矢量；
- 反电动势幅值低于阈值时置 `valid=False`，不要输出噪声角度。

Luenberger 适合作为“能收敛、能解释”的基线，再上 SMO。

### 7.3 SMO + PLL

滑模观测器的基本形式：

$$
\frac{d\hat{i}_\alpha}{dt} = \frac{-R_s\hat{i}_\alpha + v_\alpha - z_\alpha}{L}
$$

$$
\frac{d\hat{i}_\beta}{dt} = \frac{-R_s\hat{i}_\beta + v_\beta - z_\beta}{L}
$$

$$
z_x = k\operatorname{sat}\left(\frac{\hat{i}_x-i_x}{\phi}\right),\qquad x=\alpha,\beta
$$

其中 `k` 为滑模增益，`phi` 为边界层厚度。`z` 经过低通滤波后近似反电动势：

$$
\hat{e}_\alpha = \operatorname{LPF}(z_\alpha),\qquad
\hat{e}_\beta = \operatorname{LPF}(z_\beta)
$$

工程要点：

- `sign()` 会产生高频抖振，实际用 `sat()`/sigmoid/自适应增益；
- 滑模增益要覆盖反电动势和参数误差，但过大会放大噪声；
- LPF 会带来相位滞后，需按转速补偿：`theta_comp = atan(omega_e/omega_c)`（符号按你的滤波器定义确认）；
- 低速时反电动势幅值小，SMO 不可靠，应切到 I/f 或 HFI；
- 电流误差的符号约定必须和 plant 方程一致，否则观测器会“收敛到反方向”。

PLL 从反电动势中提取角度。定义归一化误差：

$$
\varepsilon = -\frac{\hat{e}_\alpha\cos\hat{\theta}_e + \hat{e}_\beta\sin\hat{\theta}_e}{|\hat{e}|+\epsilon_0}
$$

在锁定点附近：

$$
\varepsilon \approx \sin(\theta_e-\hat{\theta}_e)
$$

> 负号来自本文采用的反电动势定义 `e_alpha=-ψω sinθ`、`e_beta=ψω cosθ`。若你的观测器输出的是相反符号，应去掉这个负号；**先做符号测试，再调 PLL 增益**。

> **反转注意**：当 $\omega_e<0$ 时，上述归一化误差的符号也会随反电动势矢量翻转。直接沿用正转公式会让 PLL 在反转时推错方向。工程上可用 `sign(omega_e_hat)`（带滞环/方向状态）修正，或改用对转向不敏感的 PLL 结构；正反转测试必须覆盖。

PLL：

$$
\hat{\omega}_e = K_{p,pll}\varepsilon + K_{i,pll}\int \varepsilon\,dt
$$

$$
\hat{\theta}_e = \int \hat{\omega}_e\,dt
$$

小信号闭环：

$$
\frac{\hat{\theta}_e(s)}{\theta_e(s)} =
\frac{K_{p,pll}s + K_{i,pll}}{s^2 + K_{p,pll}s + K_{i,pll}}
$$

按二阶系统整定：

$$
\omega_n = \sqrt{K_{i,pll}},\qquad
\zeta = \frac{K_{p,pll}}{2\sqrt{K_{i,pll}}}
$$

一般取 `ζ = 0.7～1.0`，`ω_n` 低于观测器带宽、高于速度环带宽。离散实现时用 `Tustin` 或后向欧拉，并检查 `ω_n*Ts` 不要太大。

> **符号检查**：本文的反电动势是 `e_alpha=-ψω sinθ`、`e_beta=ψω cosθ`。如果你在 SMO 里得到的是相反符号，PLL 误差也要取反；不要只改一个地方。

### 7.4 EKF（第二阶段）

EKF 适合做参数/状态联合估计，但调参和数值稳定性比 Luenberger/SMO 难。建议状态：

$$
\mathbf{x} = [i_\alpha,\ i_\beta,\ \omega_e,\ \theta_e]^T
$$

连续模型（SPMSM）：

$$
\begin{aligned}
\dot{i}_\alpha &= \frac{-R_s i_\alpha + v_\alpha + \psi_f\omega_e\sin\theta_e}{L} \\
\dot{i}_\beta  &= \frac{-R_s i_\beta + v_\beta - \psi_f\omega_e\cos\theta_e}{L} \\
\dot{\omega}_e &= 0 \quad\text{（或按负载转矩模型）} \\
\dot{\theta}_e &= \omega_e
\end{aligned}
$$

离散化后：

1. 预测状态和协方差：`x⁻ = f(x, u)`, `P⁻ = F P Fᵀ + Q`；
2. 计算增益：`K = P⁻ Hᵀ (H P⁻ Hᵀ + R)⁻¹`；
3. 用电流误差更新状态：`x = x⁻ + K(y - h(x⁻))`；
4. 更新协方差：`P = (I - KH)P⁻`；
5. 角度取模，协方差做对称化和数值保护。

实现建议：

- 用 `sympy` 或 `casadi` 推导/验证雅可比，不要手推后不测试；
- `Q`、`R` 按物理量纲和噪声水平设，不要“拍脑袋全 1”；
- 用 Cholesky/平方根滤波避免协方差失去正定性；
- 做“电流误差、角度误差、协方差迹”三条曲线诊断；
- 先离线回放固定转速数据，再做闭环；
- EKF 在低速仍然受反电动势信噪比限制，不要指望它替代 HFI。

### 7.5 HFI（低速/零速，按需）

HFI 利用 IPMSM 的凸极性，在 d 轴注入高频电压，从 q 轴高频电流中解调出位置误差。典型链路：

```text
d 轴高频注入 → 电流响应 → 带通滤波 → 同步解调 → 低通 → PLL → theta_hat
```

要点：

- 需要 `Ld != Lq`；SPMSM 几乎没有凸极，只能利用饱和凸极，信号弱；
- 注入频率通常与电流环带宽同量级或略低，并避开基波和开关频率；
- 解调需要正确的相位参考，否则角度误差会随负载/饱和漂移；
- 交叉饱和、逆变器非线性、死区会造成二次谐波误差；
- 注入会带来噪声/损耗，工程上要评估可听噪声和效率；
- 初始位置还需要磁极极性辨识（脉冲注入/饱和法）。

HFI 不是第一版必需项。**先把中高速 SMO + PLL 做扎实，再考虑 HFI 补低速盲区。**

### 7.6 混合观测与切换

完整无感方案通常是：

```text
零速/低速：I/f 或 HFI
中高速：SMO + PLL（或 Luenberger + PLL）
切换：按转速/反电动势幅值/置信度，滞环 + 平滑过渡
```

切换策略：

- 用转速或 `|e_alpha_beta|` 作为调度变量；
- 设置上下阈值形成滞环，避免在边界反复切换；
- 切换时对角度做增量补偿，对速度做一阶平滑；
- 切换后监测电流误差/角度误差，异常则回退；
- 记录“当前观测器状态”和“切换事件”，否则出问题无法复现。

### 7.7 观测器验证方法

分三层，缺一不可：

#### A. 离线回放（最干净）

用 plant 开环或真实角度闭环跑一段工况，记录：

- `v_alpha_beta`（实际作用电压，不是指令）
- `i_alpha_beta`
- 真实 `theta_e`、`omega_e`
- 母线电压、负载转矩

然后把同一组 `v/i` 喂给观测器，离线计算角度/速度误差。

优点：观测器与控制解耦，能单独判断“观测器本身是否收敛”；适合调 PLL、SMO 增益和 LPF 补偿。

#### B. 无感闭环（最真实）

控制器只用估计角度，真实角度只做评估。测试：

- 冷启动（初始角度未知）
- I/f → 闭环切换
- 低速 → 高速 → 低速
- 正转 → 反转过零
- 突加/突卸负载
- 参数失配（R、L、psi_f ±30%）
- 母线电压跌落
- 电流噪声/量化
- 观测器切换

#### C. 故障与边界

- 观测器发散（角度误差持续增大）
- 反电动势过低（低速）
- 电流传感器偏置
- 初始角错误 180°
- 堵转/失步
- 过流/过压保护
- 观测器输出 NaN/Inf

**验收指标**：

| 指标 | 建议定义 |
|---|---|
| 角度误差 | `wrap(theta_true - theta_hat)` 的 RMSE、最大值、95% 分位 |
| 速度误差 | 稳态平均误差 + 波动 RMS |
| 收敛时间 | 从启动/切换到误差进入带内的耗时 |
| 低速极限 | 能稳定闭环的最低转速（空载/额定负载） |
| 负载扰动恢复 | 跌速/恢复时间/超调 |
| 参数鲁棒性 | ±30% 参数下的误差和稳定性 |
| 切换平滑性 | 切换瞬间的转矩/电流冲击 |

---

## 8. 仿真保真度分级

不要所有问题都用最重的模型。建议分四级：

| 级别 | 模型 | 步长 | 用途 | 速度 |
|---|---|---|---|---|
| L0 | 公式/单元测试 | 无 | 变换、SVPWM、PLL、滤波器、矩阵 | 极快 |
| L1 | 平均逆变器 + dq/αβ 电机 + 理想传感器 | 50 µs | 控制环整定、速度环、基本观测器 | 快 |
| L2 | 平均逆变器 + 延迟/死区/噪声/量化/母线变化 | 5～50 µs | 观测器、鲁棒性、低速/过零 | 中 |
| L3 | 开关级逆变器 + 死区 + 电流纹波 | 0.1～1 µs | 电流纹波、死区、采样时刻、器件应力 | 慢 |
| L4 | HIL/台架 | 实时 | 最终验证 | 依赖硬件 |

**推荐使用比例**：

- 80% 的算法测试用 L1；
- 观测器和非理想因素用 L2；
- 开关级只做关键工况抽查（例如低速死区、电流过零、母线跌落）；
- L4 只验证已经通过 L1/L2 的算法。

### 8.1 MIL / SIL / PIL / HIL 的对应关系

| 阶段 | 控制器在哪 | 被控对象在哪 | 目的 |
|---|---|---|---|
| MIL（模型在环） | Python | Python | 算法逻辑、控制参数、观测器 |
| SIL（软件在环） | C/C++ 编译后的控制器 | Python 仿真 plant | 验证移植后的代码与模型一致 |
| PIL（处理器在环） | 目标 MCU 运行控制代码 | Python/实时 plant | 验证定点/浮点、时序、外设驱动 |
| HIL（硬件在环） | 真实控制器 | 实时仿真器 | 验证功率级接口、故障保护、实时性 |

推荐路径：**MIL → SIL → PIL → HIL**。不要从 Python MIL 直接跳到功率级台架；SIL 阶段就能发现大量 C 移植错误、采样顺序问题和数据类型问题。

---

## 9. 验证与测试体系

### 9.1 测试金字塔

| 层级 | 测什么 | 工具 | 运行频率 |
|---|---|---|---|
| 单元测试 | 变换、SVPWM、PI、PLL、滤波器、观测器矩阵 | pytest | 每次提交 |
| 模型测试 | 开环 RL 阶跃、反电动势、转矩、能量 | pytest + 解析解 | 每次提交 |
| 控制测试 | 电流阶跃、速度阶跃、负载扰动、限幅 | pytest + 场景 | 每次提交/ nightly |
| 观测器测试 | 离线回放、闭环、冷启动、正反转 | pytest + 数据 | nightly |
| 鲁棒性 | 参数扫描、Monte Carlo、噪声 | CLI + joblib | nightly/发布前 |
| 对照 | 与 Simulink/实测 CSV 对比 | Python/Matlab | 里程碑 |
| HIL/台架 | 实时性、硬件非理想 | 硬件 | 后期 |

### 9.2 第一批必须写的测试（建议 20 项）

1. Clarke/Park 正反变换往返误差（随机角度/电流）。
2. 三相平衡电流的幅值不变性。
3. 角度取模 `wrap_pi` 的边界（`±π`、`0`、大角度）。
4. SVPWM 三相占空比在 `[0,1]`，且共模注入后线电压不变。
5. SVPWM 已知矢量（如 `v_alpha=0, v_beta=0`、最大线性幅值）对比解析值。
6. RL 阶跃响应对解析解（`i(t)=V/R(1-e^{-Rt/L})`）。
7. PMSM 堵转转矩 `Te=1.5pψf iq`。
8. 反电动势幅值/相位随 `theta_e` 变化。
9. 空载加速 `dω/dt=Te/J` 的短期斜率。
10. 能量平衡（电功率、铜耗、机械功率）。
11. 离散 PI 的阶跃响应、积分限幅、抗饱和。
12. 电流环阶跃：上升时间、超调、稳态误差。
13. 速度环阶跃：上升时间、超调、稳态误差。
14. 负载突加/突卸：跌速、恢复时间。
15. 电压/电流限幅下不发散、不长期饱和。
16. PLL 锁定时间、频率斜坡跟踪、无噪声/有噪声。
17. Luenberger 在固定转速下的角度/速度收敛。
18. SMO 在不同边界层下的抖振/误差权衡。
19. 无感冷启动 + I/f 切换 + 正反转过零。
20. 参数失配 ±30% 的回归测试。

### 9.3 指标定义

| 指标 | 计算方式 | 用途 |
|---|---|---|
| 上升时间 | 10%→90% 指令阶跃 | 电流/速度动态 |
| 超调 | `(max-y_ref)/y_ref` | 稳定性 |
| 调节时间 | 进入 ±2%（或 ±5%）且不再出带 | 快速性 |
| 稳态误差 | 最后 10% 时间均值与指令差 | 精度 |
| 电流纹波 | 稳态峰峰值/有效值 | 开关级/电感 |
| 转矩脉动 | 稳态 `Te` 峰峰值/平均值 | BLDC/FOC 对比 |
| 角度 RMSE | `sqrt(mean(wrap(theta_true-theta_hat)^2))` | 观测器 |
| 角度最大误差 | `max(abs(wrap(...)))` | 观测器安全 |
| 速度误差 | 均值误差 + RMS 波动 | 观测器/速度环 |
| 恢复时间 | 扰动后回到 ±2% 的时间 | 鲁棒性 |
| 限幅违规 | 电流/电压超过硬限的采样数 | 安全 |
| 数值健康 | NaN/Inf、能量平衡、步长收敛 | 模型可信度 |

### 9.4 场景矩阵

| 场景 | PMSM 有感 | PMSM 无感 | BLDC 六步 | BLDC FOC |
|---|---:|---:|---:|---:|
| 空载启动 | ✓ | ✓ | ✓ | ✓ |
| 额定负载启动 | ✓ | ✓ | ✓ | ✓ |
| 速度阶跃 | ✓ | ✓ | ✓ | ✓ |
| 负载突加/突卸 | ✓ | ✓ | ✓ | ✓ |
| 低速（1%～5% 额定） | ✓ | ✓ | ✓ | ✓ |
| 额定/高速 | ✓ | ✓ | ✓ | ✓ |
| 正转→反转过零 | ✓ | ✓ | ✓ | ✓ |
| 参数失配 ±30% | ✓ | ✓ | ✓ | ✓ |
| 电流噪声/量化 | ✓ | ✓ | ✓ | ✓ |
| 母线跌落/过压 | ✓ | ✓ | ✓ | ✓ |
| 死区/器件压降 | 按需 | ✓ | 按需 | 按需 |
| 观测器切换 | - | ✓ | - | - |
| 传感器故障 | ✓ | - | ✓ | ✓ |

### 9.5 验收阈值示例

> 以下是“示例值”，必须按样机指标、功率等级和控制频率调整；不要直接当项目验收标准。

| 项目 | 示例目标 |
|---|---|
| 电流阶跃 10%→90% | 上升时间 ≤ 1 ms，超调 ≤ 5%，稳态误差 ≤ 1% |
| 速度阶跃 0→1000 rpm | 上升时间 ≤ 150 ms，超调 ≤ 5%，稳态误差 ≤ 1% |
| 50% 负载突加 | 跌速 ≤ 5%，恢复时间 ≤ 100 ms |
| 中高速无感角度 | RMSE ≤ 5° 电角度，最大 ≤ 10° |
| 中高速无感速度 | 稳态误差 ≤ 1%～2% |
| 低速 HFI（若使用） | 角度 RMSE ≤ 10°，速度误差 ≤ 5% |
| 限幅 | 不超电流/电压硬限，不出现持续积分饱和 |
| 数值 | 无 NaN/Inf，能量平衡误差 < 1% |
| 回归 | 关键指标相对基线漂移 < 5% |

### 9.6 自动化与报告

推荐命令：

```powershell
# 快速测试（每次提交）
pytest -m "not slow"

# 全量
pytest

# 单个场景
python -m mcsim run --config configs/pmsm_24v.yaml --scenario speed_step

# 参数扫描
python -m mcsim sweep --config configs/pmsm_24v.yaml --scenario speed_step --param motor.Rs_ohm=5:9:1

# 生成报告
python -m mcsim report --run results/2026-xx-xx_xxx
```

测试写法：

```python
def test_current_step_metrics(run_current_step):
    result = run_current_step()
    m = result.metrics
    assert m["overshoot"] < 0.05
    assert m["rise_time_s"] < 1e-3
    assert m["steady_error"] < 0.01
    assert not result.has_nan()
```

回归策略：

- 每个场景输出 `metrics.json`，与 `tests/golden/*.json` 比较；
- 浮点结果用相对/绝对容差，不要逐位比较；
- 曲线图存 `results/<run_id>/plots/`；
- 报告包含：配置、Git commit、Python/包版本、随机种子、指标表、关键曲线；
- CI 只跑快速集，Nightly 跑长场景和参数扫描。

Windows GitHub Actions 示例：

```yaml
name: sim-tests
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --dev
      - run: uv run pytest -m "not slow"
```

> 如果仓库以笔记为主，也可以先只在本地跑；等 `sim/` 代码稳定后再接 CI。

---

## 10. 建议的工程目录

在现有仓库下新增 `sim/`，不影响 `mc_module/` 的 Simulink 模型：

```text
motor_control_src/
├─ mc_module/                     # 现有 Simulink 模型（黄金参考之一）
├─ notes/
│  └─ Python电机控制系统仿真方案.md
└─ sim/
   ├─ pyproject.toml
   ├─ README.md
   ├─ configs/
   │  ├─ pmsm_24v.yaml
   │  ├─ bldc_24v.yaml
   │  └─ scenarios/
   │     ├─ current_step.yaml
   │     ├─ speed_step.yaml
   │     └─ sensorless_startup.yaml
   ├─ src/mcsim/
   │  ├─ params.py                # dataclass + 单位 + 校验
   │  ├─ core/
   │  │  ├─ scheduler.py          # 多速率调度
   │  │  ├─ solver.py             # RK4/精确 ZOH
   │  │  ├─ recorder.py           # HDF5/DataFrame
   │  │  └─ blocks.py             # 通用限幅/滤波/延迟
   │  ├─ plants/
   │  │  ├─ pmsm.py
   │  │  ├─ bldc.py
   │  │  └─ load.py
   │  ├─ power/
   │  │  ├─ inverter.py
   │  │  └─ svpwm.py
   │  ├─ control/
   │  │  ├─ transforms.py
   │  │  ├─ pi.py
   │  │  ├─ current_loop.py
   │  │  ├─ speed_loop.py
   │  │  └─ state_machine.py
   │  ├─ observers/
   │  │  ├─ base.py
   │  │  ├─ luenberger.py
   │  │  ├─ smo_pll.py
   │  │  ├─ ekf.py
   │  │  └─ hfi.py
   │  ├─ sensors/
   │  │  ├─ current.py
   │  │  ├─ encoder.py
   │  │  └─ hall.py
   │  ├─ scenarios/
   │  ├─ analysis/
   │  │  ├─ metrics.py
   │  │  ├─ plots.py
   │  │  └─ report.py
   │  └─ cli.py
   ├─ tests/
   │  ├─ test_transforms.py
   │  ├─ test_svpwm.py
   │  ├─ test_pmsm.py
   │  ├─ test_pi.py
   │  ├─ test_observers.py
   │  └─ test_scenarios.py
   ├─ notebooks/                  # 探索性分析，不承载核心逻辑
   └─ results/                    # gitignore，运行产物
```

### 10.1 参数管理

参数必须“单一真相源”，不要在脚本里散落魔法数。下面数值仅用于展示字段命名，**不代表目标电机参数**，请从铭牌、数据表或实测填入：

```yaml
motor:
  type: pmsm
  pole_pairs: 2
  Rs_ohm: 6.97
  Ld_H: 0.0017
  Lq_H: 0.0017
  psi_f_wb: 0.02
  J_kg_m2: 8.0e-5
  B_Nm_s: 0.0

inverter:
  Vdc_v: 24.0
  fsw_hz: 20000.0
  deadtime_s: 0.0

control:
  current_bw_rad_s: 6283.0
  speed_bw_rad_s: 314.0
  i_max_a: 10.0
```

参数对象建议：

```python
@dataclass(frozen=True)
class MotorParams:
    pole_pairs: int
    Rs_ohm: float
    Ld_H: float
    Lq_H: float
    psi_f_wb: float
    J_kg_m2: float
    B_Nm_s: float

    def __post_init__(self):
        if self.pole_pairs < 1:
            raise ValueError("pole_pairs must be >= 1")
        if self.Rs_ohm <= 0:
            raise ValueError("Rs_ohm must be > 0")
        if self.Ld_H <= 0 or self.Lq_H <= 0:
            raise ValueError("Ld_H and Lq_H must be > 0")
```

要点：

- 变量名带单位（`Rs_ohm`、`psi_f_wb`、`speed_rpm`），比注释可靠；
- SI 单位进模型，显示时再换 rpm/deg；
- 角度内部统一 rad，禁止一半代码用度；
- 配置加载后做范围/一致性校验；
- 派生参数（`Ke`、`Kt`、电流环初值）由函数计算，不手工填两份。

### 10.2 结果与可复现性

每次运行记录：

- 运行 ID、时间、Git commit、配置哈希
- Python 和关键包版本
- 随机种子
- 场景名、采样率、仿真总时长
- 关键信号与指标
- 失败/断言信息

存储建议：

- 小规模：CSV/Parquet
- 大规模：HDF5（按信号分组，带 `attrs`）
- 图片：PNG/SVG，按场景命名
- 报告：Markdown/HTML，引用图片和指标表

不要把所有 `.h5` 都提交 Git。只保留小型 golden CSV/JSON 用于回归。

### 10.3 与现有 Simulink 模型对照

现有 `mc_module/mc_foc.slx`、`speedloop.slx` 可以作为“黄金参考”：

1. 在 Simulink 中固定同一组电机/逆变器/控制参数；
2. 导出相同工况的 `time, ia, ib, ic, id, iq, speed, theta, vd, vq` 到 CSV；
3. Python 读入，按时间对齐（注意 Simulink 的求解器步长和 Python 的控制步长不同）；
4. 对比趋势和关键指标，不要逐点对齐开关纹波；
5. 重点排查：角度定义、Park 符号、SVPWM 缩放、延时、限幅、极对数；
6. 把差异记录成“模型差异清单”，不要为了对齐而硬改物理模型。

如果以后需要更紧密的联合仿真：

- Simulink 导出 FMU，Python 用 `fmpy` 做 co-simulation；
- 或用 MATLAB Engine API for Python 直接调用 MATLAB；
- 两者都依赖许可证，适合里程碑对照，不适合每次提交的 CI。

---

## 11. “无图形化”的类 Simulink 工作流

即使不做 GUI，也可以在 VS Code 里获得接近 Simulink 的体验：

| 需求 | 做法 |
|---|---|
| 看波形 | `analysis/plots.py` 统一保存 PNG/SVG；Jupyter 内联显示 |
| 看中间变量 | 控制器/观测器输出 `debug` 字典，记录到 HDF5 |
| 调参数 | YAML + CLI 覆盖；Jupyter 小范围交互 |
| 批量跑 | `mcsim sweep`，多进程/Joblib |
| 对比方案 | 同一场景跑多配置，叠加曲线 + 指标表 |
| 测试台架 | pytest fixture：`run_scenario(...)` |
| 数据检查 | pandas 表 + 指标 JSON；必要时 Plotly 交互 |
| 报告 | 自动生成 Markdown/HTML，含配置、指标、图 |
| 可选 GUI | Streamlit/Plotly 做参数面板和实时曲线；不做方块图编辑 |

一个可选的 Streamlit 面板：

```python
# app.py（后期可选）
import streamlit as st
from mcsim.scenarios import run_scenario

st.title("PMSM FOC Simulation")
kp = st.slider("speed Kp", 0.0, 1.0, 0.1)
result = run_scenario("speed_step", overrides={"control.speed_kp": kp})
st.line_chart(result.data[["speed_ref", "speed_rpm"]])
st.json(result.metrics)
```

> 这只是“参数仪表盘”，不是 Simulink 替代品。核心验证仍然靠 pytest 和批处理。

---

## 12. 实施路线（按每天约 2 小时估算）

### 阶段 0：环境与约定（2～3 天）

产出：

- `sim/` 工程骨架、`pyproject.toml`、VS Code 配置
- 符号/单位/正方向约定文档（可并入本文件）
- Clarke/Park、角度归一化、SVPWM 的单元测试
- 参数 dataclass 与 YAML 加载

验收：

- `pytest` 全绿
- 变换往返误差 < 1e-12（float64）
- 已知 SVPWM 矢量与解析值一致

### 阶段 1：PMSM 开环模型（约 1 周）

产出：

- SPMSM 的 dq/αβ 模型
- 平均电压逆变器 + SVPWM
- 开环电压/电流阶跃、反电动势、转矩测试
- 与解析解/Simulink 对照

验收：

- RL 阶跃与解析解误差 < 1%
- 堵转转矩公式误差 < 1%
- 步长减半结果收敛
- 能量平衡合理

### 阶段 2：有感双闭环（约 1 周）

产出：

- 离散电流环、速度环、解耦、限幅、抗饱和
- 速度/电流阶跃、负载扰动场景
- 自动指标与曲线报告

验收：

- 电流环/速度环达到示例指标
- 限幅时不发散、不长期饱和
- 参数扫描能自动出表

### 阶段 3：观测器离线回放（约 1～2 周）

产出：

- 统一 Observer 接口
- Luenberger、SMO + PLL
- 录波/回放工具
- 角度/速度误差统计

验收：

- 固定转速下观测器收敛
- 角度 RMSE 达到设定目标
- 参数失配下不崩溃
- 低速时能正确置无效/切换

### 阶段 4：无感闭环（约 1～2 周）

产出：

- I/f 启动、观测器切换、状态机
- 无感速度阶跃、负载扰动、正反转
- 故障保护与诊断记录

验收：

- 冷启动成功
- 切换无大冲击
- 正反转过零稳定
- 最低稳定转速达到目标

### 阶段 5：BLDC 六步与 FOC 对比（约 1 周）

产出：

- BLDC 相变量模型、Hall/换相表、BEMF 过零
- 六步换相控制
- 与正弦 FOC 的转矩脉动/效率对比

验收：

- Hall 序列/转向正确
- 换相逻辑与过零延迟正确
- 六步和 FOC 的差异符合物理预期

### 阶段 6：高级扩展（按需）

- 开关级逆变器、死区、器件压降
- EKF、HFI、弱磁、MTPA
- C/C++ 移植与 Python/C 等价测试
- FMU/Simulink 联合仿真
- HIL/台架

> **不要跳过阶段 1～4 直接做 HFI/EKF。** 观测器的许多“算法问题”其实是角度约定、延迟、电压重构和电流噪声问题。

---

## 13. 主要风险与对策

| 风险 | 表现 | 对策 |
|---|---|---|
| 符号/单位混乱 | 角度差 90°/180°，正转正常反转飞车 | 统一约定 + 变换往返测试 + 已知矢量测试 |
| 采样/延迟未建模 | 仿真带宽虚高，实物振荡 | 显式一拍延迟 + ZOH + 离散稳定性分析 |
| 数值积分不稳定 | 电流爆炸/NaN | 精确 ZOH、RK4、小步长、步长收敛测试 |
| 观测器“作弊” | 用真实角度做控制，仍称无感 | 控制器只用 `theta_hat`；真实角度只做评估 |
| 低速观测器不可用 | SMO 在零速附近乱跳 | I/f/HFI + 置信度 + 切换策略 |
| 参数失配 | 负载/高速时角度误差大 | ±30% 扫描、鲁棒性测试、在线辨识（后期） |
| 纯 Python 太慢 | 长场景/蒙特卡洛跑不动 | 多速率、精确 ZOH、向量化、Numba/C++ 热点 |
| 模型保真度不足 | 仿真通过，台架失败 | L1→L2→L3 逐级加非理想；与实测/Simulink 对照 |
| 代码无法移植 | Python 能跑，C 写不出来 | 控制/观测纯函数化、float32 测试、C 等价测试 |
| 过度造框架 | 大量时间花在“仿真引擎” | 不造 GUI/方块图引擎；先跑通最小闭环 |
| 结果不可复现 | 每次曲线不同 | 固定种子、配置哈希、版本记录 |
| 数据膨胀 | 结果目录巨大 | 抽点记录、HDF5 压缩、结果不入库 |

---

## 14. 推荐的最小可行产品（MVP）

### 14.1 MVP 范围

- 电机：SPMSM，`Ld=Lq`，常数 `psi_f`，线性磁路
- 逆变器：平均电压 + SVPWM，理想母线
- 控制：有感双闭环（电流环 + 速度环），`id*=0`
- 观测器：SMO + PLL（先离线回放，再闭环）
- 场景：电流阶跃、速度阶跃、负载扰动、无感启动
- 测试：变换/SVPWM/PI/PLL/观测器单元测试 + 4 个闭环场景
- 输出：指标 JSON + 曲线 PNG + Markdown 报告

### 14.2 MVP 不做什么

- 不做开关级逆变器
- 不做 HFI/EKF/弱磁
- 不做 BLDC 六步
- 不做 GUI
- 不做代码生成
- 不做实时 HIL

### 14.3 MVP 完成标准

1. 同一配置重复运行，指标在容差内一致；
2. 电流/速度阶跃达到示例指标；
3. 无感从 I/f 切换到 SMO+PLL 后稳定运行；
4. 参数 ±30% 不失稳；
5. 所有结果有配置、版本、曲线和指标；
6. 关键算法可以逐行解释并准备 C 移植。

---

## 15. 下一步开始前需要确认的信息

这些信息会直接影响模型参数、观测器选择和验收指标：

1. **电机类型与参数**：SPMSM / IPMSM / BLDC？`p`、`Rs`、`Ld`、`Lq`、`psi_f`、`J`、`B`、额定电压/电流/转速。
2. **传感器配置**：编码器、Hall、无感？无感需要覆盖的最低转速和启动方式。
3. **功率级**：母线电压、开关频率、死区、电流采样方式（单电阻/双电阻/三电阻）。
4. **现有模型**：`mc_foc.slx` 的参数和结果是否可作为黄金参考？是否有实测波形？
5. **目标 MCU**：STM32G4 / 其他？是否需要 float32/定点？是否要求代码生成？
6. **交互方式**：Jupyter + 命令行是否足够，还是需要 Streamlit 面板？
7. **优先级**：先 PMSM 无感，还是先 BLDC 六步？是否必须做 HFI/EKF？

---

## 16. 最终建议

1. **把 Python 定位为“算法验证台”而不是“Simulink 克隆”**：用代码、配置、pytest 和报告替代方块图，效率更高。
2. **先建立可信的 plant 和时序**：平均逆变器 + 离散双闭环 + 一拍延迟，比一上来做开关级更重要。
3. **观测器验证必须“离线回放 + 无感闭环 + 故障场景”三件套**，不能只用一条漂亮的角度曲线。
4. **控制/观测算法从第一天就保持可移植**：纯函数、显式状态、SI 单位、float32 测试，为后续 C 移植留路。
5. **保留 Simulink 作为黄金参考**：不是非此即彼；用同一工况对比，能快速发现约定和缩放错误。
6. **按阶段交付**：MVP 先跑通 SPMSM 有感 + SMO/PLL 无感，再扩展 BLDC、HFI、EKF、开关级和 HIL。

> 一句话总结：**Python 完全可以做电机控制算法仿真和验证，关键不是“找个库”，而是把时序、约定、模型分层和自动化测试做对。**

---

## 附录 A：相关笔记

- [PMSM 矢量控制系统模型和 MATLAB 仿真](PMSM矢量控制系统模型和MATLAB仿真/PMSM矢量控制系统模型和MATLAB仿真.md)
- [SVPWM](FOC与算法/SVPWM.md)
- [Average-Value Inverter（平均电压逆变器）模块详解](<FOC与算法/Average-Value Inverter(平均电压逆变器)模块详解.md>)
- [Surface Mount PMSM 模块详解](FOC与算法/Surface Mount PMSM模块详解.md)
- [无感 FOC 估算方法详解：SMO、PLL、HFI](FOC与算法/无感FOC估算方法详解_SMO_PLL_HFI.md)
- [龙伯格观测器](FOC与算法/龙伯格观测器/龙伯格观测器.md)
- [电流环 PI 参数整定（IMC）](<PI参数整定/电流环PI参数整定(IMC).md>)
- [转速环 PI 参数整定](PI参数整定/转速环PI参数整定.md)
- [mc_foc 调试分析报告](mc_foc_调试分析报告.md)

## 附录 B：最小闭环伪代码

下面只表达数据流和时序，不是完整可运行程序：

```python
# 每个控制周期 Ts 执行
# 1) 采样（只使用当前可获得的量）
i_abc = sensors.read_currents()
# 若编码器输出机械角，必须乘极对数并取模；不要直接拿机械角做 Park
theta_enc = wrap_pi(plant.pole_pairs * sensors.read_mechanical_angle())
omega_enc = sensors.read_mechanical_speed()   # rad/s，机械角速度
i_ab = clarke(i_abc)

# 2) 观测器：只用上一拍实际作用的电压
obs = observer.update(v_ab_applied_prev, i_ab, Ts)
theta_hat, omega_e_hat, omega_m_hat = obs.theta_e, obs.omega_e, obs.omega_m
valid, confidence = obs.valid, obs.confidence

# 3) 坐标变换使用“控制器实际相信的角度”
theta_ctrl = theta_hat if sensorless else theta_enc
omega_m_ctrl = omega_m_hat if sensorless else omega_enc
omega_e_ctrl = plant.pole_pairs * omega_m_ctrl
i_dq = park(i_ab, theta_ctrl)

# 4) 速度环（降频执行，内部用机械角速度 rad/s）
if k % n_speed == 0:
    speed_ref = profile(k * Ts)                 # rad/s，机械角速度
    iq_ref = speed_pi.update(speed_ref - omega_m_ctrl, Ts * n_speed)
    iq_ref = clamp(iq_ref, -i_max, i_max)
id_ref = 0.0

# 5) 电流环 + 解耦 + 电压限幅
v_dq_pi = current_pi.update(np.array([id_ref, iq_ref]) - i_dq, Ts)
v_dq = v_dq_pi + decouple(i_dq, omega_e_ctrl)
v_dq = limit_voltage_vector(v_dq, v_max)

# 6) 反 Park + SVPWM
v_ab = inv_park(v_dq, theta_ctrl)
duty = svpwm(v_ab, vdc)

# 7) 逆变器 + 电机（延迟一拍应用）
v_abc_applied = inverter.apply(duty_prev, vdc)
plant.integrate(v_abc_applied, load_torque, dt=Ts)
v_ab_applied_prev = clarke(v_abc_applied)[:2]
duty_prev = duty

# 8) 记录真实值与估计值，真实角度只用于评估
logger.record(t, plant.theta_e, theta_hat, plant.omega_m, omega_m_hat, i_dq, v_dq)
```

> 注意：上面把“延迟一拍”写在逆变器输入上，实际代码中应把 `duty_prev` 和 `v_ab_applied_prev` 的状态显式保存；不要用当前 `duty` 同时驱动 plant 和观测器，否则时序不真实。

## 附录 C：术语表

| 术语 | 含义 |
|---|---|
| FOC | Field-Oriented Control，磁场定向控制 |
| SVPWM | Space Vector PWM，空间矢量脉宽调制 |
| SPMSM | 表贴式永磁同步电机 |
| IPMSM | 内置式永磁同步电机 |
| BLDC | 无刷直流电机（梯形反电动势） |
| SMO | Sliding Mode Observer，滑模观测器 |
| PLL | Phase-Locked Loop，锁相环 |
| HFI | High-Frequency Injection，高频注入 |
| EKF | Extended Kalman Filter，扩展卡尔曼滤波 |
| MTPA | Maximum Torque Per Ampere，最大转矩电流比 |
| ZOH | Zero-Order Hold，零阶保持 |
| HIL | Hardware-in-the-Loop，硬件在环 |
| FMU | Functional Mock-up Unit，功能模型单元 |
| IMC | Internal Model Control，内模控制 |
