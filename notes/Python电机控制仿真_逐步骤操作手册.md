# PMSM FOC 仿真逐步骤操作手册

> **这份文档不是路线规划，而是操作手册。** 每一步都给出：打开哪个文件、执行什么命令、应该看到什么输出、结果不对时先查什么。
>
> **配套可运行工程**：[`sim_tutorial/`](../sim_tutorial/README.md)
>
> **配套原理/代码讲解**：[Python电机控制仿真实战教程](Python电机控制仿真实战教程.md)
>
> **架构与验证方案**：[Python电机控制系统仿真方案](Python电机控制系统仿真方案.md)
>
> **离线参考**：[Python电机控制仿真_从零搭建与离线开发参考](Python电机控制仿真_从零搭建与离线开发参考.md)
>
> **Python 语法**：[Python语法与编程方法_面向电机控制仿真](Python语法与编程方法_面向电机控制仿真.md)
>
> **说明**：下面所有“预期输出”都基于 `sim_tutorial` 的默认示例参数；改了参数后数值会变，但趋势、验收方法和排错思路不变。

---

## 0. 使用说明

### 0.1 本手册会带你完成什么

按顺序做 Lab 0～6，你会得到一个可运行的：

```text
RL 电路仿真
  → Clarke/Park + SVPWM
  → PMSM 开环模型
  → 有感 FOC 双闭环
  → SMO + PLL 无感观测
  → 参数扫描 CSV
```

Lab 7 讲怎么替换成你的真实电机参数；Lab 8 讲怎么往 C 移植。

### 0.2 两种学习方式

**方式 A：先跑通，再拆开（推荐）**

1. 直接用已经建好的 `sim_tutorial/` 工程；
2. 每个 Lab 先运行命令看结果；
3. 再打开对应 `.py` 文件，按手册说明阅读理解；
4. 做“改一个参数/改一行代码”的实验。

**方式 B：从空目录手打**

按 [实战教程](Python电机控制仿真实战教程.md) 的代码块，一个文件一个文件创建。适合想练 Python 打字和调试的人。遇到卡住的地方，用本手册对应 Lab 的运行结果对照。

> 不建议一上来就手打全部模块。先跑通一个最小闭环，再逐步替换成自己写的代码，学习效率更高。

### 0.3 工程文件地图

```text
sim_tutorial/
├─ pyproject.toml
├─ README.md
├─ src/mcsim/
│  ├─ params.py        # 电机/逆变器参数
│  ├─ transforms.py    # Clarke/Park
│  ├─ svpwm.py         # SVPWM + 平均逆变器
│  ├─ pmsm.py          # PMSM αβ 模型 + RK4
│  ├─ pi.py            # 离散 PI + 抗饱和
│  ├─ observers.py     # SMO + PLL
│  ├─ foc.py           # 有感/无感 FOC 主循环
│  └─ plots.py         # 波形保存
├─ scripts/
│  ├─ step01_rl.py
│  ├─ step02_transforms.py
│  ├─ step03_open_loop.py
│  ├─ step04_sensored.py
│  ├─ step05_sensorless.py
│  └─ step06_sweep.py
├─ tests/
│  ├─ test_transforms.py
│  ├─ test_svpwm.py
│  ├─ test_pmsm.py
│  └─ test_closed_loop.py
└─ results/            # 运行后生成 PNG/JSON/CSV
```

### 0.4 从空目录手写时的文件顺序

如果你想按“从零实现”的方式敲代码，不要先写 `foc.py`。按下面顺序创建，每一步都能单独运行/测试：

| 顺序 | 创建文件 | 先验证什么 | 对应 Lab |
|---:|---|---|---|
| 1 | `pyproject.toml`、`src/mcsim/__init__.py` | `pip install -e .` 成功，`python -c "import mcsim"` 不报错 | Lab 0 |
| 2 | `params.py` | 参数 dataclass 能实例化，非法参数会报错 | Lab 3 |
| 3 | `transforms.py` | Clarke/Park 往返测试 | Lab 2 |
| 4 | `svpwm.py` | 占空比范围、平均逆变器还原电压 | Lab 2 |
| 5 | `pmsm.py` + `pi.py` | 堵转、反电动势、转矩、PI 测试 | Lab 3 |
| 6 | `observers.py` | 单独构造 `SmoPll`，先不接闭环 | Lab 5 |
| 7 | `foc.py` | 有感闭环能跑；再打开 sensorless 分支 | Lab 4/5 |
| 8 | `plots.py`、`scripts/step0*.py` | 生成 PNG/JSON/CSV | Lab 4/5/6 |

> `foc.py` 顶部会 import `SmoPll`；从零写的时候先创建 `observers.py`（哪怕先放一个空类），再写 `foc.py`，否则 import 会失败。配套工程已经按最终结构准备好。

每一步的具体代码都对应 [实战教程](Python电机控制仿真实战教程.md) 的 S1～S5。先跑通配套工程，再对照教程把某个文件替换成你自己写的版本，是更省时间的做法。

### 0.5 每个 Lab 的固定流程

每个 Lab 都按这个顺序做：

1. **目标**：这一步要验证什么；
2. **打开文件**：看哪几个函数；
3. **执行命令**：在哪个目录、跑什么；
4. **预期输出**：正常应该看到什么；
5. **改一个东西**：观察变化，建立直觉；
6. **验收**：做到什么程度算通过；
7. **排错**：结果不对时先查什么。

---

## 1. Lab 0：环境安装与第一次运行（约 30～60 分钟）

> 环境安装的完整离线版、已遇错误和处理方法见 [从零搭建与离线开发参考](Python电机控制仿真_从零搭建与离线开发参考.md) 第 1、5、6 章。

### 1.1 目标

- 在 Windows 上装好 Python + VS Code；
- 创建/打开 `sim_tutorial` 工程；
- 安装依赖；
- 跑通 12 个测试；
- 生成第一张 RL 曲线。

### 1.2 安装软件

按顺序安装：

1. **Python 3.12.x（64 位）**
   - 下载：<https://www.python.org/downloads/windows/>
   - 安装时勾选 **Add python.exe to PATH**。
   - 装完重开 PowerShell，执行：

   ```powershell
   py -3.12 --version
   py -3.12 -c "import sys; print(sys.executable)"
   ```

   应看到 `Python 3.12.x` 和 Python 安装路径。

2. **VS Code**
   - 下载：<https://code.visualstudio.com/>
   - 安装后执行：

   ```powershell
   code --install-extension ms-python.python
   code --install-extension ms-python.vscode-pylance
   code --install-extension ms-toolsai.jupyter
   code --install-extension charliermarsh.ruff
   ```

3. **Git（可选，但建议）**

   ```powershell
   winget install --id Git.Git -e
   ```

4. **uv（可选）**

   ```powershell
   winget install --id astral-sh.uv -e
   uv --version
   ```

   本手册下面的命令用普通 `venv + pip`，不依赖 uv。

5. **不需要安装**
   - 不需要 MATLAB/Simulink；
   - 不需要 Anaconda；
   - 不需要 CUDA、PyTorch、TensorFlow。

### 1.3 创建/打开工程

如果工程已经在仓库里：

```powershell
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial
```

如果要从零创建目录，先建目录并把本手册配套代码放进去；对新手建议直接用仓库中的工程。

### 1.4 创建虚拟环境并安装

在 `sim_tutorial` 目录执行：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev]"
```

逐条说明：

- `py -3.12 -m venv .venv`：在工程目录创建独立 Python 环境；类似给工程单独一套“运行时库”；
- `.\.venv\Scripts\Activate.ps1`：激活环境；命令行前面会出现 `(.venv)`；
- `pip install -e ".[dev]"`：以可编辑模式安装当前工程，并安装 pytest。`-e` 表示修改 `src/mcsim` 后立刻生效，不用重装。

如果 PowerShell 报执行策略错误：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

然后重新激活。

### 1.5 VS Code 选择解释器

1. 用 VS Code 打开 `sim_tutorial` 文件夹；
2. `Ctrl+Shift+P`；
3. 输入 `Python: Select Interpreter`；
4. 选择：

   ```text
   sim_tutorial\.venv\Scripts\python.exe
   ```

5. 打开 VS Code 终端（`` Ctrl+` ``），确认前面有 `(.venv)`。

### 1.6 第一次跑测试

```powershell
pytest -q
```

预期输出：

```text
............                                                             [100%]
12 passed in ...s
```

> 如果你看到 `ModuleNotFoundError: mcsim`，说明没有在 `sim_tutorial` 目录执行，或者没有 `pip install -e .`。先确认当前目录和虚拟环境。

### 1.7 跑第一张曲线

```powershell
python scripts/step01_rl.py
```

预期输出（数值可能因版本略有差异）：

```text
exact final: 1.434720 A
euler final: 1.434720 A
rk4   final: 1.434720 A
euler max error: 2.171e-03 A
rk4   max error: 2.002e-11 A
saved results\rl_step.png
```

打开：

```text
sim_tutorial\results\rl_step.png
```

应看到三条几乎重合的曲线：解析解、欧拉、RK4；电流从 0 上升到约 1.435 A。

### 1.8 验收

- [ ] `py -3.12 --version` 正常；
- [ ] VS Code 解释器指向 `.venv`；
- [ ] `pytest -q` 显示 12 passed；
- [ ] `results/rl_step.png` 存在；
- [ ] 终端当前目录是 `sim_tutorial`。

### 1.9 排错表

| 现象 | 先查什么 | 处理 |
|---|---|---|
| `python` 打开应用商店 | Windows 应用别名 | 用 `py -3.12` |
| `Activate.ps1 cannot be loaded` | PowerShell 策略 | 执行 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError: numpy` | 解释器/环境不对 | 重新激活 `.venv`，VS Code 重新选解释器 |
| `ModuleNotFoundError: mcsim` | 没安装工程/目录不对 | 在 `sim_tutorial` 下 `pip install -e ".[dev]"` |
| `pytest` 不是命令 | pytest 没装到当前环境 | `python -m pytest -q` 或重装 `.[dev]` |
| 图片看不到 | 没运行脚本/目录不对 | 确认 `results\rl_step.png` |
| 中文路径报错 | 工具兼容性 | 工程放到 `D:\` 下的短英文路径 |

---

## 2. Lab 1：Python 最小知识 + 改造 RL 仿真（约 1～2 小时）

### 2.1 目标

- 看懂一个 40 行的 Python 仿真脚本；
- 知道变量、数组、循环、函数、`if __name__` 在脚本里长什么样；
- 通过改 `dt` 亲眼看到数值积分发散；
- 会加一个 pytest 测试。

### 2.2 打开文件

用 VS Code 打开：

```text
sim_tutorial/scripts/step01_rl.py
```

按下面顺序读，不要一行一行查所有语法：

#### 第 1 段：常量

```python
R = 6.97
L = 1.7e-3
V = 10.0
T_END = 0.01
DT = 2e-6
```

C 对照：

```c
const double R = 6.97;
const double L = 1.7e-3;
```

Python 没有 `const`，但全大写是“不要改”的约定。

#### 第 2 段：时间数组

```python
N = int(T_END / DT)
t = np.arange(N + 1) * DT
```

- `int()` 是强制转换；
- `np.arange(N+1)` 生成 `0..N`；
- 乘 `DT` 得到时间数组。

#### 第 3 段：欧拉循环

```python
i_euler = np.zeros(N + 1)
for k in range(N):
    di = (V - R * i_euler[k]) / L
    i_euler[k + 1] = i_euler[k] + DT * di
```

C 对照：

```c
double i_euler[N+1] = {0};
for (int k = 0; k < N; k++) {
    double di = (V - R*i_euler[k]) / L;
    i_euler[k+1] = i_euler[k] + DT*di;
}
```

注意：`range(N)` 不包含 `N`；索引从 0 开始。

#### 第 4 段：函数和 RK4

```python
def f(i):
    return (V - R * i) / L
```

Python 用缩进表示函数体，没有花括号；`return` 返回结果。

#### 第 5 段：画图

```python
fig, ax = plt.subplots()
ax.plot(t * 1e3, i_exact, label="exact")
...
fig.savefig("results/rl_step.png", dpi=120)
```

`fig` 是画布，`ax` 是坐标轴；`label` 配合 `legend()` 显示图例；`savefig` 保存文件。

### 2.3 操作：先正常运行

```powershell
python scripts/step01_rl.py
```

看到 1.7 节的输出即可。

### 2.4 操作：把步长改大，看欧拉发散

在 `scripts/step01_rl.py` 中把：

```python
DT = 2e-6
```

改成：

```python
DT = 1e-3
```

再运行：

```powershell
python scripts/step01_rl.py
```

预期：

- 欧拉最终值会变成很大的负数/正数振荡（示例约 `-1.18e5` 量级）；
- `euler max error` 会非常大（约 `1.18e5`）；
- RK4 也会因为步长相对时间常数太大而明显偏差，但不一定像欧拉那样爆炸。

原因：RL 时间常数：

```text
tau = L/R = 1.7e-3 / 6.97 ≈ 0.244 ms
```

前向欧拉的稳定条件约为 `dt < 2*tau ≈ 0.49 ms`；`1 ms` 已经超过，所以发散。

**改回 `2e-6`。**

### 2.5 操作：改电压/电阻

把：

```python
V = 10.0
```

改成：

```python
V = 5.0
```

运行，观察最终电流从约 1.435 A 变成约 0.717 A。再改回。

### 2.6 操作：加一个测试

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

执行：

```powershell
pytest tests/test_rl.py -q
```

预期：

```text
1 passed
```

再跑全量：

```powershell
pytest -q
```

预期：

```text
13 passed
```

### 2.7 验收

- [ ] 能解释 `np.zeros(N+1)` 和 `range(N)`；
- [ ] 知道 `dt` 太大会让欧拉发散；
- [ ] 能独立加一个 pytest 测试；
- [ ] 改回 `DT=2e-6` 和 `V=10.0` 后全量测试通过。

---

## 3. Lab 2：Clarke/Park + SVPWM（约 1 小时）

### 3.1 目标

- 验证坐标变换可逆；
- 验证 SVPWM 占空比和平均逆变器；
- 建立“角度/缩放错，后面全错”的直觉。

### 3.2 打开文件

```text
sim_tutorial/src/mcsim/transforms.py
sim_tutorial/src/mcsim/svpwm.py
sim_tutorial/scripts/step02_transforms.py
```

先看 `transforms.py`：

- `clarke`：三相 → αβ；
- `inv_clarke`：αβ → 三相；
- `park`：αβ → dq；
- `inv_park`：dq → αβ；
- `wrap_pi`：角度限制到 `[-π, π)`。

再看 `svpwm.py`：

- `svpwm`：输入 αβ 电压，输出三相占空比；
- `inverter_average`：占空比 → 一个 PWM 周期的平均 αβ 电压。

### 3.3 运行

```powershell
python scripts/step02_transforms.py
```

预期输出：

```text
clarke: [1. 0.]
inverse clarke: [ 1.  -0.5 -0.5]
park: [ 1.2 -0.7]
wrap(pi): -3.141592653589793
duty: [0.9330127 0.0669873 0.0669873]
duty bounds: 0.06698729810778065 0.9330127018922194
average voltage: [27.71281292  0.        ]
expected alpha: 27.71281292110204
```

逐行解释：

- 平衡三相电流 `[1, -0.5, -0.5]` 经 Clarke 得到 `[1, 0]`，说明幅值不变；
- Park 再反 Park 能回到 `[1.2, -0.7]`；
- `wrap(pi)` 得到 `-π`，不是 `+π`；这是正常的边界约定；
- 最大线性电压 `48/√3 ≈ 27.71 V` 时，占空比最大约 0.933、最小约 0.067；
- 平均逆变器能把电压还原回 `[27.71, 0]`。

### 3.4 跑测试

```powershell
pytest tests/test_transforms.py tests/test_svpwm.py -q
```

预期：

```text
6 passed
```

### 3.5 实验：故意写反 Park 符号

打开 `transforms.py`，把 `park` 第一行改成：

```python
# 临时实验：故意写错
return np.array([
    iab[0] * c - iab[1] * s,
    iab[0] * s + iab[1] * c,
])
```

运行：

```powershell
pytest tests/test_transforms.py -q
```

预期：`test_clarke_park_roundtrip` 失败。**看完后改回原样。**

这个实验说明：Park 的正负号不是“随便选一个”，必须和 Clarke、反 Park、观测器、转矩公式一起统一。

### 3.6 实验：去掉 SVPWM 共模注入

打开 `svpwm.py`，把：

```python
offset = -(vabc.max() + vabc.min()) / 2.0
```

改成：

```python
offset = 0.0
```

运行：

```powershell
pytest tests/test_svpwm.py -q
```

预期：`test_inverter_average_returns_command_in_linear_range` 可能失败，或者占空比范围/电压不再匹配。**改回原样。**

### 3.7 验收

- [ ] 能解释 Clarke/Park 的输入输出维度；
- [ ] 知道 `wrap(pi) = -pi`；
- [ ] 知道 SVPWM 输出是占空比，不是电压；
- [ ] 6 个测试通过。

---

## 4. Lab 3：PMSM 开环模型（约 1～2 小时）

### 4.1 目标

- 看懂 PMSM 的 αβ 状态方程；
- 跑通 RK4；
- 用固定 q 轴电压让电机转起来；
- 确认 Park、SVPWM、逆变器、转矩方向没有整体接反。

### 4.2 打开文件

```text
sim_tutorial/src/mcsim/params.py
sim_tutorial/src/mcsim/pmsm.py
sim_tutorial/scripts/step03_open_loop.py
```

重点看 `pmsm.py` 的 `pmsm_deriv`：

```python
ia, ib, wm, thm = x
theta_e = par.pole_pairs * thm
omega_e = par.pole_pairs * wm
emf_a = -par.psi_f_wb * omega_e * np.sin(theta_e)
emf_b = par.psi_f_wb * omega_e * np.cos(theta_e)
dia = (vab[0] - par.Rs_ohm * ia - emf_a) / par.Ld_h
dib = (vab[1] - par.Rs_ohm * ib - emf_b) / par.Lq_h
```

再看 `rk4_step`：它做四次斜率计算，和 C 里的 RK4 完全一样。

`step03_open_loop.py` 的关键是：

```python
vab_cmd = inv_park(np.array([0.0, 2.0]), theta_e)
duty = svpwm(vab_cmd, par.Vdc_v)
x = rk4_step(x, vab_applied, 0.0, par.Ts, par)
vab_applied = inverter_average(duty, par.Vdc_v)
```

这里**没有电流环、没有速度环**，只是每拍给 q 轴 2 V，看电机是否能加速。

### 4.3 运行

```powershell
python scripts/step03_open_loop.py
```

预期（示例参数）：

```text
final speed: 238.24 rpm
final iq: 0.002 A
saved results/open_loop.png
```

打开 `results/open_loop.png`：

- 速度从 0 上升，随后趋于约 238 rpm；
- `iq` 先有加速电流，随后因为反电动势接近 2 V 而接近 0。

> 238 rpm 不是“目标转速”，只是固定 2 V 电压下的自然平衡点。它证明电压方向、Park 角度、转矩符号基本正确。

### 4.4 跑测试

```powershell
pytest tests/test_pmsm.py -q
```

预期：

```text
4 passed
```

测试包括：

- 堵转时 `iα → V/R`；
- 反电动势幅值 `|e| = ψ|ω|`；
- 正 `iq` 产生正转矩；
- PI 抗饱和。

### 4.5 实验：把 q 轴电压从 2 V 改到 4 V

打开 `step03_open_loop.py`，把：

```python
vab_cmd = inv_park(np.array([0.0, 2.0]), theta_e)
```

改成：

```python
vab_cmd = inv_park(np.array([0.0, 4.0]), theta_e)
```

运行：

```powershell
python scripts/step03_open_loop.py
```

预期：

- 最终转速明显高于 238 rpm；
- 加速段 `iq` 更大；
- 最终 `iq` 可能仍接近 0（反电动势重新平衡），具体取决于 B 和电压。

**改回 2 V。**

### 4.6 实验：把转动惯量 `J` 改大

打开 `src/mcsim/params.py`，把：

```python
J_kg_m2: float = 1.0e-4
```

改成：

```python
J_kg_m2: float = 2.0e-4
```

运行 `step03`，观察加速变慢；运行 `pytest -q`，确认测试仍通过（测试没依赖加速时间）。**改回 `1e-4`。**

### 4.7 验收

- [ ] 能说出状态 `x` 的四个分量；
- [ ] 能解释为什么固定 q 轴电压最终 `iq→0`；
- [ ] 4 个 PMSM/PI 测试通过；
- [ ] 知道 αβ 代码只适用于 SPMSM。

---

## 5. Lab 4：有感 FOC 双闭环（约 2～4 小时）

这是核心 Lab。完成后，你就有了一个能跟踪 1000 rpm、能抗负载的 FOC 仿真。

### 5.1 目标

- 看懂 `run_foc` 每一拍做了什么；
- 跑通有感 FOC；
- 会看速度/电流/电压曲线；
- 会改速度环带宽、负载转矩、电流环带宽并解释结果。

### 5.2 打开文件

```text
sim_tutorial/src/mcsim/pi.py
sim_tutorial/src/mcsim/foc.py
sim_tutorial/src/mcsim/plots.py
sim_tutorial/scripts/step04_sensored.py
```

先看 `pi.py`：`update()` 的顺序是“先积分 → 算输出 → 饱和 → 把积分拉回”。

再看 `foc.py`，找到 `run_foc`，按下面的顺序读：

#### 第 1 步：初始化

```python
n = int(t_end / par.Ts)
n_speed = max(1, int(round(0.001 / par.Ts)))
vmax = par.Vdc_v / SQRT3 * 0.95
```

- 电流环每 `Ts=50 µs` 执行；
- 速度环每 1 ms 执行；
- 电压矢量限幅 `Vdc/√3*0.95`。

#### 第 2 步：PI 初值

```python
alpha = TWO_PI * 800.0
cur_d = PI(alpha * par.Ld_h, alpha * par.Rs_ohm, par.Ts, -vmax, vmax)
cur_q = PI(alpha * par.Lq_h, alpha * par.Rs_ohm, par.Ts, -vmax, vmax)
```

这就是 IMC 的 `Kp=αL, Ki=αR`。

#### 第 3 步：采样和角度

```python
ia, ib, wm, thm = x
theta_true = wrap_pi(par.pole_pairs * thm)
iab = np.array([ia, ib])
idq = park(iab, theta_ctrl)
```

有感时 `theta_ctrl = theta_true`。

#### 第 4 步：速度环

```python
if k % n_speed == 0:
    iq_ref = spd.update(ref_rpm * TWO_PI / 60.0 - omega_m_ctrl)
```

只有每 1 ms 更新一次 `iq*`；中间保持。

#### 第 5 步：电流环 + 解耦

```python
vd_pi = cur_d.update(0.0 - idq[0])
vq_pi = cur_q.update(iq_ref - idq[1])
we = par.pole_pairs * omega_m_ctrl
vd = vd_pi - we * par.Lq_h * idq[1]
vq = vq_pi + we * (par.Ld_h * idq[0] + par.psi_f_wb)
```

#### 第 6 步：电压矢量限幅

```python
vnorm = np.hypot(vd, vq)
if vnorm > vmax:
    vd *= vmax / vnorm
    vq *= vmax / vnorm
```

注意是**等比例缩放**，不是 d/q 各自独立限幅；否则电压矢量方向会变。

#### 第 7 步：反 Park + SVPWM

```python
vab_cmd = inv_park(np.array([vd, vq]), theta_ctrl)
duty = svpwm(vab_cmd, par.Vdc_v)
```

#### 第 8 步：延迟一拍 + plant

```python
load_torque = par.load_torque_nm if t > load_step_time else 0.0
x = rk4_step(x, vab_applied, load_torque, par.Ts, par)
vab_applied = inverter_average(duty, par.Vdc_v)
```

本拍 plant 用的是上一拍 `vab_applied`；新占空比在下一拍才生效。**不要为了“看起来响应快”把它改成同一拍。**

### 5.3 运行

```powershell
python scripts/step04_sensored.py
```

预期输出（数值可能因平台有极小差异）：

```json
{
  "final_speed_rpm": 1000.0,
  "final_speed_error_rpm": 1.1e-13,
  "max_id_a": 0.0053,
  "max_iq_a": 1.0447,
  "final_id_a": 0.0,
  "final_iq_a": 0.4254,
  "angle_rmse_deg": 0.0,
  "max_angle_error_deg": 0.0,
  "min_speed_after_load_rpm": 983.2,
  "max_voltage_v": 8.91,
  "invalid_samples_after_switch": 0,
  "has_nan": false,
  "switch_time_s": 0.0,
  "load_step_time_s": 0.45
}
```

打开 `results/sensored.png`，应该看到：

1. 速度从 0 斜坡上升到 1000 rpm，约 0.15 s 到目标，约 3% 超调，0.2 s 后稳定；
2. `id` 接近 0；`iq` 在加速时约 1 A，稳态约 0.425 A；
3. 0.45 s 加 0.05 N·m 负载，速度短暂跌到约 983 rpm，随后恢复；
4. `vd/vq` 在限幅内。

### 5.4 跑测试

```powershell
pytest tests/test_closed_loop.py -q
```

预期：

```text
2 passed
```

这两个测试分别检查有感速度跟踪和无感角度/速度；无感部分在 Lab 5 会详细看。

### 5.5 实验 1：速度环带宽从 20 Hz 改到 10 Hz

打开 `scripts/step04_sensored.py`，把：

```python
result = run_foc(par)
```

改成：

```python
result = run_foc(par, speed_bw_hz=10.0)
```

运行 `python scripts/step04_sensored.py`，观察。示例工程的实测趋势：

| 速度环带宽 | 0.15 s 后最大超调 | 加载后最低转速 |
|---:|---:|---:|
| 10 Hz | 约 69 rpm | 约 967 rpm |
| 20 Hz | 约 35 rpm | 约 983 rpm |
| 30 Hz | 约 24 rpm | 约 988 rpm |

在这个**理想平均模型**里，30 Hz 看起来更好；但真实系统有采样延迟、噪声、死区，带宽越高越容易振荡。不要只看“响应快”，要看相位裕度和噪声放大。**改回默认 20 Hz。**

### 5.6 实验 2：负载从 0.05 改到 0.10 N·m

在 `step04_sensored.py` 中：

1. 文件顶部加：

   ```python
   from dataclasses import replace
   ```

2. 把 `par = PMSMParams()` 改成：

   ```python
   par = replace(PMSMParams(), load_torque_nm=0.10)
   ```

运行，观察：

- 稳态 `iq` 约翻倍（约 0.84 A）；
- 加载瞬间跌速更大（参考 sweep 的 `min_speed_after_load_rpm≈966 rpm`）；
- 最终仍能回到 1000 rpm（本示例电压余量足够）。

### 5.7 实验 3：电流环带宽从 800 Hz 改到 1500 Hz

打开 `src/mcsim/foc.py`，把：

```python
alpha = TWO_PI * 800.0
```

改成：

```python
alpha = TWO_PI * 1500.0
```

运行 `step04`，观察电流响应/噪声。由于当前是平均模型、没有开关纹波和噪声，可能看起来仍然稳定；这正说明**仿真必须逐步加非理想因素**，不能只看理想模型。**改回 800 Hz。**

### 5.8 验收

- [ ] 能按 8 个步骤复述 `run_foc`；
- [ ] 有感指标达到：稳态 1000 rpm、`id` 接近 0、加载能恢复；
- [ ] 能解释速度环/电流环带宽对超调/恢复的影响；
- [ ] 全量测试 12 passed（如果你加了 Lab 1 的测试则 13 passed）。

---

## 6. Lab 5：SMO + PLL 无感观测（约 4～8 小时）

### 6.1 目标

- 看懂 SMO 电流观测器和 PLL；
- 先并行观察，再热切换到无感；
- 会看角度误差、速度估计、`valid`；
- 知道为什么无感速度环要降带宽，以及冷启动为什么难。

### 6.2 打开文件

```text
sim_tutorial/src/mcsim/observers.py
sim_tutorial/src/mcsim/foc.py（看 sensorless 分支）
sim_tutorial/scripts/step05_sensorless.py
```

重点看 `SmoPll.update` 的四段：

#### 第 1 段：电流滑模观测器

```python
err = self.i_hat - iab
z = self.k * np.tanh(err / self.phi)
di = (-self.par.Rs_ohm * self.i_hat + vab - z) / self.par.Ld_h
self.i_hat += di * dt
```

#### 第 2 段：低通提取反电动势

```python
alpha = 1.0 - np.exp(-self.lpf_wc * dt)
self.e_hat += alpha * (z - self.e_hat)
```

#### 第 3 段：PLL

```python
eps = -(e_hat[0]*cos(theta) + e_hat[1]*sin(theta)) / e_norm
omega_e = kp*eps + integ
integ += ki*eps*dt
theta += omega_e*dt
```

#### 第 4 段：相位补偿 + 速度低通

```python
theta_out = theta + atan2(omega_e, lpf_wc)
omega_filt += beta * (omega_e - omega_filt)
```

### 6.3 运行

```powershell
python scripts/step05_sensorless.py
```

预期（示例参数）：

```json
{
  "final_speed_rpm": 1000.37,
  "final_speed_error_rpm": 0.37,
  "max_id_a": 0.0656,
  "max_iq_a": 1.0376,
  "final_id_a": -0.0216,
  "final_iq_a": 0.4334,
  "angle_rmse_deg": 2.55,
  "max_angle_error_deg": 6.13,
  "min_speed_after_load_rpm": 945.22,
  "max_voltage_v": 9.02,
  "invalid_samples_after_switch": 0,
  "has_nan": false,
  "switch_time_s": 0.35,
  "load_step_time_s": 0.6
}
```

打开 `results/sensorless.png`，应该看到：

1. 0.35 s 前控制器用真实角度，观测器并行运行；
2. 0.35 s 后切到 `theta_hat`，角度误差收敛到几度；
3. 速度估计与真实速度基本重合；
4. 0.6 s 加载后跌速约 5%～6%，随后恢复。

### 6.4 跑测试

```powershell
pytest tests/test_closed_loop.py -q
```

预期 2 passed。其中无感测试检查：

- 角度 RMSE < 5°；
- 最大角度误差 < 10°；
- 最终转速 > 970 rpm；
- 切换后无效观测采样数为 0。

### 6.5 实验 1：把无感速度环带宽改到 20 Hz

打开 `scripts/step05_sensorless.py`，把：

```python
result = run_foc(par, sensorless=True, t_end=1.0, switch_time=0.35)
```

改成：

```python
result = run_foc(
    par, sensorless=True, t_end=1.0, switch_time=0.35, speed_bw_hz=20.0
)
```

运行，观察。示例工程实测：

- 最终转速约 **1250 rpm**，不是 1000 rpm；
- 加载后最低约 **775 rpm**；
- 最大 `iq` 约 **3.7 A**，明显在“追”一个滞后的速度反馈；
- 原因是观测器速度经过 PLL + LPF，存在相位滞后，不能套用有感 20 Hz 的速度环。

**改回默认（10 Hz）。** 先让无感速度环稳定，再逐步提高；不要用“加大增益”解决观测器滞后。

### 6.6 实验 2：改 PLL 带宽

打开 `src/mcsim/observers.py`，把：

```python
pll_wn: float = 2.0 * np.pi * 50.0,
```

改成：

```python
pll_wn: float = 2.0 * np.pi * 25.0,
```

运行 `step05`，观察角度误差/锁定时间；再改成 100 Hz，观察噪声/稳定性。**改回 50 Hz。**

### 6.7 实验 3：改切换时间

把 `switch_time=0.35` 改成 `0.20` 或 `0.50`，观察：

- 切换太早：反电动势/观测器还没收敛，角度误差大；
- 切换太晚：浪费有感运行时间，但更稳。

**改回 0.35。**

### 6.8 重要限制

本 Lab 是：

```text
有感启动 → 观测器并行 → 热切换
```

不是冷启动。零速时反电动势为 0，SMO 无法工作。真正的冷启动需要：

```text
ALIGN → I/f 开环拖动 → SMO/PLL 收敛 → 切换
```

这是 Lab 7 之后的扩展，不要用“观测器初始角度刚好等于真实角度”来冒充冷启动。

### 6.9 验收

- [ ] 能解释 `z`、`e_hat`、`eps`、`theta_out` 各自是什么；
- [ ] 知道观测器用的是 `vab_applied` 而不是当前指令；
- [ ] 无感指标达到角度 RMSE < 5°、最终转速 > 970 rpm；
- [ ] 能解释为什么无感速度环先用 10 Hz。

---

## 7. Lab 6：参数扫描与结果输出（约 1 小时）

### 7.1 目标

- 用脚本批量跑不同负载；
- 输出 CSV；
- 理解“指标化验证”比盯曲线可靠。

### 7.2 运行

```powershell
python scripts/step06_sweep.py
```

预期：

```text
load=0.00 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.005 A
load=0.05 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.005 A
load=0.10 Nm  final=1000.0 rpm  iq_max=1.04 A  id_max=0.006 A
saved results\sweep.csv
```

打开 `results/sweep.csv`，重点看：

- `final_speed_rpm`：是否都在 1000；
- `final_iq_a`：是否随负载近似线性增加（0 → 0.425 → 0.842 A）；
- `min_speed_after_load_rpm`：负载越大，跌速越大（1000 → 983 → 966）；
- `has_nan`：必须全为 False。

### 7.3 操作：加一行 0.15 N·m

打开 `scripts/step06_sweep.py`，把：

```python
for load in [0.0, 0.05, 0.10]:
```

改成：

```python
for load in [0.0, 0.05, 0.10, 0.15]:
```

运行，观察是否还能维持 1000 rpm、`iq` 是否继续上升、`max_voltage_v` 是否接近限幅。

### 7.4 操作：把 CSV 变成报告

你可以先不写复杂报告，直接：

```powershell
python -c "import pandas as pd; print(pd.read_csv('results/sweep.csv').to_string())"
```

如果没装 pandas，也可以直接用 Excel 打开 CSV。

### 7.5 验收

- [ ] 能解释 `final_iq_a` 与负载的关系；
- [ ] 能判断什么情况下电压余量不够；
- [ ] CSV 中无 NaN；
- [ ] 能新增一个负载点。

---

## 8. Lab 7：替换成真实电机参数（约半天～数天）

### 8.1 目标

- 把示例参数换掉；
- 先让有感 FOC 稳定，再尝试无感；
- 建立“参数—波形—保护”的对应关系。

### 8.2 编辑文件

打开：

```text
sim_tutorial/src/mcsim/params.py
```

逐项替换：

```python
pole_pairs: int = 4
Rs_ohm: float = 0.5
Ld_h: float = 1.0e-3
Lq_h: float = 1.0e-3
psi_f_wb: float = 0.02
J_kg_m2: float = 1.0e-4
B_Nm_s: float = 1.0e-5
Vdc_v: float = 48.0
fsw_hz: float = 20_000.0
i_max_a: float = 10.0
speed_ref_rpm: float = 1000.0
load_torque_nm: float = 0.05
```

参数从哪来：

| 参数 | 来源/测量 |
|---|---|
| `pole_pairs` | 铭牌、Hall 序列、反电动势周期；注意是极对数不是极数 |
| `Rs_ohm` | 万用表/毫欧计测相电阻，必要时换算线电阻 |
| `Ld_h`, `Lq_h` | LCR 表在不同转子位置测；或厂家数据；SPMSM 可近似相等 |
| `psi_f_wb` | 厂家 `Ke` 数据或反电动势实测辨识；不要和 `Kt` 混单位 |
| `J_kg_m2` | 厂家数据/加速实验；含联轴器和负载折算 |
| `B_Nm_s` | 自由停车实验估算；不确定可先取很小 |
| `Vdc_v` | 实际母线电压，不是 311 V 硬编码 |
| `fsw_hz` | 实际 PWM 频率 |
| `i_max_a` | 电流传感器/功率级/电机允许值的最小值 |
| `speed_ref_rpm` | 先从低转速开始，不要直接额定/高速 |

> **不要直接拿示例参数上真实硬件。** 仿真参数错了通常只是曲线不对；真实硬件参数错了可能过流/炸管。

### 8.3 第一次运行顺序

1. 先把 `speed_ref_rpm` 设到很低（如 100～300 rpm），`load_torque_nm=0`；
2. 跑 `step04_sensored.py`；
3. 看 `max_iq_a`、`max_voltage_v` 是否远离限幅；
4. 看速度是否稳定、`id` 是否接近 0；
5. 逐步提高转速/负载；
6. 最后才打开无感 `step05`。

### 8.4 参数不对的典型现象

| 现象 | 优先检查 |
|---|---|
| 电流环振荡/啸叫 | `Ld/Lq` 太小、带宽太高、延迟未建模 |
| 转速上不去/电压饱和 | `psi_f` 太大、`Vdc` 不够、速度环输出限幅 |
| `id` 不为 0 | 极对数/角度偏置、Park 符号、电流偏置 |
| 转矩方向反 | `iq` 符号、相序、Park 角度 |
| 无感角度差 180° | 反电动势符号/转向/初始角 |
| 无感低速失效 | 正常；SMO 依赖反电动势，低速需 I/f/HFI |

### 8.5 验收

- [ ] 低速有感稳定，`id` 接近 0；
- [ ] 电流/电压不超限；
- [ ] 加载后能恢复；
- [ ] 记录一组真实参数和对应波形；
- [ ] 再尝试无感，且知道当前最低可用转速。

---

## 9. Lab 8：从 Python 到 C（后续）

### 9.1 目标

- 把控制/观测算法从 Python 移植到 C；
- 用同一组输入对比输出；
- 不把仿真代码直接当固件。

### 9.2 映射关系

| Python | C |
|---|---|
| `PI.update` | `pi_update(PI *p, float err)` |
| `park/inv_park` | 标量 sin/cos + 2×2 运算 |
| `SmoPll.update` | 结构体 + 定长数组 |
| `run_foc` | 定时器中断/控制任务 |
| `PMSMParams` | `const` 参数结构体/宏 |
| `SimResult` | 日志缓冲区/上位机协议 |

### 9.3 操作

1. 选一个纯函数（如 `clarke`）先移植；
2. 在 C 里用固定输入数组跑一遍；
3. Python 用同一输入跑一遍；
4. 比较输出（浮点用容差）；
5. 再移植 `PI`、`park`、`SVPWM`；
6. 最后移植观测器；
7. 所有算法在 SIL 阶段用同一组录波对比。

### 9.4 注意

- C 用 `float` 时，Python 用 `np.float32` 再跑一遍；
- 角度取模、除零、NaN、饱和要显式处理；
- 中断里不要动态分配内存、不要 `printf`；
- 定点化是独立阶段，先浮点对齐。

---

## 10. 命令速查

```powershell
# 进入工程
cd D:\yzhelloworld_github\motor_control_src\sim_tutorial

# 激活环境
.\.venv\Scripts\Activate.ps1

# 安装/更新
pip install -e ".[dev]"

# 全量测试
pytest -q

# 单组测试
pytest tests/test_transforms.py tests/test_svpwm.py -q
pytest tests/test_pmsm.py -q
pytest tests/test_closed_loop.py -q

# 分步运行
python scripts/step01_rl.py
python scripts/step02_transforms.py
python scripts/step03_open_loop.py
python scripts/step04_sensored.py
python scripts/step05_sensorless.py
python scripts/step06_sweep.py

# 查看结果
dir results
```

---

## 11. 常见问题总表

| 问题 | 先查 |
|---|---|
| 测试找不到 `mcsim` | 是否在 `sim_tutorial` 目录、是否 `pip install -e .` |
| 曲线不生成 | 当前目录、`results/` 是否存在（脚本会自动建） |
| 速度不上升 | 极对数、Park 符号、`vq` 方向、电压限幅 |
| `id` 很大 | 角度偏置、电流采样偏置、解耦符号 |
| 电流环振荡 | 带宽太高、延迟没算、PI 积分太强 |
| 无感角度乱跳 | 反电动势太小、LPF/PLL 参数、符号/转向 |
| 加载后失稳 | 速度环太快、观测器速度滞后、电压余量不足 |
| 结果每次不同 | 是否有随机噪声/未固定种子；当前模型是确定性的 |
| 想加噪声 | 在 `foc.py` 采样处加 `rng.normal`，并固定 `seed` |

---

## 12. 完成标准

做完 Lab 0～6，你应能独立回答：

1. 为什么仿真里要显式建模一拍延迟？
2. 为什么电流环 PI 的 `Kp=αL, Ki=αR` 只是初值？
3. 为什么速度环带宽要低于电流环？
4. 为什么无感速度环不能直接套用有感带宽？
5. 为什么 SMO 在零速不能用？
6. 为什么观测器必须用 `vab_applied` 而不是当前指令？
7. 为什么正反转/极对数/角度符号错会导致“能转但不对”？

如果这些问题你能结合代码和曲线回答，说明这套仿真已经不是“跑通一个 demo”，而是你可以继续扩展的验证平台。
