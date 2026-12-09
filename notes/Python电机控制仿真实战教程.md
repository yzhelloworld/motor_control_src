# 从零实现 PMSM FOC 仿真：写给 C 程序员的 Python 实战教程

> **目标读者**：熟悉 C 语言、了解电机控制基本概念，但没有系统学过 Python 的工程师。
>
> **学习方式**：不需要先学完 Python。按本教程顺序复制代码、运行、改参数、看曲线；每节只引入当时需要的 Python 语法。
>
> **最终产出**：一套能运行的 PMSM FOC 仿真，包含：
>
> - 环境搭建与 VS Code 工作流
> - Python 最小必要知识（面向 C 程序员）
> - 从 RL 电路 → 坐标变换 → SVPWM → PMSM → 双闭环 FOC → 无感观测器的逐步实现
> - 单元测试、指标统计、批处理与波形输出
> - 后续扩展 BLDC 六步、HFI/EKF、C 移植的路线
>
> **配套文档**：[Python 电机控制系统仿真方案](Python电机控制系统仿真方案.md)（架构、工具选型、验证体系、风险分析）。
>
> **可运行工程**：[sim_tutorial](../sim_tutorial/README.md)
>
> **逐步骤操作手册**：[Python电机控制仿真_逐步骤操作手册](Python电机控制仿真_逐步骤操作手册.md)（每一步的命令、预期输出、验收和排错）
>
> **离线参考**：[Python电机控制仿真_从零搭建与离线开发参考](Python电机控制仿真_从零搭建与离线开发参考.md)（环境、开发顺序、已遇问题、离线安装、无 AI 排错）
>
> **Python 语法**：[Python语法与编程方法_面向电机控制仿真](Python语法与编程方法_面向电机控制仿真.md)（只讲当前工程用到的语法，C 程序员视角）
>
> **验证状态**：文中 S1 的 RL 仿真、S4 的完整有感 FOC、S5 的 SMO+PLL 无感示例均已在 Python 3.12 + NumPy 下实际运行；文中数值为示例参数下的实测结果。

> **现在就想跑**：
>
> ```powershell
> cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
> py -3.12 -m venv .venv
> .\.venv\Scripts\Activate.ps1
> pip install -e ".[dev]"
> pytest -q
> python scripts/step04_sensored.py
> python scripts/step05_sensorless.py
> ```
>
> 每一步的预期输出和排错见 [逐步骤操作手册](Python电机控制仿真_逐步骤操作手册.md)。

---

## 0. 先看路线图

| 阶段 | 你会做什么 | 新增 Python 知识 | 预计时间 | 验收 |
|---|---|---|---|---|
| S0 | 安装软件、建工程、跑 Hello World | 解释器、虚拟环境、VS Code | 0.5 天 | 能在 VS Code 里运行/调试 `.py` |
| S1 | 用 Python 仿真 RL 电路 | 变量、列表、循环、函数、NumPy、Matplotlib | 1～2 天 | 曲线与解析解误差 < 1% |
| S2 | Clarke/Park、SVPWM | 数组、函数、pytest | 1 天 | 变换往返、占空比测试通过 |
| S3 | PMSM 开环模型 | dataclass、类、RK4 | 2 天 | 堵转/反电动势/转矩符合公式 |
| S4 | 有感 FOC 双闭环 | 类、状态、模块化 | 3～5 天 | 1000 rpm 阶跃稳定，id≈0 |
| S5 | 无感 SMO + PLL | 观测器接口、数据回放 | 1～2 周 | 中高速角度误差达标，能切换 |
| S6 | 工程化、批处理、报告 | pytest 夹具、YAML、CLI | 持续 | 一条命令跑完场景并出指标 |
| S7 | BLDC 六步 / HFI / EKF | 按需 | 按需 | 与 PMSM 路线共用测试台架 |

**推荐节奏**：每天 1～2 小时。不要跳过 S1～S4 直接做 S5；观测器的大部分问题会在前面的时序、符号和限幅里暴露。

---

## 1. 开发环境：装什么、怎么装

### 1.1 必装软件

| 软件 | 作用 | 建议版本 | 备注 |
|---|---|---|---|
| Python | 运行仿真 | **3.12.x 64 位** | 从 python.org 安装，勾选 Add to PATH |
| VS Code | 编辑器/调试器 | 最新稳定版 | 不需要 Visual Studio |
| VS Code Python 扩展 | 语法、运行、调试 | 最新 | `ms-python.python` |
| Pylance | 类型提示/跳转 | 最新 | `ms-python.vscode-pylance` |
| Ruff | 格式化/静态检查 | 最新 | `charliermarsh.ruff` |
| Git | 版本管理 | 最新 | 可选但强烈建议 |
| uv | Python 包/环境管理 | 最新 | 可选；比 pip 快 |

**不需要**：

- MATLAB/Simulink：本教程不依赖；已有模型可作为后期对照。
- Anaconda：不是必需，且容易和系统 Python/VS Code 解释器混淆。初学不建议装。
- CUDA、深度学习框架：电机控制仿真用不到。
- Visual Studio C++ 工作负载：除非你后面要编译 C/C++ 扩展。

### 1.2 安装 Python

1. 打开 <https://www.python.org/downloads/windows/>。
2. 下载 Python 3.12.x 的 **Windows installer (64-bit)**。
3. 安装时勾选：
   - **Add python.exe to PATH**
   - **Install for all users**（可选，避免权限问题）
4. 安装完成后重开 PowerShell，验证：

```powershell
py -3.12 --version
py -3.12 -c "import sys; print(sys.executable)"
```

如果 `python` 命令打开 Microsoft Store，不要用它；统一用 `py -3.12`。

### 1.3 安装 VS Code 与扩展

安装 VS Code 后，在 PowerShell 中执行：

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

`Jupyter` 不是必须，但用来做参数探索很方便；最终逻辑仍应放在 `.py` 文件里。

### 1.4 安装 Git 与 uv（可选）

Git：

```powershell
winget install --id Git.Git -e
```

uv：

```powershell
winget install --id astral-sh.uv -e
# 安装后重开终端
uv --version
```

如果公司网络限制 winget，也可以：

```powershell
py -3.12 -m pip install --user uv
```

### 1.5 建工程

建议把教程代码放在仓库下的 `sim_tutorial/`，不要和现有 `mc_module/` 混在一起：

```powershell
cd D:\yzhelloworld_github\motor_control_src
mkdir sim_tutorial
cd sim_tutorial

# 用 uv（推荐）
uv init --bare --python 3.12
uv venv --python 3.12
.\.venv\Scripts\Activate.ps1
uv add numpy scipy matplotlib pandas pyyaml
uv add --dev pytest pytest-cov ruff
```

如果不用 uv：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install numpy scipy matplotlib pandas pyyaml pytest pytest-cov ruff
```

> 之后所有命令都应在**已激活虚拟环境**的终端里执行。VS Code 右下角/命令面板选择的解释器也必须是 `sim_tutorial\.venv\Scripts\python.exe`。

### 1.6 VS Code 工作流

1. `File → Open Folder` 打开 `sim_tutorial`。
2. `Ctrl+Shift+P` → `Python: Select Interpreter` → 选 `.venv`。
3. 新建 `hello.py`：

```python
name = "PMSM"
print(f"Hello, {name} FOC simulation")
```

4. 点击右上角运行按钮，或终端执行：

```powershell
python hello.py
```

5. 设置断点，按 `F5` 调试；左侧可以看变量、调用栈，和在 C 里用 gdb/Visual Studio 类似。
6. 测试面板选择 pytest，之后可以一键跑测试。

### 1.7 常见环境问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `python` 打开应用商店 | Windows 的 App Execution Alias | 用 `py -3.12`，或在“应用执行别名”里关闭 |
| `Activate.ps1 cannot be loaded` | PowerShell 执行策略 | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError: numpy` | 没激活虚拟环境/解释器选错 | 激活 venv，VS Code 重新选解释器 |
| `pip` 下载慢/超时 | 网络/代理 | 配代理或换镜像；不要同时开多个 pip |
| 多个 Python 版本混用 | PATH 顺序 | 统一用 `py -3.12` 和绝对路径 |
| 中文路径报错 | 某些工具对非 ASCII 路径敏感 | 工程路径尽量短、纯英文 |
| 工程放在 OneDrive | 同步锁/延迟 | 放到本地 `D:\` 目录 |
| 路径过长 | Windows 260 字符限制 | 开启长路径或把工程放浅目录 |
| 保存后运行的是旧代码 | 没保存/运行了别的文件 | 看终端命令和文件路径 |

### 1.8 工程目录建议

```text
sim_tutorial/
├─ pyproject.toml
├─ .venv/
├─ src/
│  └─ mcsim/
│     ├─ __init__.py
│     ├─ params.py
│     ├─ transforms.py
│     ├─ svpwm.py
│     ├─ pmsm.py
│     ├─ inverter.py
│     ├─ pi.py
│     ├─ foc.py
│     ├─ observers.py
│     └─ scenarios.py
├─ tests/
│  ├─ test_transforms.py
│  ├─ test_svpwm.py
│  └─ test_pmsm.py
├─ scripts/
│  └─ run_sensored.py
└─ results/
```

第一周不必一上来就分这么细。**先单文件跑通，再拆分**；教程会按这个顺序。

---

## 2. 面向 C 程序员的 Python 最小知识

### 2.1 Python 是什么

- Python 是解释型语言：`.py` 文件由解释器执行，不需要先编译成 `.exe`。
- 没有 `main()` 的强制入口；文件从上到下执行。
- 常用写法：

```python
def main():
    print("run")

if __name__ == "__main__":
    main()
```

`__name__ == "__main__"` 的意思是“这个文件被直接运行时才执行”，被别的文件 `import` 时不执行。类似 C 里把测试代码放在 `#ifdef TEST` 里，但更常用。

- 交互模式：终端输入 `python` 进入 REPL，适合试一行代码；正式代码写文件。
- 动态类型：变量不需要声明类型；但**数值类型、数组形状、单位**仍要自己保证。

### 2.2 变量、类型、字符串

```python
p = 4                 # int
Rs = 0.5              # float（Python 的 float 是双精度）
name = "PMSM"         # str
ready = True          # bool
nothing = None        # 类似 NULL

print(type(Rs))
print(f"p={p}, Rs={Rs:.3f}, name={name}")
```

C 对照：

| C | Python |
|---|---|
| `int p = 4;` | `p = 4` |
| `double Rs = 0.5;` | `Rs = 0.5` |
| `char *s = "abc";` | `s = "abc"` |
| `printf("%.3f", x);` | `print(f"{x:.3f}")` |
| `NULL` | `None` |
| `true/false` | `True/False` |

类型提示可选，但推荐用于接口：

```python
def speed_rpm(omega_m: float, pole_pairs: int) -> float:
    return omega_m * 60.0 / (2.0 * 3.141592653589793)
```

类型提示不会强制运行；它是给人和工具看的。

### 2.3 列表、元组、字典

```python
iabc = [0.0, 0.0, 0.0]       # list，可修改
params = {"Rs": 0.5, "Ld": 0.001, "p": 4}  # dict，键值对
pair = (1.0, 2.0)             # tuple，不可修改

print(iabc[0])                # 0.0，索引从 0 开始
print(iabc[-1])               # 最后一个
print(iabc[0:2])              # 切片，前两个
params["Rs"] = 0.6
```

> **C 程序员最容易踩的坑**：`b = a` 对 list 是“别名”，不是复制。

```python
a = [1, 2, 3]
b = a
b[0] = 99
print(a)          # [99, 2, 3]

c = a.copy()      # 浅拷贝
c[0] = 1
print(a)          # [99, 2, 3]
```

NumPy 数组也有 view/copy 的区别，后面会讲。

### 2.4 控制流与函数

```python
for k in range(5):          # 0,1,2,3,4；不包含 5
    print(k)

for k, value in enumerate([10, 20, 30]):
    print(k, value)

if p > 1:
    print("multi-pole")
elif p == 1:
    print("one pole pair")
else:
    print("invalid")
```

函数：

```python
def clarke(ia, ib, ic):
    ialpha = 2.0 / 3.0 * (ia - 0.5 * ib - 0.5 * ic)
    ibeta = (ib - ic) / (3.0 ** 0.5)
    return ialpha, ibeta

alpha, beta = clarke(1.0, -0.5, -0.5)
```

- `return a, b` 返回元组；
- 参数默认值在函数定义时求值，**不要用可变对象做默认值**：

```python
def bad(x, buf=[]):     # 错误：所有调用共享同一个 list
    buf.append(x)
    return buf
```

正确写法：

```python
def good(x, buf=None):
    if buf is None:
        buf = []
    buf.append(x)
    return buf
```

### 2.5 类与 dataclass

C 的 `struct` + 一组函数，在 Python 里通常写成类；纯数据可以用 `@dataclass`：

```python
from dataclasses import dataclass

@dataclass
class MotorParams:
    pole_pairs: int
    Rs_ohm: float
    Ld_h: float
    Lq_h: float

    def __post_init__(self):
        if self.pole_pairs < 1:
            raise ValueError("pole_pairs must be >= 1")
        if self.Rs_ohm <= 0:
            raise ValueError("Rs_ohm must be > 0")

par = MotorParams(pole_pairs=4, Rs_ohm=0.5, Ld_h=1e-3, Lq_h=1e-3)
print(par.Rs_ohm)
```

方法：

```python
class PI:
    def __init__(self, kp, ki, dt, lo, hi):
        self.kp = kp
        self.ki = ki
        self.dt = dt
        self.lo = lo
        self.hi = hi
        self.integ = 0.0

    def reset(self):
        self.integ = 0.0

    def update(self, error):
        self.integ += self.ki * self.dt * error
        u = self.kp * error + self.integ
        u = max(self.lo, min(self.hi, u))
        return u
```

- `self` 类似 C++ 的 `this`，但必须显式写；
- `__init__` 是构造函数；
- `max/min` 可以替代 `std::clamp`（NumPy 里用 `np.clip`）；
- `@property` 让方法可以像字段一样访问；例如 `par.Ts` 实际调用 `Ts` 方法；
- 上面的 PI 还没有抗饱和，后面会修正。

### 2.6 模块、包、import

```text
# transforms.py
def clarke(...):
    ...

# main.py
from transforms import clarke
import numpy as np
```

- 文件名就是模块名；
- 不要把自己的文件命名成 `numpy.py`、`math.py`，会覆盖标准库/第三方包；
- 包是带 `__init__.py` 的目录；
- 运行时的工作目录、`sys.path` 会影响 import。工程化后用 `src/` 布局和可编辑安装（`pip install -e .`）避免路径问题。

### 2.7 NumPy：把数组当数组用

Python 原生 list 做数值计算很慢；NumPy 的 `ndarray` 是连续内存 + 向量化运算。

```python
import numpy as np

x = np.array([1.0, 2.0, 3.0])       # float64
zeros = np.zeros(3)
t = np.linspace(0.0, 0.1, 11)       # 0~0.1，11 个点

print(x.shape, x.dtype)
print(x * 2.0 + 1.0)                 # 逐元素
print(np.sin(x))
print(np.dot(x, x))                  # 点积
```

二维数组/矩阵：

```python
A = np.array([[1.0, 2.0], [3.0, 4.0]])
b = np.array([1.0, 0.0])
print(A @ b)                 # 矩阵乘向量
print(A.T)                   # 转置
print(np.linalg.inv(A))
print(np.linalg.eigvals(A))
```

C 对照：

| C | NumPy |
|---|---|
| `double a[3];` | `a = np.zeros(3)` |
| `a[i]` | `a[i]` |
| 手写 for 循环 | `a * 2.0`、`np.sin(a)` |
| 固定长度数组 | 数组有 `.shape`，可动态创建 |
| `memcpy` | `a.copy()`（注意 view 和 copy） |

**view/copy 坑**：

```python
a = np.arange(6.0)
b = a[0:3]        # view，改 b 会影响 a
c = a[0:3].copy() # 真拷贝
```

仿真里记录数据时，如果要保存“当前时刻的快照”，必须 `copy()`，否则后面修改数组会污染历史。

### 2.8 Matplotlib：把波形画出来

```python
import matplotlib.pyplot as plt

t = [0, 1, 2, 3]
y = [0, 1, 4, 9]

fig, ax = plt.subplots()
ax.plot(t, y, label="speed")
ax.set_xlabel("time (s)")
ax.set_ylabel("speed (rpm)")
ax.grid(True)
ax.legend()
fig.savefig("speed.png", dpi=120)
plt.show()
```

无界面/自动化测试时：

```python
import matplotlib
matplotlib.use("Agg")   # 必须在 import pyplot 之前
import matplotlib.pyplot as plt
```

`plt.show()` 会阻塞；脚本批处理时用 `savefig()`。

### 2.9 pytest：像写 C 单元测试一样

```python
# tests/test_math.py
import numpy as np

def test_sin_zero():
    assert abs(np.sin(0.0)) < 1e-12

def test_clarke_roundtrip():
    ...
    assert np.allclose(actual, expected, atol=1e-12)
```

运行：

```powershell
pytest -q
pytest tests/test_math.py -q
pytest -q -k clarke
```

`assert` 失败会打印表达式；比 C 的 `assert` 信息更多。测试文件命名以 `test_` 开头，函数也以 `test_` 开头。

### 2.10 C 程序员常见坑

| 坑 | 说明 | 处理 |
|---|---|---|
| 缩进 | Python 用缩进表示代码块，Tab/空格混用会报错 | 统一 4 空格，开 Ruff |
| `=` 和 `==` | `if x = 1` 不合法 | 条件用 `==` |
| `/` 和 `//` | `/` 总是浮点除，`//` 是整除 | 角度/时间用 `/`，索引用 `//` |
| `range(n)` | 不包含 `n` | 需要 1..n 用 `range(1, n+1)` |
| 索引 | 从 0 开始，负数从末尾 | 画图/数组时注意 |
| 别名 | list/ndarray 赋值不是复制 | 快照用 `.copy()` |
| 可变默认参数 | `def f(x, buf=[])` 共享 | 用 `None` 再创建 |
| `is` / `==` | `is` 比较对象身份，`==` 比较值 | 数值比较用 `==`/`np.isclose` |
| `None` | 不是 0 | 判空用 `is None` |
| 整数/浮点 | `1/2` 是 0.5；NumPy 标量类型可能不是 Python float | 需要时 `float(x)` |
| NaN | `NaN != NaN` | 用 `np.isnan` |
| 性能 | Python for 循环慢 | 热循环用 NumPy/向量化/Numba |
| 全局变量 | 难测试、难复现 | 显式传参/类状态 |

### 2.11 先掌握这些就够用

- 变量、`int/float/str/bool/None`
- `list/tuple/dict` 的索引和遍历
- `for range/enumerate`、`if/elif/else`
- 函数定义、返回值、默认参数
- `@dataclass`、类、`self`
- `import numpy as np`、数组索引/切片/向量化
- `matplotlib` 画图
- `pytest` 的 `assert`
- 会看 traceback 最后一行

暂时不需要：装饰器（除了 `@dataclass`）、生成器、异步、元类、复杂类型标注、pandas 高级操作。

### 2.12 怎么看 traceback

Python 报错会打印调用栈，**最后一行是错误类型和信息**：

| 错误 | 常见原因 |
|---|---|
| `ModuleNotFoundError` | 没装包/虚拟环境不对 |
| `IndentationError` | 缩进不一致 |
| `TypeError` | 参数类型/数量不对，如把 list 当数组 |
| `ValueError` | 值不合法，如数组形状不匹配 |
| `IndexError` | 下标越界 |
| `AttributeError` | 对象没有这个属性/方法 |
| `NameError` | 变量名拼错/未定义 |

先看最后一行，再往上看最近一行自己的代码。VS Code 里点报错路径可以直接跳到行号。

---

## 3. 仿真的最小骨架：先仿真一个 RL 电路

### 3.1 连续系统、离散仿真

电机模型是微分方程：

$$
\frac{dx}{dt} = f(x,u,t)
$$

仿真就是在时间轴上反复做：

```text
读取当前状态 x
计算输入 u（控制器）
计算导数 f(x,u,t)
积分一步：x ← x + ∫f dt
记录数据
```

数字控制器本身是离散的：每 `Ts` 秒执行一次。被控对象（电机）是连续的，但可以用小步长数值积分。

### 3.2 三种积分方法

| 方法 | 公式 | 特点 |
|---|---|---|
| 前向欧拉 | `x[k+1] = x[k] + dt*f(x[k])` | 最简单；dt 太大会发散 |
| RK4 | 四次斜率加权 | 精度高，计算量约为欧拉 4 倍 |
| 精确 ZOH | 线性系统矩阵指数 | 线性 RL/电机电流环首选，稳定且可大步长 |

一阶 RL 电路：

$$
L\frac{di}{dt} = V - Ri
$$

解析解：

$$
i(t) = \frac{V}{R}\left(1-e^{-Rt/L}\right)
$$

### 3.3 第一个可运行程序

新建 `rl_sim.py`：

```python
import numpy as np
import matplotlib.pyplot as plt

R = 6.97          # ohm
L = 1.7e-3        # H
V = 10.0          # V
T_end = 0.01      # s
dt = 2e-6         # s

N = int(T_end / dt)
t = np.arange(N + 1) * dt

# 精确解
tau = L / R
i_exact = V / R * (1.0 - np.exp(-t / tau))

# 前向欧拉
i_euler = np.zeros(N + 1)
for k in range(N):
    di = (V - R * i_euler[k]) / L
    i_euler[k + 1] = i_euler[k] + dt * di

# RK4
def f(i):
    return (V - R * i) / L

i_rk4 = np.zeros(N + 1)
for k in range(N):
    k1 = f(i_rk4[k])
    k2 = f(i_rk4[k] + 0.5 * dt * k1)
    k3 = f(i_rk4[k] + 0.5 * dt * k2)
    k4 = f(i_rk4[k] + dt * k3)
    i_rk4[k + 1] = i_rk4[k] + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)

print(f"exact final: {i_exact[-1]:.6f} A")
print(f"euler final: {i_euler[-1]:.6f} A")
print(f"rk4   final: {i_rk4[-1]:.6f} A")
print(f"euler max error: {np.max(np.abs(i_euler - i_exact)):.3e} A")
print(f"rk4   max error: {np.max(np.abs(i_rk4 - i_exact)):.3e} A")

fig, ax = plt.subplots()
ax.plot(t * 1e3, i_exact, label="exact")
ax.plot(t * 1e3, i_euler, "--", label="euler")
ax.plot(t * 1e3, i_rk4, ":", label="rk4")
ax.set_xlabel("time (ms)")
ax.set_ylabel("current (A)")
ax.grid(True)
ax.legend()
fig.savefig("rl_step.png", dpi=120)
```

运行：

```powershell
python rl_sim.py
```

你应该看到：

- 电流最终趋近 `V/R = 10/6.97 ≈ 1.435 A`；
- 时间常数 `τ = L/R ≈ 0.244 ms`；
- RK4 与解析解几乎重合；欧拉在 `dt=2 µs` 时也够用，但把 `dt` 增大到 `1 ms` 会明显偏差甚至发散。

### 3.4 加一个测试

新建 `tests/test_rl.py`：

```python
import numpy as np

def test_rl_exact_final_value():
    R, L, V = 6.97, 1.7e-3, 10.0
    tau = L / R
    t = 20 * tau
    i = V / R * (1.0 - np.exp(-t / tau))
    assert abs(i - V / R) < 1e-6
```

运行：

```powershell
pytest -q
```

### 3.5 采样、延迟、日志

控制器的时序和连续仿真不同。第一版就按下面的顺序写：

```text
k 时刻：采样电流/角度
        → 控制器计算
        → 得到新的 PWM 占空比
k+1 时刻：新电压才真正作用
```

代码里用一个变量保存“上一拍实际作用的电压”：

```python
v_applied = np.zeros(2)       # αβ
for k in range(n_steps):
    measure = plant.measure()
    v_cmd = controller.step(measure, v_applied)  # 观测器用上一拍电压
    plant.integrate(v_applied, dt)               # 本拍用旧电压
    v_applied = v_cmd                            # 下一拍才生效
    logger.record(...)
```

如果让 `plant.integrate(v_cmd)` 和控制器同一拍生效，仿真带宽会偏高，和实物对不上。

### 3.6 练习

1. 把 `dt` 改成 `1e-3`，看欧拉为什么发散。
2. 把 `V` 改成 `0`，给初始电流 `i0=1 A`，观察衰减。
3. 用精确 ZOH 实现 `i[k+1] = a*i[k] + (1-a)/R*V`，和 RK4 对比。
4. 把曲线保存成 PNG，确认不开窗口也能出图（`Agg`）。

---

## 4. 从单文件到模块

单文件适合学习，但超过 300～500 行就会难维护。建议按下面拆分，但**不要一开始就拆**：

```text
sim_tutorial/
├─ src/mcsim/
│  ├─ params.py          # dataclass + YAML
│  ├─ transforms.py      # Clarke/Park
│  ├─ svpwm.py           # SVPWM + 平均逆变器
│  ├─ pmsm.py            # 电机模型 + RK4
│  ├─ pi.py              # PI + 抗饱和
│  ├─ foc.py             # 双闭环控制
│  ├─ observers.py       # SMO/PLL/Luenberger
│  └─ scenarios.py       # 场景/指标
├─ tests/
├─ scripts/
│  └─ run_sensored.py
└─ results/
```

原则：

- **plant 和 controller 分开**：plant 可以换电机，controller 不动；
- **控制器不画图、不读文件**：只接收测量、返回电压；
- **参数集中管理**：不要在每个文件里写 `0.001`；
- **每个模块先写测试，再接闭环**；
- **单文件可以保留为“最小可运行示例”**，模块化版本用于扩展。

在 `sim_tutorial` 下加 `pyproject.toml` 的 `[tool.pytest.ini_options]`：

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra"
markers = [
  "slow: long simulations",
]
```

之后运行：

```powershell
pytest -q
pytest -q -m "not slow"
```

---

## 5. S2：坐标变换与 SVPWM

### 5.1 Clarke/Park

统一采用**幅值不变** Clarke：

$$
\begin{aligned}
i_\alpha &= \frac{2}{3}(i_a - 0.5i_b - 0.5i_c)\\
i_\beta &= \frac{1}{\sqrt{3}}(i_b-i_c)
\end{aligned}
$$

Park：

$$
\begin{aligned}
i_d &= i_\alpha\cos\theta_e + i_\beta\sin\theta_e\\
i_q &= -i_\alpha\sin\theta_e + i_\beta\cos\theta_e
\end{aligned}
$$

新建 `src/mcsim/transforms.py`：

```python
import numpy as np

SQRT3 = np.sqrt(3.0)

def clarke(iabc):
    ia, ib, ic = iabc
    return np.array([
        2.0 / 3.0 * (ia - 0.5 * ib - 0.5 * ic),
        (ib - ic) / SQRT3,
    ])

def inv_clarke(iab):
    ia, ib = iab
    return np.array([
        ia,
        -0.5 * ia + SQRT3 / 2.0 * ib,
        -0.5 * ia - SQRT3 / 2.0 * ib,
    ])

def park(iab, theta_e):
    c, s = np.cos(theta_e), np.sin(theta_e)
    return np.array([
        iab[0] * c + iab[1] * s,
        -iab[0] * s + iab[1] * c,
    ])

def inv_park(idq, theta_e):
    c, s = np.cos(theta_e), np.sin(theta_e)
    return np.array([
        idq[0] * c - idq[1] * s,
        idq[0] * s + idq[1] * c,
    ])

def wrap_pi(angle):
    return (angle + np.pi) % (2.0 * np.pi) - np.pi
```

测试 `tests/test_transforms.py`：

```python
import numpy as np
from mcsim.transforms import clarke, inv_clarke, park, inv_park, wrap_pi

def test_clarke_park_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(100):
        theta = rng.uniform(-np.pi, np.pi)
        idq = rng.normal(size=2)
        iab = inv_park(idq, theta)
        idq2 = park(iab, theta)
        assert np.allclose(idq, idq2, atol=1e-12)

def test_wrap_pi():
    assert abs(wrap_pi(0.0)) < 1e-12
    assert abs(wrap_pi(2 * np.pi) ) < 1e-12
    assert abs(wrap_pi(np.pi) + np.pi) < 1e-12
```

> 运行 pytest 时，如果 `mcsim` 找不到，在 `sim_tutorial` 下设置：
>
> ```powershell
> $env:PYTHONPATH = "src"
> pytest -q
> ```
>
> 或者在 `pyproject.toml` 里配置 `pythonpath = ["src"]`（pytest 7+），或把包安装为可编辑包。教程为了少讲打包，先用 `PYTHONPATH`；工程化后再补 `pyproject.toml` 的构建配置。

### 5.2 SVPWM

最小-最大注入：

```python
import numpy as np
from .transforms import inv_clarke, clarke

def svpwm(vab, vdc):
    vabc = inv_clarke(vab)
    offset = -(vabc.max() + vabc.min()) / 2.0
    duty = 0.5 + (vabc + offset) / vdc
    return np.clip(duty, 0.0, 1.0)

def inverter_average(duty, vdc):
    vabc = vdc * (duty - duty.mean())
    return clarke(vabc)
```

验证：

```python
def test_svpwm_zero():
    d = svpwm(np.array([0.0, 0.0]), 48.0)
    assert np.allclose(d, 0.5)

def test_svpwm_bounds():
    vmax_linear = 48.0 / np.sqrt(3.0)
    d = svpwm(np.array([vmax_linear, 0.0]), 48.0)
    assert np.all(d >= 0.0) and np.all(d <= 1.0)
```

### 5.3 为什么先做这个

- 变换错，后面所有 FOC/观测器都错；
- SVPWM 的缩放/共模注入错，电流环会“看起来能跑但电压不够”；
- 这些模块没有状态、运行快，最适合写单元测试。

### 5.4 练习

1. 用已知角度验证 `park` 的 d/q 分量。
2. 把 `vab` 设为 `[Vdc/√3, 0]`，检查三相占空比的最大/最小值。
3. 故意把 Park 的 sin/cos 符号写反，观察往返测试如何失败。

---

## 6. S3：PMSM 模型与开环验证

### 6.1 模型

SPMSM 的 αβ 方程：

$$
\begin{aligned}
\frac{di_\alpha}{dt} &= \frac{v_\alpha - R_s i_\alpha - e_\alpha}{L}\\
\frac{di_\beta}{dt} &= \frac{v_\beta - R_s i_\beta - e_\beta}{L}
\end{aligned}
$$

$$
e_\alpha = -\psi_f\omega_e\sin\theta_e,\qquad
e_\beta = \psi_f\omega_e\cos\theta_e
$$

电磁转矩（SPMSM，`id=0` 时）：

$$
T_e = \frac{3}{2}p\psi_f i_q
$$

> 如果做 IPMSM，需要加凸极转矩项：
>
> $$T_e = \frac{3}{2}p\left[\psi_f i_q + (L_d-L_q)i_d i_q\right]$$
>
> 本教程的示例代码按 SPMSM 写，`Ld=Lq`。改成 IPMSM 时，plant 的转矩和电流环的 MTPA 都要同步修改。

机械：

$$
J\frac{d\omega_m}{dt}=T_e-T_L-B\omega_m,\qquad
\frac{d\theta_m}{dt}=\omega_m
$$

> 本教程的 αβ plant 按 **SPMSM（Ld=Lq）** 写。IPMSM 的 αβ 电感矩阵随 `2θe` 变化，不能简单用 `Ld` 算 α 轴、`Lq` 算 β 轴；IPMSM 请用 dq 模型或扩展 EMF 模型。

### 6.2 代码

新建 `src/mcsim/pmsm.py`：

```python
from dataclasses import dataclass
import numpy as np

@dataclass
class PMSMParams:
    pole_pairs: int = 4
    Rs_ohm: float = 0.5
    Ld_h: float = 1.0e-3
    Lq_h: float = 1.0e-3
    psi_f_wb: float = 0.02
    J_kg_m2: float = 1.0e-4
    B_Nm_s: float = 1.0e-5

def pmsm_deriv(x, vab, load_torque, par: PMSMParams):
    ia, ib, wm, thm = x
    the = par.pole_pairs * thm
    we = par.pole_pairs * wm

    emf_a = -par.psi_f_wb * we * np.sin(the)
    emf_b = par.psi_f_wb * we * np.cos(the)

    dia = (vab[0] - par.Rs_ohm * ia - emf_a) / par.Ld_h
    dib = (vab[1] - par.Rs_ohm * ib - emf_b) / par.Lq_h

    iq = -ia * np.sin(the) + ib * np.cos(the)
    torque = 1.5 * par.pole_pairs * par.psi_f_wb * iq

    dwm = (torque - load_torque - par.B_Nm_s * wm) / par.J_kg_m2
    return np.array([dia, dib, dwm, wm])

def rk4_step(x, vab, load_torque, dt, par: PMSMParams):
    k1 = pmsm_deriv(x, vab, load_torque, par)
    k2 = pmsm_deriv(x + 0.5 * dt * k1, vab, load_torque, par)
    k3 = pmsm_deriv(x + 0.5 * dt * k2, vab, load_torque, par)
    k4 = pmsm_deriv(x + dt * k3, vab, load_torque, par)
    return x + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
```

### 6.3 三个必须做的开环测试

#### 测试 1：堵转 RL 阶跃

固定 `wm=0, thm=0`，施加 `vα=1 V, vβ=0`，最终 `iα→V/R`。

```python
def test_locked_rotor_dc():
    par = PMSMParams()
    x = np.array([0.0, 0.0, 0.0, 0.0])
    vab = np.array([1.0, 0.0])
    for _ in range(20000):
        x = rk4_step(x, vab, 0.0, 1e-6, par)
    assert abs(x[0] - 1.0 / par.Rs_ohm) < 0.01
    assert abs(x[1]) < 1e-3
```

#### 测试 2：反电动势

固定 `wm`、`thm`，直接计算：

```python
the = par.pole_pairs * 0.3
we = par.pole_pairs * 100.0
ea = -par.psi_f_wb * we * np.sin(the)
eb = par.psi_f_wb * we * np.cos(the)
assert abs(np.hypot(ea, eb) - par.psi_f_wb * abs(we)) < 1e-12
```

#### 测试 3：转矩

给定 `iq`，检查 `Te = 1.5*p*psi*iq`。注意测试里要用同样的角度定义计算 `iq`。

### 6.4 开环自由加速

用真实角度给 q 轴电压，不加电流环，观察加速：

```python
x = np.array([0.0, 0.0, 0.0, 0.0])
vab_applied = np.zeros(2)
for k in range(n_steps):
    thm = x[3]
    theta_e = par.pole_pairs * thm
    vdq = np.array([0.0, 2.0])          # Vd=0, Vq=2V
    vab_cmd = inv_park(vdq, theta_e)
    x = rk4_step(x, vab_applied, 0.0, Ts, par)
    vab_applied = vab_cmd
```

预期：电机加速，`iq`/转速上升；这证明 Park 反变换、电压作用方向、转矩符号基本正确。它不是完整 FOC，只是开环验证。

### 6.5 平均逆变器

把 `svpwm()` 输出的占空比变成电压：

```python
duty = svpwm(vab_cmd, Vdc)
vab_applied = inverter_average(duty, Vdc)
```

注意：`vab_cmd` 和 `vab_applied` 之间有一拍延迟；`vab_applied` 才是观测器应该使用的电压。

### 6.6 练习

1. 改变 `J`，看加速变快/变慢。
2. 加 `TL=0.05 N·m`，看稳态电流。
3. 把 `L` 改大 10 倍，观察电流响应变慢。
4. 把 `dt` 从 `Ts/10` 改成 `Ts`，比较 RK4 误差。

---

## 7. S4：有感 FOC 双闭环

### 7.1 控制结构

```text
speed ref → 速度 PI → iq* ─┐
                           ├→ 电流 PI d/q → 解耦 → 电压限幅 → 反 Park → SVPWM
id* = 0 ──────────────────┘
                                      ↑
                                 电流/角度采样
```

### 7.2 离散 PI 与抗饱和

```python
from dataclasses import dataclass

@dataclass
class PI:
    kp: float
    ki: float
    dt: float
    lo: float
    hi: float
    integ: float = 0.0

    def reset(self):
        self.integ = 0.0

    def update(self, error):
        self.integ += self.ki * self.dt * error
        p = self.kp * error
        u = p + self.integ
        if u > self.hi:
            self.integ = self.hi - p
        elif u < self.lo:
            self.integ = self.lo - p
        return max(self.lo, min(self.hi, p + self.integ))
```

要点：

- 先积分，再按“比例项 + 积分项”限幅；
- 饱和时把积分拉回，避免继续累积；
- 速度环输出 `iq*` 也要限幅；
- 电流环的电压限幅要按矢量幅值，不只是 d/q 分别限幅。

### 7.3 参数初值

电流环：

$$
K_p = \alpha L,\qquad K_i = \alpha R_s
$$

取 `α = 2π×800 rad/s`（约 800 Hz 带宽），则：

```python
alpha = 2 * np.pi * 800.0
kp_d = alpha * par.Ld_h
ki_d = alpha * par.Rs_ohm
kp_q = alpha * par.Lq_h
ki_q = alpha * par.Rs_ohm
```

速度环（把电流环近似为 1，忽略 B）：

$$
K_{p,\omega}=\frac{2\zeta\omega_n J}{K_t},\qquad
K_{i,\omega}=\frac{\omega_n^2 J}{K_t}
$$

```python
wn = 2 * np.pi * 20.0
zeta = 0.8
kt = 1.5 * par.pole_pairs * par.psi_f_wb
kp_s = 2 * zeta * wn * par.J_kg_m2 / kt
ki_s = wn * wn * par.J_kg_m2 / kt
```

这些只是初值，必须在闭环里扫参数/看超调。

### 7.4 完整单文件版本

> 单位约定（全教程统一）：角度用 **rad**，角速度用 **rad/s**，电压 V、电流 A、转矩 N·m；rpm 只在显示/给定界面转换。不要在控制器内部混用度和弧度。

下面这份代码是**可以直接运行的最小有感 FOC 仿真**。把它保存为 `foc_sensored.py`：

> 这是一个独立单文件示例，为了方便复制，重复定义了 `PMSMParams`、`PI` 等；工程化时只保留一份。

```python
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dataclasses import dataclass

TWO_PI = 2.0 * np.pi
SQRT3 = np.sqrt(3.0)

def wrap_pi(x):
    return (x + np.pi) % TWO_PI - np.pi

def clarke(iabc):
    ia, ib, ic = iabc
    return np.array([2/3*(ia - 0.5*ib - 0.5*ic), (ib - ic)/SQRT3])

def inv_clarke(iab):
    ia, ib = iab
    return np.array([ia, -0.5*ia + SQRT3/2*ib, -0.5*ia - SQRT3/2*ib])

def park(iab, theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([iab[0]*c + iab[1]*s, -iab[0]*s + iab[1]*c])

def inv_park(idq, theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([idq[0]*c - idq[1]*s, idq[0]*s + idq[1]*c])

def svpwm(vab, vdc):
    vabc = inv_clarke(vab)
    offset = -(vabc.max() + vabc.min()) / 2.0
    duty = 0.5 + (vabc + offset) / vdc
    return np.clip(duty, 0.0, 1.0)

def inverter_average(duty, vdc):
    vabc = vdc * (duty - duty.mean())
    return clarke(vabc)

@dataclass
class PMSMParams:
    pole_pairs: int = 4
    Rs_ohm: float = 0.5
    Ld_h: float = 1.0e-3
    Lq_h: float = 1.0e-3
    psi_f_wb: float = 0.02
    J_kg_m2: float = 1.0e-4
    B_Nm_s: float = 1.0e-5
    Vdc_v: float = 48.0
    fsw_hz: float = 20000.0
    i_max_a: float = 10.0
    speed_ref_rpm: float = 1000.0
    T_end_s: float = 0.8

    @property
    def Ts(self):
        return 1.0 / self.fsw_hz

@dataclass
class PI:
    kp: float
    ki: float
    dt: float
    lo: float
    hi: float
    integ: float = 0.0

    def update(self, error):
        self.integ += self.ki * self.dt * error
        p = self.kp * error
        u = p + self.integ
        if u > self.hi:
            self.integ = self.hi - p
        elif u < self.lo:
            self.integ = self.lo - p
        return float(np.clip(p + self.integ, self.lo, self.hi))

def pmsm_deriv(x, vab, TL, par):
    ia, ib, wm, thm = x
    the = par.pole_pairs * thm
    we = par.pole_pairs * wm
    emf_a = -par.psi_f_wb * we * np.sin(the)
    emf_b = par.psi_f_wb * we * np.cos(the)
    dia = (vab[0] - par.Rs_ohm * ia - emf_a) / par.Ld_h
    dib = (vab[1] - par.Rs_ohm * ib - emf_b) / par.Lq_h
    iq = -ia * np.sin(the) + ib * np.cos(the)
    torque = 1.5 * par.pole_pairs * par.psi_f_wb * iq
    dwm = (torque - TL - par.B_Nm_s * wm) / par.J_kg_m2
    return np.array([dia, dib, dwm, wm])

def rk4_step(x, vab, TL, dt, par):
    k1 = pmsm_deriv(x, vab, TL, par)
    k2 = pmsm_deriv(x + 0.5*dt*k1, vab, TL, par)
    k3 = pmsm_deriv(x + 0.5*dt*k2, vab, TL, par)
    k4 = pmsm_deriv(x + dt*k3, vab, TL, par)
    return x + dt/6.0 * (k1 + 2*k2 + 2*k3 + k4)

def run(par):
    n = int(par.T_end_s / par.Ts)
    n_speed = max(1, int(round(0.001 / par.Ts)))
    vmax = par.Vdc_v / SQRT3 * 0.95

    alpha = TWO_PI * 800.0
    cur_d = PI(alpha*par.Ld_h, alpha*par.Rs_ohm, par.Ts, -vmax, vmax)
    cur_q = PI(alpha*par.Lq_h, alpha*par.Rs_ohm, par.Ts, -vmax, vmax)

    wn = TWO_PI * 20.0
    zeta = 0.8
    kt = 1.5 * par.pole_pairs * par.psi_f_wb
    spd = PI(2*zeta*wn*par.J_kg_m2/kt, wn*wn*par.J_kg_m2/kt,
             0.001, -par.i_max_a, par.i_max_a)

    x = np.array([0.0, 0.0, 0.0, 0.0])
    vab_applied = np.zeros(2)
    iq_ref = 0.0

    log = {k: [] for k in ["t", "speed", "id", "iq", "iq_ref", "vd", "vq"]}

    for k in range(n):
        t = k * par.Ts
        ia, ib, wm, thm = x
        theta_e = wrap_pi(par.pole_pairs * thm)   # 有感：真实电角度
        iab = np.array([ia, ib])
        idq = park(iab, theta_e)

        if k % n_speed == 0:
            ref_rpm = 0.0
            if t > 0.05:
                ref_rpm = min(par.speed_ref_rpm,
                              par.speed_ref_rpm * (t - 0.05) / 0.10)
            iq_ref = spd.update(ref_rpm * TWO_PI / 60.0 - wm)

        vd_pi = cur_d.update(0.0 - idq[0])
        vq_pi = cur_q.update(iq_ref - idq[1])
        we = par.pole_pairs * wm
        vd = vd_pi - we * par.Lq_h * idq[1]
        vq = vq_pi + we * (par.Ld_h * idq[0] + par.psi_f_wb)

        vnorm = np.hypot(vd, vq)
        if vnorm > vmax:
            vd *= vmax / vnorm
            vq *= vmax / vnorm

        vab_cmd = inv_park(np.array([vd, vq]), theta_e)
        duty = svpwm(vab_cmd, par.Vdc_v)

        # 延迟一拍：本拍用上一拍实际作用的电压
        TL = 0.05 if t > 0.45 else 0.0
        x = rk4_step(x, vab_applied, TL, par.Ts, par)
        vab_applied = inverter_average(duty, par.Vdc_v)

        log["t"].append(t)
        log["speed"].append(x[2] * 60.0 / TWO_PI)
        log["id"].append(idq[0])
        log["iq"].append(idq[1])
        log["iq_ref"].append(iq_ref)
        log["vd"].append(vd)
        log["vq"].append(vq)

    return {k: np.array(v) for k, v in log.items()}

if __name__ == "__main__":
    par = PMSMParams()
    r = run(par)
    print(f"final speed: {r['speed'][-1]:.1f} rpm")
    print(f"final id: {r['id'][-1]:.3f} A, iq: {r['iq'][-1]:.3f} A")
    print(f"max |iq|: {np.max(np.abs(r['iq'])):.2f} A")

    fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(r["t"], r["speed"])
    ax[0].set_ylabel("speed (rpm)")
    ax[0].grid(True)
    ax[1].plot(r["t"], r["id"], label="id")
    ax[1].plot(r["t"], r["iq"], label="iq")
    ax[1].plot(r["t"], r["iq_ref"], "--", label="iq*")
    ax[1].set_ylabel("current (A)")
    ax[1].grid(True)
    ax[1].legend()
    ax[2].plot(r["t"], r["vd"], label="vd")
    ax[2].plot(r["t"], r["vq"], label="vq")
    ax[2].set_ylabel("voltage (V)")
    ax[2].set_xlabel("time (s)")
    ax[2].grid(True)
    ax[2].legend()
    fig.tight_layout()
    fig.savefig("foc_sensored.png", dpi=120)
```

运行：

```powershell
python foc_sensored.py
```

预期（使用文中示例参数实测）：

- 0.05 s 后速度指令斜坡上升，0.15 s 左右到达 1000 rpm 附近；
- 有约 3% 超调，约 0.2 s 后稳定在 1000 rpm；
- `id` 接近 0（示例中 |id| < 0.003 A）；
- 加速时 `iq` 峰值约 1.04 A；0.45 s 加 0.05 N·m 负载后，稳态 `iq` 约 0.43 A；
- 加载瞬间跌速约 17 rpm（约 1.7%），随后恢复；
- 所有电流/电压在限幅内。

> 上面的参数是**教学用示例**，不是你的电机参数。如果实际电机电压/电流/惯量不同，先按铭牌改参数，再调带宽。

> 复现提示：文中的数值基于 `T_end=0.8 s`、20 kHz、示例电机参数；如果你改了 `J`、`psi_f`、`Vdc` 或 PI 带宽，数值会变，但趋势应类似。

### 7.5 这段代码的关键点

| 位置 | 为什么重要 |
|---|---|
| `theta_e = p*thm` | Park 需要电角度；漏乘极对数是经典 bug |
| `park(iab, theta_e)` | 用控制器“相信”的角度；有感用真实角度，无感用估计角度 |
| `iq_ref` 速度环限幅 | 防止过流/饱和 |
| `vd`/`vq` 解耦 | 高速/加载时减小 d/q 耦合 |
| 电压矢量限幅 | 保持电压矢量方向，避免单轴饱和 |
| `vab_applied` 延迟一拍 | 接近真实 PWM 更新时序 |
| `TL` 在 0.45 s 突加 | 验证速度环抗扰 |

> 示例为了保持代码短，只做了 d/q 单轴 PI 抗饱和；电压矢量限幅后，严格做法还应把 d/q 积分按缩放比例回退（矢量抗饱和）。高母线/低转速时差别不大，弱磁/电压极限附近会有影响。

### 7.6 指标与调试

先写一个最小的指标函数：

```python
def step_metrics(t, y, y_ref, t_step):
    mask = t >= t_step
    y = y[mask]
    y_ref = y_ref[mask]
    err = y_ref - y
    # 只示例：按需要定义上升时间/超调/稳态误差
    return {
        "final": float(y[-1]),
        "max_abs_error": float(np.max(np.abs(err))),
        "mean_abs_error": float(np.mean(np.abs(err))),
    }
```

常见问题：

| 现象 | 可能原因 |
|---|---|
| 转速不动 | Park 角度漏乘极对数；`vq` 符号反；SVPWM 输入用了线电压 |
| 电流环振荡 | 带宽过高、延迟未建模、PI 积分太强 |
| id 不为 0 | 角度偏差、解耦符号错、电流采样偏置 |
| 加速到某转速后上不去 | 电压限幅/反电动势余量不足 |
| 加载后恢复很慢 | 速度环带宽太低/积分限幅 |
| 电流波形削顶 | 电流/电压限幅；母线电压不足 |

### 7.7 练习

1. 把速度环带宽从 20 Hz 改到 50 Hz，观察超调。
2. 把电流环带宽从 800 Hz 改到 1500 Hz，观察噪声/振荡。
3. 去掉解耦前馈，在 1000 rpm 加载，比较 `id`/`iq`。
4. 把 `TL` 改成 `0.1 N·m`，看是否还能达到 1000 rpm。
5. 把 `Vdc` 改成 24 V，观察高速时电压是否够。

---

## 8. S5：无感观测器

### 8.1 先明确“无感”验证规则

- 控制器只能用估计角度 `theta_hat`；
- 真实角度只用于 plant 旋转和误差统计；
- 观测器输入是**实际作用电压** `vab_applied` 和测量电流 `iab`；
- 不允许把真实角度偷偷送给控制器，然后宣称无感。

### 8.2 观测器接口

```python
from dataclasses import dataclass

@dataclass
class ObserverOutput:
    theta_e: float
    omega_e: float
    omega_m: float
    valid: bool
    confidence: float
```

### 8.3 SMO + PLL 的最小实现

```python
import numpy as np

class SmoPll:
    def __init__(self, par, k=20.0, phi=0.2,
                 lpf_wc=2*np.pi*500.0,
                 pll_wn=2*np.pi*50.0, pll_zeta=1.0,
                 speed_lpf_wc=2*np.pi*20.0):
        self.par = par
        self.k = k
        self.phi = phi
        self.lpf_wc = lpf_wc
        self.speed_lpf_wc = speed_lpf_wc
        self.theta = 0.0
        self.omega_e = 0.0
        self.omega_filt = 0.0
        self.i_hat = np.zeros(2)
        self.e_hat = np.zeros(2)
        self.pll_integ = 0.0
        self.pll_kp = 2.0 * pll_zeta * pll_wn
        self.pll_ki = pll_wn * pll_wn

    def reset(self, theta=0.0, iab=None):
        self.theta = theta
        self.omega_e = 0.0
        self.omega_filt = 0.0
        self.i_hat = np.zeros(2) if iab is None else np.array(iab, dtype=float)
        self.e_hat = np.zeros(2)
        self.pll_integ = 0.0

    def update(self, vab, iab, dt):
        # 电流滑模观测器
        err = self.i_hat - iab
        z = self.k * np.tanh(err / self.phi)
        di = (-self.par.Rs_ohm * self.i_hat + vab - z) / self.par.Ld_h
        self.i_hat += di * dt

        # 低通提取等效反电动势
        alpha = 1.0 - np.exp(-self.lpf_wc * dt)
        self.e_hat += alpha * (z - self.e_hat)

        # PLL
        e_norm = np.hypot(self.e_hat[0], self.e_hat[1])
        if e_norm > 0.1:
            eps = -(self.e_hat[0] * np.cos(self.theta)
                    + self.e_hat[1] * np.sin(self.theta)) / e_norm
            self.omega_e = self.pll_kp * eps + self.pll_integ
            self.pll_integ += self.pll_ki * eps * dt
            self.theta = (self.theta + self.omega_e * dt + np.pi) % (2*np.pi) - np.pi

            # LPF 相位补偿：e_hat 滞后，输出角度补回来
            theta_out = (self.theta + np.arctan2(self.omega_e, self.lpf_wc) + np.pi) % (2*np.pi) - np.pi

            # 速度低通：PLL 的 Kp*eps 项有高频纹波，直接进速度环会抖
            beta = 1.0 - np.exp(-self.speed_lpf_wc * dt)
            self.omega_filt += beta * (self.omega_e - self.omega_filt)
            valid = True
        else:
            theta_out = self.theta
            valid = False

        return ObserverOutput(
            theta_e=theta_out,
            omega_e=self.omega_filt,
            omega_m=self.omega_filt / self.par.pole_pairs,
            valid=valid,
            confidence=float(min(1.0, e_norm / 5.0)),
        )
```

> **符号说明**：本教程采用 `e_alpha=-ψω sinθ`、`e_beta=ψω cosθ`。所以 PLL 误差前面有负号。反转时符号会翻转，需要 `sign(omega)` 修正或使用对转向不敏感的 PLL；先只做正转验证。

### 8.4 先并行验证，再闭环

最稳的教学顺序：

1. **有感控制 + 并行观测器**：控制器仍用真实角度，观测器只看 `v/i`，记录角度误差；
2. 误差收敛后，在某个时刻把控制角度切到 `theta_hat`；
3. 记录切换前后的电流/速度冲击；
4. 再做冷启动（I/f 或 HFI）。

并行验证时只画：

- `theta_true` 与 `theta_hat`；
- `wrap(theta_true - theta_hat)`；
- `omega_m` 与 `omega_m_hat`；
- `e_hat` 幅值/`valid`。

如果切换前角度误差已经很小，再切闭环；否则先调观测器，不要急着闭环。

更严格的做法是**离线回放**：先把 `vab_applied`、`iab`、真实角度录下来，再单独喂给观测器，不经过控制器。这样能排除“控制器把观测器带稳了”的假象。

```python
# 录波时
np.savez("run.npz", t=t, vab=vab_log, iab=iab_log, theta=theta_log)

# 回放时
data = np.load("run.npz")
obs = SmoPll(par)
obs.reset(0.0, data["iab"][0])
for k in range(len(data["t"])):
    out = obs.update(data["vab"][k], data["iab"][k], par.Ts)
    err = wrap_pi(data["theta"][k] - out.theta_e)
    # 统计 err 的 RMSE/最大值
```

#### 完整无感版本的关键改动

下面只列出与有感版本的差异。把有感版本的 `run()` 改成这样即可（`SmoPll` 用上面的类）：

```python
def run_sensorless(par):
    n = int(par.T_end_s / par.Ts)
    n_speed = max(1, int(round(0.001 / par.Ts)))
    vmax = par.Vdc_v / SQRT3 * 0.95

    alpha = TWO_PI * 800.0
    cur_d = PI(alpha*par.Ld_h, alpha*par.Rs_ohm, par.Ts, -vmax, vmax)
    cur_q = PI(alpha*par.Lq_h, alpha*par.Rs_ohm, par.Ts, -vmax, vmax)

    # 无感时速度环先降到 10 Hz：观测器速度有滤波/相位滞后
    wn = TWO_PI * 10.0
    zeta = 0.8
    kt = 1.5 * par.pole_pairs * par.psi_f_wb
    spd = PI(2*zeta*wn*par.J_kg_m2/kt, wn*wn*par.J_kg_m2/kt,
             0.001, -par.i_max_a, par.i_max_a)

    x = np.array([0.0, 0.0, 0.0, 0.0])
    vab_applied = np.zeros(2)
    iq_ref = 0.0
    obs = SmoPll(par)
    obs.reset(0.0, np.zeros(2))
    obs_enabled = False       # 一旦切换，就不能因为 valid 抖动而回退真实角度

    for k in range(n):
        t = k * par.Ts
        ia, ib, wm, thm = x
        theta_true = wrap_pi(par.pole_pairs * thm)
        iab = np.array([ia, ib])

        # 观测器只用上一拍实际电压，不能偷看当前指令
        out = obs.update(vab_applied, iab, par.Ts)

        # 0.35 s 后切无感；切换前用真实角度，便于观察收敛
        # 切换后即使 valid 短暂抖动也不回退真实角度（真实系统里没有这个“后门”）
        if (not obs_enabled) and (t > 0.35) and out.valid:
            obs_enabled = True
        if obs_enabled:
            theta_ctrl = out.theta_e
            omega_m_ctrl = out.omega_m
        else:
            theta_ctrl = theta_true
            omega_m_ctrl = wm
        idq = park(iab, theta_ctrl)

        if k % n_speed == 0:
            ref_rpm = 0.0
            if t > 0.05:
                ref_rpm = min(par.speed_ref_rpm,
                              par.speed_ref_rpm * (t - 0.05) / 0.10)
            iq_ref = spd.update(ref_rpm * TWO_PI / 60.0 - omega_m_ctrl)

        vd_pi = cur_d.update(0.0 - idq[0])
        vq_pi = cur_q.update(iq_ref - idq[1])
        we = par.pole_pairs * omega_m_ctrl
        vd = vd_pi - we * par.Lq_h * idq[1]
        vq = vq_pi + we * (par.Ld_h * idq[0] + par.psi_f_wb)
        vnorm = np.hypot(vd, vq)
        if vnorm > vmax:
            vd *= vmax / vnorm
            vq *= vmax / vnorm

        vab_cmd = inv_park(np.array([vd, vq]), theta_ctrl)
        duty = svpwm(vab_cmd, par.Vdc_v)

        TL = 0.05 if t > 0.60 else 0.0
        x = rk4_step(x, vab_applied, TL, par.Ts, par)
        vab_applied = inverter_average(duty, par.Vdc_v)

        # 记录 theta_true - out.theta_e
```

调用方式：

```python
par = PMSMParams(T_end_s=1.0)
r = run_sensorless(par)
```

用这组示例参数（`T_end_s=1.0`，切换 0.35 s，0.6 s 加载）实测：

| 指标 | 结果（示例） |
|---|---|
| 稳态转速 | 约 1000 rpm |
| 切换后角度 RMSE | 约 2.5° 电角度 |
| 切换后角度最大误差 | 约 6° |
| 稳态 `id` | < 0.1 A |
| 0.6 s 加载跌速 | 约 5%～6% |
| 切换瞬间 | 无明显反转/失步 |

> 这组结果说明**观测器角度可用，但速度环不能照搬有感时的 20 Hz**。无感速度反馈经过 PLL 和 LPF，有相位滞后；先把速度环降到 5～10 Hz，稳定后再尝试提高。若一上来就用 20 Hz，常见现象是“空载正常，加载后越跑越偏”。

> 注意：这是“有感启动 + 并行观测 + 热切换”，不是冷启动。冷启动还需要 I/f 或 HFI。

> 切换后如果 `valid` 又变成 `False`，不要回退真实角度；应保持最后角度并计数/报故障，或按设计切回开环。**真实系统里没有“真实角度”这个后门**，否则测试会掩盖观测器失效。

### 8.5 调参顺序

1. **先让 `i_hat` 跟上 `i`**：看三相/αβ 电流误差；调 `k`、`phi`。
2. **再看 `e_hat` 是否正弦、幅值是否约 `ψ|ω|`**：调 LPF 截止频率；截止太低相位滞后大，太高噪声大。
3. **检查角度补偿**：本教程用 `theta_out = theta + atan(omega_e/omega_c)` 补偿 LPF 相位；如果角度有固定偏差，先查这里的符号/截止频率。
4. **最后调 PLL**：`wn` 从 20～50 Hz 起，`ζ≈1`；观察锁定时间和超调。
5. **速度环先慢后快**：无感速度反馈经过 PLL + LPF，相位滞后明显；从 5～10 Hz 开始，稳定后再提高。
6. 若角度误差有固定偏差，检查采样延迟、电压是否用了 `vab_applied`、`Ld/Lq` 是否用错。
7. 若正转正常反转失败，检查角度/PLL 的转向符号。

### 8.6 冷启动为什么要单独做

SMO 依赖反电动势，零速时 `|e|=0`，无法从电流里提取角度。完整无感启动通常是：

```text
ALIGN（d 轴对齐）
  → I/f 开环拖动（低频，电流闭环/限流）
  → 反电动势足够大
  → SMO/PLL 收敛
  → 切换到闭环
```

不要用“观测器初始角度恰好等于真实角度”来冒充冷启动。冷启动测试必须从任意初始角开始。

### 8.7 观测器验收指标

| 指标 | 建议 |
|---|---|
| 角度 RMSE | 中高速 ≤ 5° 电角度（示例） |
| 角度最大误差 | ≤ 10°（示例） |
| 速度误差 | 稳态 ≤ 1%～2% |
| 收敛时间 | 切换/启动后进入误差带的时间 |
| 参数失配 | R/L/psi ±30% 仍稳定 |
| 切换冲击 | 电流/转矩无大尖峰 |
| 低速极限 | 能稳定闭环的最低转速 |

### 8.8 练习

1. 只跑“有感 + 并行观测器”，画角度误差；不要切闭环。
2. 把 LPF 截止从 500 Hz 改到 100 Hz/1 kHz，比较误差和噪声。
3. 把 `psi_f` 改大/改小 30%，观察角度误差。
4. 在 0.3 s 切换，记录 `iq` 冲击；调整切换阈值/平滑。
5. 加电流噪声/偏置，重复测试。

---

## 9. 从模块到完整系统

### 9.1 推荐目录

```text
sim_tutorial/
├─ src/mcsim/
│  ├─ params.py          # 参数 dataclass/YAML
│  ├─ transforms.py
│  ├─ svpwm.py
│  ├─ pmsm.py
│  ├─ pi.py
│  ├─ foc.py             # 控制状态机 + 双闭环
│  ├─ observers.py
│  ├─ scenarios.py       # 场景定义
│  └─ metrics.py         # 指标
├─ tests/
├─ scripts/
│  ├─ run_sensored.py
│  └─ run_sensorless.py
└─ results/
```

### 9.2 场景化

把“跑一次仿真”封装成函数：

```python
def run_scenario(name: str, overrides: dict | None = None):
    par = load_params(overrides)
    if name == "speed_step":
        return run_speed_step(par)
    if name == "sensorless_startup":
        return run_sensorless_startup(par)
    raise ValueError(name)
```

以后加场景只改 `scenarios.py`，不改控制器。

### 9.3 自动指标

每个场景输出：

```json
{
  "rise_time_s": 0.12,
  "overshoot": 0.03,
  "steady_error": 0.01,
  "angle_rmse_deg": 2.1,
  "max_current_a": 8.4
}
```

pytest 里断言：

```python
def test_speed_step():
    r = run_scenario("speed_step")
    assert r.metrics["overshoot"] < 0.05
    assert r.metrics["steady_error"] < 0.01
    assert not np.any(np.isnan(r.data["speed"]))
```

### 9.4 批处理

```python
from itertools import product

for Rs_scale, L_scale in product([0.7, 1.0, 1.3], [0.7, 1.0, 1.3]):
    r = run_scenario("speed_step", {"Rs_scale": Rs_scale, "L_scale": L_scale})
    save_metrics(Rs_scale, L_scale, r.metrics)
```

Windows 多进程要放在 `if __name__ == "__main__":` 下；先用单进程跑通，再考虑 `joblib`。

### 9.5 与 Simulink 对照

现有 `mc_module/mc_foc.slx` 可作为参考：

1. 用同一组参数/工况跑 Simulink；
2. 导出 CSV；
3. Python 读入并对齐时间；
4. 对比速度、id/iq、相电流趋势；
5. 不要逐点对齐开关纹波；先对齐平均值/相位/延迟。

重点检查：

- 极对数是否乘了；
- Park/反 Park 符号；
- SVPWM 缩放和母线电压；
- 采样/延迟；
- 限幅/抗饱和；
- 负载转矩正方向。

### 9.6 代码移植到 C

原则：

- Python 里只做算法验证，不直接上单片机；
- 控制器/观测器写成纯函数/结构体，不依赖 NumPy 绘图；
- C 移植后用同一组输入向量对比输出；
- 注意 `float`/`double`、角度取模、除法保护、NaN；
- 仿真默认 `float64`；移植前用 `np.float32` 再跑一遍，检查量化/舍入是否影响稳定性；
- 定点化是另一个阶段，先浮点对齐。

---

## 10. BLDC 怎么做

> 当前 `sim_tutorial` 可运行工程只覆盖 **PMSM FOC + SMO/PLL**；BLDC 六步/正弦 FOC 是后续扩展，不在现有 12 个测试内。下面给出实现路径，按同样的“单模块→闭环→测试”方法落地。

### 10.1 六步换相

BLDC 的相变量模型：

$$
v_x = R_s i_x + L\frac{di_x}{dt} + e_x(\theta_e) + v_n
$$

六步换相需要：

- Hall 状态/换相表；
- 120° 导通；
- 反电动势过零检测（虚拟中性点/端电压）；
- 过零后 30° 电角度延迟；
- 低速 I/f、高速 BEMF 自同步；
- 过流/堵转保护。

### 10.2 BLDC 的 FOC

- 电流环/速度环/SVPWM 可与 PMSM 共用；
- plant 用相变量/梯形反电动势，否则看不到转矩脉动；
- Hall 只有 60° 分辨率，需插值/观测器；
- 指标要同时看平均转矩、转矩脉动、相电流 THD。

### 10.3 建议顺序

1. 先做 PMSM 有感 FOC（本教程 S4）；
2. 再做 BLDC 六步（更容易看到换相/过零问题）；
3. 最后做 BLDC 正弦 FOC，对比转矩脉动；
4. 不要用理想正弦 dq 模型证明 BLDC FOC“很平”。

---

## 11. 学习计划（4～6 周）

| 周 | 任务 | 产出 |
|---|---|---|
| 1 | 环境 + Python 基础 + RL 仿真 | `rl_sim.py`、曲线、测试 |
| 2 | 变换/SVPWM + PMSM 开环 | 变换/SVPWM 测试、开环加速曲线 |
| 3 | 有感 FOC | 1000 rpm 阶跃、加载曲线、指标 |
| 4 | 观测器并行验证 | 角度/速度误差曲线 |
| 5 | 无感切换 + 鲁棒性 | 切换成功、参数扫描表 |
| 6 | 模块化/报告/BLDC 或 HFI | 一键场景、报告、扩展 |

每天结束时：

- 代码能运行；
- 至少一个测试通过；
- 保存一张曲线/一个指标；
- 记录“今天改变了什么参数，结果如何”。

---

## 12. 调试清单

### 12.1 先查“物理量”

- 角度是机械角还是电角度？
- 速度是 rpm、rad/s 还是电角速度？
- 电压是相电压、线电压还是占空比？
- 电流是峰值、有效值还是标幺值？
- 转矩方向/负载方向是否一致？

### 12.2 再查“时序”

- 控制器用的电流是当前拍还是上一拍？
- 观测器用的电压是 `vab_applied` 还是 `vab_cmd`？
- PWM 更新是否延迟一拍？
- 速度环和电流环是否在同一时刻采样？

### 12.3 最后查“数值”

- `dt` 是否远小于 `L/R`？
- 积分器是否饱和/发散？
- 是否有除零、`sqrt` 负数、`atan2(0,0)`？
- 是否出现 NaN/Inf？
- 步长减半后结果是否收敛？

### 12.4 常用打印

```python
print(f"t={t:.6f} wm={wm:.3f} id={idq[0]:.3f} iq={idq[1]:.3f} "
      f"vd={vd:.2f} vq={vq:.2f} theta={theta_e:.3f}")
```

不要每拍打印 20 kHz 的数据；每 1000 拍打印一次，或者记录到数组后画图。

---

## 13. 常见问题（FAQ）

**Q：Python 做仿真会不会太慢？**

A：算法级/平均模型足够快；开关级/蒙特卡洛会慢。先用 NumPy + 合适步长，必要时 Numba/C++ 热点。不要一上来优化。

**Q：一定要学面向对象吗？**

A：不需要很深。会 `@dataclass`、类、`self`、方法即可。控制器/观测器用类保存状态很自然。

**Q：为什么不用 MATLAB？**

A：可以不用。Python 适合版本控制、自动化测试和批处理；Simulink 仍有图形化和代码生成优势。两者可以后期对照。

**Q：为什么不用现成的电机库？**

A：可以借鉴 `motulator` 等，但自己写一遍才能理解时序、符号和观测器。建议先自己实现最小版本，再对照成熟库。

**Q：代码里为什么有这么多 `np.array`？**

A：NumPy 数组适合向量运算；但控制算法移植 C 时，应改成标量/定长数组。仿真阶段优先可读性。

**Q：为什么 PI 输出要限幅？**

A：电压/电流有物理上限；不限幅会导致积分饱和、恢复慢、过流。速度环和电流环都要。

**Q：观测器一开始角度不对怎么办？**

A：零速反电动势为零，SMO/PLL 无法直接工作。先对齐 + I/f 拖动，或使用 HFI。不要用真实角度初始化来冒充冷启动。

---

## 14. 下一步

完成本教程后，建议按下面顺序扩展：

1. 把 `foc_sensored.py` 拆成模块，加 pytest；
2. 加负载阶跃、正反转、参数扫描；
3. 用同一 `ObserverOutput` 接口实现 Luenberger，和 SMO 对比角度/速度误差；
4. 加 I/f 冷启动，再做真正的无感闭环；
5. 加 BLDC 六步；
6. 加开关级逆变器/死区；
7. 加 EKF/HFI/弱磁；
8. C 移植 + SIL/HIL。

> **记住**：先让一个模块可信，再把模块连成系统；先让有感 FOC 稳定，再谈无感。每一步都留下测试和曲线，后面出问题才能定位。

---

## 附录 A：公式速查

| 内容 | 公式 |
|---|---|
| Clarke | `iα=2/3(ia-0.5ib-0.5ic)`, `iβ=(ib-ic)/√3` |
| Park | `id=iα cosθ+iβ sinθ`, `iq=-iα sinθ+iβ cosθ` |
| 反 Park | `iα=id cosθ-iq sinθ`, `iβ=id sinθ+iq cosθ` |
| PMSM 电压 | `vd=Rs id+Ld did/dt-ωe Lq iq`, `vq=Rs iq+Lq diq/dt+ωe(Ld id+ψf)` |
| 转矩 | `Te=1.5 p[ψf iq+(Ld-Lq)id iq]` |
| 机械 | `J dωm/dt=Te-TL-Bωm`, `θe=pθm` |
| 反电动势 | `eα=-ψf ωe sinθe`, `eβ=ψf ωe cosθe` |
| 电流环 IMC | `Kp=αL`, `Ki=αR` |
| 速度环二阶 | `Kp=2ζωn J/Kt`, `Ki=ωn² J/Kt`, `Kt=1.5pψf` |
| SVPWM 线性区 | 相电压幅值 `≤ Vdc/√3` |

## 附录 B：C 与 Python 对照

| C | Python |
|---|---|
| `for (i=0;i<n;i++)` | `for i in range(n):` |
| `if (x > 0) { ... }` | `if x > 0:` + 缩进 |
| `struct` | `@dataclass` / `class` |
| `double a[N];` | `a = np.zeros(N)` |
| `a[i]` | `a[i]` |
| `printf` | `print` / f-string |
| `#include` | `import` |
| `NULL` | `None` |
| `malloc/free` | 自动内存管理（但注意引用/拷贝） |
| `gdb` | VS Code 调试器 / `pdb` |
| `make` | `pyproject.toml` + `uv`/`pip` |
| `assert` | `assert` / pytest |

## 附录 C：相关笔记

- [Python 电机控制系统仿真方案](Python电机控制系统仿真方案.md)
- [PMSM 矢量控制系统模型和 MATLAB 仿真](PMSM矢量控制系统模型和MATLAB仿真/PMSM矢量控制系统模型和MATLAB仿真.md)
- [SVPWM](FOC与算法/SVPWM.md)
- [无感 FOC 估算方法详解：SMO、PLL、HFI](FOC与算法/无感FOC估算方法详解_SMO_PLL_HFI.md)
- [龙伯格观测器](FOC与算法/龙伯格观测器/龙伯格观测器.md)
- [电流环 PI 参数整定（IMC）](<PI参数整定/电流环PI参数整定(IMC).md>)
- [转速环 PI 参数整定](PI参数整定/转速环PI参数整定.md)
- [mc_foc 调试分析报告](mc_foc_调试分析报告.md)

## 附录 D：外部参考

- `motulator`：<https://github.com/Aalto-Electric-Drives/motulator>
- Python 官方教程：<https://docs.python.org/3/tutorial/>
- NumPy 快速入门：<https://numpy.org/doc/stable/user/quickstart.html>
- Matplotlib 教程：<https://matplotlib.org/stable/tutorials/index.html>
- pytest 文档：<https://docs.pytest.org/>
