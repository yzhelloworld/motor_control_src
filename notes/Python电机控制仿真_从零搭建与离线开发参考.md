# Python 电机控制仿真：从零搭建环境与离线开发参考

> **用途**：这是一份可以脱离 AI、对照执行的“环境 + 开发 + 排错 + 离线准备”参考手册。
>
> **目标**：在一台 Windows 电脑上，从空白目录开始，搭建 `sim_tutorial` 工程，运行 PMSM FOC、SMO/PLL 无感观测和参数扫描，并能根据测试结果定位问题。
>
> **配套代码**：[`sim_tutorial/`](../sim_tutorial/README.md)
>
> **配套教程**：[Python电机控制仿真实战教程](Python电机控制仿真实战教程.md)
>
> **逐 Lab 操作**：[Python电机控制仿真_逐步骤操作手册](Python电机控制仿真_逐步骤操作手册.md)
>
> **Python 语法**：[Python语法与编程方法_面向电机控制仿真](Python语法与编程方法_面向电机控制仿真.md)（只讲当前工程用到的语法）
>
> **验证环境**：Windows 10/11、Python 3.12、VS Code、PowerShell、NumPy 2.5.5、Matplotlib 3.11.2、pytest 9.2.0。文中输出是实际运行结果；小版本差异不会改变结论。

---

## 0. 先看怎么用这份文档

### 0.1 三种使用场景

| 你的情况 | 先看 |
|---|---|
| 第一次装环境 | 第 1 章，按顺序执行 |
| 想从空目录写代码 | 第 2 章，按文件顺序开发 |
| 已经能跑，想验收 | 第 3 章 |
| 遇到报错 | 第 5 章 |
| 要在无网络电脑上复现 | 第 6 章 |
| 没有 AI，自己排查 | 第 7 章 |
| 想换真实电机参数 | 第 4 章 |

### 0.2 最终你会得到什么

```text
sim_tutorial/
├─ .venv/                 # 本工程的 Python 环境（不提交 Git）
├─ src/mcsim/             # 仿真库
├─ scripts/step01~06.py   # 每一步的运行入口
├─ tests/                 # 12 个自动测试
└─ results/               # PNG / JSON / CSV
```

能运行：

```powershell
python -m pytest -q
python scripts/step04_sensored.py
python scripts/step05_sensorless.py
python scripts/step06_sweep.py
```

### 0.3 一个重要的心态

Python 环境和 C 工具链的差异主要在这里：

```text
C：编译器 + 系统库 + 工程 Makefile
Python：Python 解释器 + 工程自己的 .venv + pyproject.toml
```

- `.venv` 是**每个工程自己的库目录**；
- 新建 `.venv` 后需要安装一次依赖；
- 同一个工程以后只需要激活，不需要重复安装；
- 修改 `src/mcsim` 代码通常也不需要重装（因为用了 `-e` 可编辑安装）。

---

## 1. 环境搭建（联网一次）

### 1.1 软件清单

| 软件 | 用途 | 建议 |
|---|---|---|
| Windows 10/11 64 位 | 操作系统 | 任意近期版本 |
| Python 3.12.x 64 位 | 运行仿真 | 从 python.org 安装 |
| VS Code | 编辑/调试 | 最新稳定版 |
| VS Code Python 扩展 | 运行/调试/解释器 | `ms-python.python` |
| Pylance | 类型提示/跳转 | `ms-python.vscode-pylance` |
| Jupyter 扩展 | 可选，交互实验 | `ms-toolsai.jupyter` |
| Ruff | 格式化/静态检查 | `charliermarsh.ruff` |
| Git | 版本管理 | 可选但建议 |
| uv | 更快的环境/包管理 | 可选 |

**不需要**：MATLAB/Simulink、Anaconda、CUDA、PyTorch、Visual Studio C++ 工作负载。

### 1.2 安装 Python

1. 打开 <https://www.python.org/downloads/windows/>；
2. 下载 **Python 3.12.x Windows installer (64-bit)**；
3. 安装时勾选：
   - **Add python.exe to PATH**
   - **Install for all users**（可选）
4. 重开 PowerShell，验证：

```powershell
py -3.12 --version
py -3.12 -c "import sys; print(sys.executable)"
```

期望看到 `Python 3.12.x`，以及类似：

```text
C:\Users\你的用户名\AppData\Local\Programs\Python\Python312\python.exe
```

> 如果 `python` 打开 Microsoft Store，不要用它；统一用 `py -3.12`，或者在 Windows 设置里关闭“应用执行别名”。

### 1.3 安装 VS Code 和扩展

安装 VS Code 后，在 PowerShell 执行：

```powershell
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension ms-toolsai.jupyter
code --install-extension charliermarsh.ruff
```

可选：

```powershell
code --install-extension usernamehw.errorlens
```

### 1.4 获取工程

如果已经有仓库：

```powershell
cd D:\yzhelloworld_github\motor_control_src
```

确认目录存在：

```powershell
Test-Path .\sim_tutorial
```

应返回 `True`。

如果要从别的位置复制，复制整个 `sim_tutorial` 目录和 `notes` 目录；**不要复制 `.venv`**，到新机器重新创建。

### 1.5 创建虚拟环境

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
py -3.12 -m venv .venv
```

这会创建：

```text
sim_tutorial\.venv\
├─ Scripts\
│  ├─ python.exe
│  ├─ Activate.ps1
│  └─ ...
└─ Lib\site-packages\
```

此时 `.venv` 是空的，只有 pip 等基础工具，没有 NumPy/pytest。

### 1.6 解决 PowerShell 激活错误

如果在 VS Code 终端执行：

```powershell
.\.venv\Scripts\Activate.ps1
```

出现：

```text
无法加载文件 ...\Activate.ps1，因为在此系统上禁止运行脚本。
PSSecurityException
```

这是 **PowerShell 执行策略**，不是 Python 环境坏了。

#### 方案 A：修改当前用户策略（推荐）

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

提示确认时输入 `Y`。然后：

```powershell
.\.venv\Scripts\Activate.ps1
```

成功时提示符前会出现：

```text
(.venv) PS D:\...\sim_tutorial>
```

#### 方案 B：只对当前终端临时放行

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

只对当前窗口有效；关闭窗口后恢复原策略。

#### 方案 C：不激活，直接使用 venv 的 python

这是最稳的兜底：

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\step04_sensored.py
```

不需要 `Activate.ps1`，也不会受执行策略影响。

#### 如果仍然被禁止

查看策略来源：

```powershell
Get-ExecutionPolicy -List
```

如果 `MachinePolicy` 或 `UserPolicy` 显示 `Restricted`，说明是公司/系统组策略，当前用户改不了。此时用方案 C，或者在 VS Code 中把默认终端改成 Command Prompt：

```powershell
cmd
.venv\Scripts\activate.bat
```

### 1.7 安装依赖（每个新 venv 只做一次）

先确认已经激活，或者直接使用 `.venv\Scripts\python.exe`：

```powershell
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

说明：

- `-e`：editable，修改 `src/mcsim` 后不需要重装；
- `.[dev]`：安装当前工程及 `pyproject.toml` 中的开发依赖（pytest）；
- `python -m pip` 比直接 `pip` 更可靠，能确保装进当前解释器。

安装成功后会包含：

```text
numpy
matplotlib
pytest
mcsim-tutorial
```

### 1.8 解决 `pytest` 找不到

如果激活后执行：

```powershell
pytest -q
```

出现：

```text
pytest : 无法将“pytest”项识别为 cmdlet、函数、脚本文件或可运行程序的名称。
```

通常是因为：

- 只创建了 `.venv`，还没执行 `python -m pip install -e ".[dev]"`；
- 或者 VS Code 终端用的不是 `.venv` 的解释器。

先安装：

```powershell
python -m pip install -e ".[dev]"
```

然后推荐统一用：

```powershell
python -m pytest -q
```

这样不依赖 `pytest.exe` 是否在 PATH 里。

### 1.9 VS Code 选择解释器

1. 用 VS Code 打开 `sim_tutorial` 文件夹；
2. `Ctrl+Shift+P`；
3. `Python: Select Interpreter`；
4. 选择：

```text
sim_tutorial\.venv\Scripts\python.exe
```

终端和编辑器使用同一个解释器，能避免大部分“我明明装了却 import 不到”的问题。

### 1.10 第一次验证

```powershell
python -m pytest -q
```

预期：

```text
............                                                             [100%]
12 passed in ...s
```

运行第一张图：

```powershell
python scripts/step01_rl.py
```

预期：

```text
exact final: 1.434720 A
euler final: 1.434720 A
rk4   final: 1.434720 A
euler max error: 2.171e-03 A
rk4   max error: 2.002e-11 A
saved results\rl_step.png
```

打开 `results\rl_step.png`，应看到三条电流曲线。

### 1.11 日常使用（不需要重复安装）

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python scripts/step04_sensored.py
```

| 操作 | 是否要重新安装 |
|---|---|
| 重新打开终端 | 否，只激活 |
| 修改 `src/mcsim` 代码 | 否（editable 安装） |
| 新增一个 `.py` 文件 | 否 |
| 新建另一个工程的 `.venv` | 是，装该工程依赖 |
| 删除 `.venv` 后重建 | 是 |
| 修改 `pyproject.toml` 的依赖 | 是，重新 `pip install -e ".[dev]"` |
| 换电脑/重新 clone | 是 |

---

## 2. 从零开发代码

这一章假设你想自己创建文件，而不是直接用配套工程。**代码文件在 `sim_tutorial` 中已经完整存在**，可以边看边写。

### 2.1 创建目录

```powershell
cd D:\yzhelloworld_github\motor_control_src
mkdir sim_tutorial
cd sim_tutorial
mkdir src\mcsim
mkdir scripts
mkdir tests
mkdir results
```

### 2.2 先写 `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "mcsim-tutorial"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "numpy>=1.26",
  "matplotlib>=3.8",
]

[project.optional-dependencies]
dev = ["pytest>=8"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = "-ra"
```

### 2.3 创建包入口

新建 `src/mcsim/__init__.py`：

```python
"""Minimal PMSM FOC simulation tutorial package."""

from .params import PMSMParams

__all__ = ["PMSMParams"]
```

> 这时 `params.py` 还不存在，直接 import 会失败。先创建 `params.py`，或者暂时把 `__init__.py` 留空。

### 2.4 按顺序开发文件

| 顺序 | 文件 | 先实现什么 | 验证命令 |
|---:|---|---|---|
| 1 | `src/mcsim/params.py` | 参数 dataclass + 校验 + `Ts` | `python -c "from mcsim.params import PMSMParams; print(PMSMParams())"` |
| 2 | `src/mcsim/transforms.py` | Clarke/Park/反变换/角度取模 | `python -m pytest tests/test_transforms.py -q` |
| 3 | `src/mcsim/svpwm.py` | SVPWM + 平均逆变器 | `python -m pytest tests/test_svpwm.py -q` |
| 4 | `src/mcsim/pmsm.py` | αβ 模型 + RK4 | `python -m pytest tests/test_pmsm.py -q` |
| 5 | `src/mcsim/pi.py` | 离散 PI + 抗饱和 | 同上 |
| 6 | `src/mcsim/observers.py` | SMO + PLL | 先单独构造，不接闭环 |
| 7 | `src/mcsim/foc.py` | 有感/无感 FOC 主循环 | `python scripts/step04_sensored.py` |
| 8 | `src/mcsim/plots.py` | 波形保存 | 生成 PNG |
| 9 | `scripts/step0*.py` | 每一步入口 | 依次运行 |
| 10 | `tests/` | 单元/闭环测试 | `python -m pytest -q` |

> `foc.py` 顶部会 import `SmoPll`，所以从零写时先创建 `observers.py`，哪怕先放一个空类。

### 2.5 各文件的职责与关键代码

#### 2.5.1 `params.py`

职责：集中管理电机/逆变器参数，避免魔法数。

关键字段：

```python
pole_pairs, Rs_ohm, Ld_h, Lq_h, psi_f_wb,
J_kg_m2, B_Nm_s, Vdc_v, fsw_hz, i_max_a,
speed_ref_rpm, load_torque_nm
```

关键属性：

```python
@property
def Ts(self) -> float:
    return 1.0 / self.fsw_hz
```

要点：

- 名字带单位；
- 内部统一 SI；
- `__post_init__` 做范围校验；
- 角度内部用 rad，rpm 只在显示/给定转换。

#### 2.5.2 `transforms.py`

实现：

```text
clarke(iabc)      -> [i_alpha, i_beta]
inv_clarke(iab)   -> [ia, ib, ic]
park(iab, theta)  -> [id, iq]
inv_park(idq, theta) -> [i_alpha, i_beta]
wrap_pi(angle)
```

公式：

```text
iα = 2/3 (ia - 0.5 ib - 0.5 ic)
iβ = (ib - ic) / √3

id =  iα cosθ + iβ sinθ
iq = -iα sinθ + iβ cosθ
```

第一组测试必须先过，否则后面都会错。

#### 2.5.3 `svpwm.py`

实现：

```python
def svpwm(vab, vdc):
    vabc = inv_clarke(vab)
    offset = -(vabc.max() + vabc.min()) / 2.0
    duty = 0.5 + (vabc + offset) / vdc
    return np.clip(duty, 0.0, 1.0)

def inverter_average(duty, vdc):
    vabc = vdc * (duty - duty.mean())
    return clarke(vabc)
```

要点：

- `vab` 是相电压，不是线电压；
- 输出是占空比，不是电压；
- 平均逆变器用于 L1 模型；
- 最大线性相电压幅值约 `Vdc/√3`。

#### 2.5.4 `pmsm.py`

状态：

```text
x = [i_alpha, i_beta, omega_m, theta_m]
```

关键方程：

```text
theta_e = p * theta_m
omega_e = p * omega_m
e_alpha = -psi_f * omega_e * sin(theta_e)
e_beta  =  psi_f * omega_e * cos(theta_e)
di_alpha/dt = (v_alpha - Rs*i_alpha - e_alpha) / Ld
di_beta/dt  = (v_beta  - Rs*i_beta  - e_beta ) / Lq
Te = 1.5*p*(psi_f*iq + (Ld-Lq)*id*iq)
domega_m/dt = (Te - TL - B*omega_m) / J
dtheta_m/dt = omega_m
```

`rk4_step` 执行四次斜率计算。开环验证：

```powershell
python scripts/step03_open_loop.py
```

预期：

```text
final speed: 238.24 rpm
final iq: 0.002 A
```

#### 2.5.5 `pi.py`

关键顺序：

1. 积分累加；
2. 计算 `p + i`；
3. 输出限幅；
4. 饱和时把积分拉回。

```python
def update(self, error):
    self.integ += self.ki * self.dt * error
    p = self.kp * error
    u = p + self.integ
    if u > self.hi:
        self.integ = self.hi - p
    elif u < self.lo:
        self.integ = self.lo - p
    return float(max(self.lo, min(self.hi, p + self.integ)))
```

#### 2.5.6 `observers.py`

`SmoPll` 的顺序：

1. 电流滑模观测器；
2. 低通提取 `e_hat`；
3. PLL 提取角度/速度；
4. LPF 相位补偿；
5. 速度低通。

关键点：

- 观测器输入必须是 `vab_applied`，不是当前指令；
- PLL 误差符号与反电动势定义绑定；
- 低速时 `e_norm` 太小，`valid=False`；
- 本教程只做正转；反转要额外处理符号/180°。

#### 2.5.7 `foc.py`

每一拍顺序：

```text
采样 i_alpha/i_beta、theta
  → 观测器（无感时）
  → 选择控制角度
  → 速度环（1 kHz）
  → Park
  → 电流 PI（20 kHz）
  → d/q 解耦
  → 电压矢量限幅
  → 反 Park
  → SVPWM
  → plant 用上一拍电压积分
  → 本拍占空比留到下一拍
  → 记录
```

关键：**一拍延迟**。

#### 2.5.8 `plots.py`

- `plot_sensored`：速度、id/iq、vd/vq；
- `plot_sensorless`：真实/估计速度、角度误差、电流、valid；
- 使用 `matplotlib.use("Agg")` 保存 PNG，不弹窗。

#### 2.5.9 `scripts/step0*.py`

| 脚本 | 作用 |
|---|---|
| `step01_rl.py` | RL 电路，理解积分/步长 |
| `step02_transforms.py` | 打印变换/SVPWM 数值 |
| `step03_open_loop.py` | PMSM 固定 q 轴电压开环 |
| `step04_sensored.py` | 有感 FOC |
| `step05_sensorless.py` | SMO/PLL 无感热切换 |
| `step06_sweep.py` | 负载参数扫描 |

### 2.6 每完成一个模块就测试

```powershell
python -m pytest tests/test_transforms.py -q
python -m pytest tests/test_svpwm.py -q
python -m pytest tests/test_pmsm.py -q
python -m pytest tests/test_closed_loop.py -q
```

全部：

```powershell
python -m pytest -q
```

预期 12 passed。

---

## 3. 运行与验收

### 3.1 运行顺序

```powershell
python scripts/step01_rl.py
python scripts/step02_transforms.py
python scripts/step03_open_loop.py
python scripts/step04_sensored.py
python scripts/step05_sensorless.py
python scripts/step06_sweep.py
```

### 3.2 基准结果

#### 有感 FOC

```text
final_speed_rpm: 1000.0
max_id_a: 0.0053
max_iq_a: 1.0447
final_iq_a: 0.4254
min_speed_after_load_rpm: 983.2
has_nan: false
```

#### 无感 SMO + PLL

```text
final_speed_rpm: 1000.37
angle_rmse_deg: 2.55
max_angle_error_deg: 6.13
min_speed_after_load_rpm: 945.2
invalid_samples_after_switch: 0
has_nan: false
```

#### 参数扫描

```text
load=0.00 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.005 A
load=0.05 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.005 A
load=0.10 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.006 A
```

### 3.3 验收清单

- [ ] 12 个测试通过；
- [ ] `results/rl_step.png` 存在；
- [ ] `results/open_loop.png` 存在，最终约 238 rpm；
- [ ] `results/sensored.png` 存在，稳态约 1000 rpm；
- [ ] `results/sensorless.png` 存在，角度误差约几度；
- [ ] `results/sweep.csv` 存在，无 NaN；
- [ ] 电流/电压在限幅内；
- [ ] 能解释一拍延迟、解耦、抗饱和。

---

## 4. 替换真实电机参数

编辑 `src/mcsim/params.py`。

| 参数 | 来源 |
|---|---|
| `pole_pairs` | 铭牌/反电动势周期；是极对数，不是极数 |
| `Rs_ohm` | 万用表/毫欧计，注意线电阻/相电阻 |
| `Ld_h`, `Lq_h` | LCR/厂家数据；SPMSM 可近似相等 |
| `psi_f_wb` | 厂家 `Ke` 或反电动势辨识 |
| `J_kg_m2` | 厂家/加速实验，含负载折算 |
| `B_Nm_s` | 自由停车实验；不确定先取很小 |
| `Vdc_v` | 实际母线电压 |
| `fsw_hz` | 实际 PWM 频率 |
| `i_max_a` | 传感器/功率级/电机允许值的最小值 |
| `speed_ref_rpm` | 先低转速，不要直接高速 |

步骤：

1. 备份原 `params.py`；
2. 填写参数；
3. 低转速、空载跑 `step04`；
4. 看 `max_iq_a`、`max_voltage_v` 是否远离限幅；
5. 逐步提高转速/负载；
6. 有感稳定后再跑 `step05`；
7. 记录波形和最终参数。

**安全**：仿真参数错只是曲线错；真实硬件参数错可能过流。不要把示例参数直接上功率板。

---

## 5. 已遇到问题与解决方法

### 5.1 `Activate.ps1` 被禁止运行

**现象**：

```text
无法加载文件 ...\Activate.ps1，因为在此系统上禁止运行脚本。
PSSecurityException
```

**原因**：PowerShell 执行策略为 Restricted。

**解决**：

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

或只对当前终端：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

或直接：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**如果组策略锁定**：`Get-ExecutionPolicy -List` 查看 `MachinePolicy/UserPolicy`；被锁时用直接 python 路径或 `cmd + activate.bat`。

### 5.2 `pytest` 无法识别

**现象**：

```text
pytest : 无法将“pytest”项识别为 cmdlet、函数、脚本文件或可运行程序的名称。
```

**原因**：虚拟环境已激活，但依赖还没安装，或终端不是 `.venv`。

**解决**：

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
```

之后统一用 `python -m pytest`，不要依赖 `pytest.exe` 的 PATH。

### 5.3 `python` 打开 Microsoft Store

**原因**：Windows 的 App Execution Alias。

**解决**：

```powershell
py -3.12 --version
```

或在“设置 → 应用 → 应用执行别名”关闭 Python 的别名。

### 5.4 `ModuleNotFoundError: mcsim`

**原因**：

- 当前目录不是 `sim_tutorial`；
- 没有执行 `pip install -e .`；
- VS Code 解释器不是 `.venv`。

**解决**：

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -c "import mcsim; print(mcsim.__file__)"
```

最后一行应指向 `sim_tutorial\src\mcsim\__init__.py`。

### 5.5 `pip install` 失败/很慢

可能原因：

- 网络/代理；
- 公司 SSL 拦截；
- 包版本与 Python 不匹配；
- 没有在虚拟环境中。

先确认：

```powershell
python -c "import sys; print(sys.executable)"
python -m pip --version
```

如果只是慢，可以换网络/代理。离线安装见第 6 章。

### 5.6 VS Code 运行结果和终端不一致

检查：

1. 右下角解释器是否是 `.venv`；
2. 终端是否在同一目录；
3. 运行的是不是同一个文件；
4. 是否保存了文件。

### 5.7 中文路径/编码问题

建议：

- 工程路径短、纯英文；
- 文件 UTF-8；
- PowerShell 用 UTF-8；
- 不要放 OneDrive 同步目录。

### 5.8 图片没有生成

检查：

- 当前目录是否 `sim_tutorial`；
- 脚本是否正常结束；
- `results` 目录是否存在（脚本会自动建）；
- Matplotlib 是否用了 `Agg`；
- 是否调用了 `savefig`。

### 5.9 测试失败

先看：

1. 失败的是哪个测试；
2. 断言左边/右边差多少；
3. 是符号、缩放、角度，还是数值精度；
4. 只改一个地方，再跑。

不要一次改五个参数。

---

## 6. 离线准备与迁移

### 6.1 “离线”要先准备什么

如果目标电脑**完全没有网络**，需要提前在联网电脑准备：

1. Python 3.12 安装包；
2. VS Code 安装包；
3. VS Code 扩展 VSIX（Python、Pylance、Jupyter、Ruff）；
4. 项目源码（`sim_tutorial` + `notes`）；
5. Python wheel 包目录（numpy、matplotlib、pytest、setuptools、wheel 及依赖）。

### 6.2 在联网电脑下载 wheel

在 `sim_tutorial` 下：

```powershell
mkdir offline_wheels
python -m pip download --only-binary=:all: -d offline_wheels `
  numpy==2.5.5 matplotlib==3.11.2 pytest==9.2.0 setuptools wheel
```

> 版本可以用你实际验证过的版本；不指定版本则下载当前最新，离线机器上可能和文档略有差异。
>
> `pip download` 会同时下载这些包的依赖（如 pillow、contourpy、fonttools 等）。下载后检查 `offline_wheels` 里应有一批 `.whl` 文件。
>
> VSIX 获取：在 VS Code 扩展市场页面搜索扩展，使用 “Download Extension” 下载 `.vsix`；或者在联网机器上安装后，从扩展页面获取 VSIX。不要只复制 `%USERPROFILE%\.vscode\extensions` 目录，跨机器容易出问题。

把以下内容复制到 U 盘/移动硬盘：

```text
sim_tutorial/          # 代码、文档、pyproject
notes/                 # 教程、操作手册、本文件
offline_wheels/        # 依赖 wheel
Python-3.12.x-amd64.exe
VSCodeSetup-x64-*.exe
*.vsix                 # 扩展安装包
```

### 6.3 离线电脑安装

1. 安装 Python（勾选 Add to PATH）；
2. 安装 VS Code；
3. 安装 VSIX（在 `.vsix` 所在目录执行）：

   ```powershell
   Get-ChildItem *.vsix | ForEach-Object { code --install-extension $_.FullName }
   ```

4. 把 `sim_tutorial`、`notes` 和 `offline_wheels` 放到本地目录；建议 `offline_wheels` 放在 `sim_tutorial` 下；
5. 创建环境（如果激活报错，回到 5.1 用直接 python 路径）：

   ```powershell
   cd D:\...\sim_tutorial
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

6. 离线安装依赖：

   ```powershell
   python -m pip install --no-index --find-links=offline_wheels setuptools wheel
   python -m pip install --no-index --find-links=offline_wheels `
     --no-build-isolation -e ".[dev]"
   ```

   > 如果 `offline_wheels` 放在工程外，把 `--find-links` 改成实际相对路径，例如 `..\offline_wheels`。

7. 验证：

   ```powershell
   python -m pytest -q
   python scripts/step04_sensored.py
   ```

### 6.4 离线安装注意事项

- 必须使用**同平台、同 Python 版本**的 wheel（如 `cp312-win_amd64`）；
- `pip download` 在 Windows + Python 3.12 上执行，才能下载到对应 wheel；
- 如果目标机是 32 位 Python/不同 Python 版本，需要重新下载对应 wheel；
- 不建议直接复制 `.venv`：里面可能有绝对路径、不同机器/用户名/路径会导致问题；
- 如果只是“没有 AI”但仍有网络，按第 1 章正常安装即可，不需要第 6 章。

### 6.5 离线包检查清单

- [ ] Python 安装包；
- [ ] VS Code 安装包；
- [ ] Python/Pylance/Jupyter/Ruff VSIX；
- [ ] `offline_wheels/` 有 numpy、matplotlib、pytest、setuptools、wheel 及其依赖；
- [ ] `sim_tutorial` 完整；
- [ ] `notes` 完整；
- [ ] 目标机 Python 版本与 wheel 匹配；
- [ ] 能在离线机 `python -m pytest -q` 得到 12 passed。

---

## 7. 没有 AI 时怎么排查

### 7.1 固定检查顺序

不要一上来改算法，按层排查：

```text
1. 解释器对不对？
2. 包能不能 import？
3. 单元测试过不过？
4. 开环模型对不对？
5. 有感 FOC 稳不稳？
6. 无感观测器角度对不对？
7. 真实参数/硬件
```

### 7.2 四条命令定位环境

```powershell
Get-Location
python -c "import sys; print(sys.executable)"
python -m pip show mcsim-tutorial
python -m pytest --version
```

期望：

- 当前目录 `sim_tutorial`；
- 解释器 `.venv\Scripts\python.exe`；
- `mcsim-tutorial` 有版本和 Location；
- pytest 能打印版本。

### 7.3 最小复现

```powershell
python -c "from mcsim.transforms import clarke; import numpy as np; print(clarke(np.array([1.0,-0.5,-0.5])))"
```

应输出：

```text
[1. 0.]
```

如果这都失败，先不要看电机，先修环境/import。

### 7.4 分层验收

| 层 | 命令 | 通过标准 |
|---|---|---|
| 环境 | `python -m pytest --version` | 有版本 |
| import | `python -c "import mcsim"` | 无报错 |
| 变换 | `python -m pytest tests/test_transforms.py -q` | 3 passed |
| SVPWM | `python -m pytest tests/test_svpwm.py -q` | 3 passed |
| 电机 | `python -m pytest tests/test_pmsm.py -q` | 4 passed |
| 闭环 | `python -m pytest tests/test_closed_loop.py -q` | 2 passed |
| 有感 | `python scripts/step04_sensored.py` | 1000 rpm，id≈0 |
| 无感 | `python scripts/step05_sensorless.py` | 角度 RMSE < 5° |

### 7.5 日志/结果怎么收集

如果要求助别人，提供：

```text
1. 执行的完整命令
2. 当前目录
3. python -c "import sys; print(sys.executable)"
4. python -m pip show mcsim-tutorial
5. 完整 traceback
6. results/*.json
7. 改了哪些参数
```

不要只发一句“跑不出来”。

### 7.6 不要同时改多个东西

调试原则：

1. 先只改一个参数；
2. 记录改前/改后；
3. 测试；
4. 不行就改回；
5. 再改下一个。

---

## 8. 日常开发流程

### 8.1 每次开始

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

### 8.2 修改代码

1. 改 `src/mcsim/...`；
2. 跑对应测试；
3. 跑对应脚本；
4. 看 `results` 的 PNG/JSON；
5. 记录参数和结果。

### 8.3 新增依赖

```powershell
python -m pip install 包名
```

同时把它加入 `pyproject.toml` 的 `dependencies`，否则换机器会丢。

### 8.4 新增场景

1. 在 `foc.py` 增加参数/分支；
2. 在 `scripts` 增加入口；
3. 在 `tests` 增加断言；
4. 跑全量测试。

### 8.5 版本备份

```powershell
git status
git add sim_tutorial notes
git commit -m "add pmsm foc lab"
```

不要提交：

```text
.venv/
results/*.png
results/*.json
results/*.csv
__pycache__/
```

---

## 9. 复现清单

### 9.1 环境

- [ ] Python 3.12 安装；
- [ ] VS Code 安装；
- [ ] Python/Pylance/Ruff 扩展；
- [ ] 执行策略已处理；
- [ ] `.venv` 创建；
- [ ] `python -m pip install -e ".[dev]"` 成功；
- [ ] VS Code 解释器选对。

### 9.2 代码

- [ ] `pyproject.toml`；
- [ ] `src/mcsim/__init__.py`；
- [ ] `params.py`；
- [ ] `transforms.py`；
- [ ] `svpwm.py`；
- [ ] `pmsm.py`；
- [ ] `pi.py`；
- [ ] `observers.py`；
- [ ] `foc.py`；
- [ ] `plots.py`；
- [ ] `scripts/step01~06.py`；
- [ ] `tests/`。

### 9.3 验收

- [ ] 12 个测试通过；
- [ ] 有感 1000 rpm；
- [ ] 无感角度 RMSE < 5°；
- [ ] sweep CSV 无 NaN；
- [ ] 能解释一拍延迟/解耦/抗饱和；
- [ ] 能替换参数并记录结果。

---

## 附录 A：命令速查

```powershell
# 进入工程
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial

# 激活
.\.venv\Scripts\Activate.ps1

# 首次安装
python -m pip install -U pip
python -m pip install -e ".[dev]"

# 测试
python -m pytest -q
python -m pytest tests/test_transforms.py tests/test_svpwm.py -q
python -m pytest tests/test_pmsm.py -q
python -m pytest tests/test_closed_loop.py -q

# 运行
python scripts/step01_rl.py
python scripts/step02_transforms.py
python scripts/step03_open_loop.py
python scripts/step04_sensored.py
python scripts/step05_sensorless.py
python scripts/step06_sweep.py

# 查看结果
dir results
```

## 附录 B：测试矩阵

| 测试文件 | 数量 | 验证内容 |
|---|---:|---|
| `test_transforms.py` | 3 | Clarke/Park 往返、角度取模 |
| `test_svpwm.py` | 3 | 零矢量、线性区、平均逆变器 |
| `test_pmsm.py` | 4 | 堵转、反电动势、转矩、PI 抗饱和 |
| `test_closed_loop.py` | 2 | 有感速度跟踪、无感角度/速度 |
| **合计** | **12** | |

## 附录 C：文件与输出

| 路径 | 内容 |
|---|---|
| `results/rl_step.png` | RL 三种积分对比 |
| `results/open_loop.png` | PMSM 固定 q 轴电压 |
| `results/sensored.png` | 有感 FOC 速度/电流/电压 |
| `results/sensored_metrics.json` | 有感指标 |
| `results/sensorless.png` | 无感速度/角度/电流/valid |
| `results/sensorless_metrics.json` | 无感指标 |
| `results/sweep.csv` | 负载扫描 |

## 附录 D：常见术语

| 术语 | 含义 |
|---|---|
| FOC | 磁场定向控制 |
| SVPWM | 空间矢量 PWM |
| SPMSM | 表贴式永磁同步电机 |
| IPMSM | 内置式永磁同步电机 |
| SMO | 滑模观测器 |
| PLL | 锁相环 |
| ZOH | 零阶保持 |
| HIL | 硬件在环 |
| SIL | 软件在环 |

---

## 最后：离线时的“最小依赖”

如果只能记住一件事：

```text
工程 + .venv + pyproject.toml + 12 个测试 + results
```

- 工程代码在本仓库；
- `.venv` 在本机创建，不提交；
- 依赖版本在 `pyproject.toml`；
- 测试能证明环境/算法没坏；
- `results` 里的 JSON/CSV 是可对照的基准。

只要这五样在，即使没有 AI、没有网络（提前准备好 wheel），也可以按本文件重新搭建、运行和排查。
