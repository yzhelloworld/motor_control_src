# Python 语法与编程方法：面向当前电机控制仿真工程

> **目标读者**：熟悉 C 语言，但不熟悉 Python；不想系统学完整本 Python 教材，只想看懂/修改当前 `sim_tutorial` 工程。
>
> **原则**：只讲当前工程真正用到的语法和写法。装饰器、生成器、异步、元类、GUI、Web 框架等暂时不碰。
>
> **配套工程**：[`sim_tutorial/`](../sim_tutorial/README.md)
>
> **配套文档**：
> - [从零搭建与离线开发参考](Python电机控制仿真_从零搭建与离线开发参考.md)
> - [逐步骤操作手册](Python电机控制仿真_逐步骤操作手册.md)
> - [实战教程](Python电机控制仿真实战教程.md)
>
> **验证环境**：Python 3.12 + NumPy + Matplotlib + pytest。

---

## 0. 先建立运行模型

### 0.1 Python 不是“编译成 exe 再运行”

C：

```text
.c → 编译器 → .obj → 链接器 → .exe
```

Python：

```text
.py → Python 解释器逐行执行
```

所以你会看到：

```powershell
python scripts/step04_sensored.py
```

不是先 `make`，而是解释器直接读文件并执行。

### 0.2 三种运行方式

#### 方式 1：运行文件

```powershell
python scripts/step04_sensored.py
```

#### 方式 2：执行一行代码

```powershell
python -c "print('hello')"
```

#### 方式 3：交互式解释器（REPL）

```powershell
python
```

进入后：

```text
>>> a = 1
>>> print(a + 2)
3
>>> exit()
```

REPL 适合试一小段语法，不适合写完整仿真。

### 0.3 当前工程用到的 Python 特性

| 用到了 | 在哪里 |
|---|---|
| 变量、数字、字符串 | 全部 |
| `list` / `tuple` / `dict` | 日志、参数、测试 |
| `for` / `if` / 函数 | 全部 |
| 类、`@dataclass` | `params.py`、`pi.py`、`observers.py` |
| 类型提示 | 函数签名、`SimResult` |
| NumPy 数组 | `transforms.py`、`pmsm.py`、`foc.py` |
| Matplotlib | `plots.py`、`step01` |
| pytest | `tests/` |
| 模块/包/import | `src/mcsim/` |
| `Path` / JSON / CSV | `scripts/` |
| `@property` | `PMSMParams.Ts` |
| 异常 `raise` | 参数校验 |
| 文件上下文 `with` | `step06_sweep.py` |

**暂时不需要**：

- 装饰器（除了 `@dataclass`、`@property`）
- 生成器、`yield`
- `async/await`
- 元类、描述符
- 多线程/多进程
- Web、GUI
- pandas 高级操作
- 复杂类型系统

---

## 1. 基础语法（C 对照）

### 1.1 缩进就是代码块

C：

```c
if (x > 0) {
    y = 1;
} else {
    y = 2;
}
```

Python：

```python
if x > 0:
    y = 1
else:
    y = 2
```

规则：

- 代码块用**缩进**表示；
- 通常 4 个空格；
- 不要混用 Tab 和空格；
- 行尾没有分号（写了也能跑，但不推荐）。

### 1.2 变量不需要声明类型

```python
p = 4
Rs = 0.5
name = "PMSM"
ready = True
nothing = None
```

C 对照：

```c
int p = 4;
double Rs = 0.5;
const char *name = "PMSM";
bool ready = true;
void *nothing = NULL;
```

Python 变量是“名字绑定到对象”，不是固定类型：

```python
x = 1
x = "hello"      # 合法，但不建议在同一变量上乱换类型
```

工程里仍然要自己保证类型和单位正确。

### 1.3 数字和运算符

```python
a = 1          # int
b = 1.0        # float，双精度
c = 1e-3       # 0.001

print(1 / 2)   # 0.5，总是浮点除
print(1 // 2)  # 0，整除
print(2 ** 3)  # 8，乘方
```

C 对照：

| C | Python |
|---|---|
| `1 / 2`（整数除） | `1 // 2` |
| `1.0 / 2` | `1 / 2` |
| `pow(2, 3)` | `2 ** 3` |
| `x++` / `x--` | 不支持，用 `x += 1` |
| `x += 1` | `x += 1` |

Python 的 `float` 是双精度；NumPy 默认 `float64`。后续要模拟 MCU 的 `float32`，需要显式用 `np.float32` 或 C 代码测试。

### 1.4 字符串与 f-string

```python
name = "PMSM"
speed = 1000.0
print(f"{name}: {speed:.1f} rpm")
```

输出：

```text
PMSM: 1000.0 rpm
```

C 对照：

```c
printf("%s: %.1f rpm\n", name, speed);
```

常用格式：

```python
f"{x:.3f}"     # 3 位小数
f"{x:.2e}"     # 科学计数法
f"{k:02d}"     # 两位整数，前导 0
```

工程中大量使用 f-string 打印指标。

### 1.5 `None` 和布尔值

```python
x = None
if x is None:
    print("empty")
```

- `None` 类似 `NULL`；
- 判空用 `is None`，不要用 `== None`；
- `True` / `False` 首字母大写；
- `0`、`0.0`、空列表不是 `None`。

### 1.6 列表、元组、字典

#### list：可修改的数组

```python
iabc = [1.0, -0.5, -0.5]
iabc[0] = 2.0
iabc.append(0.0)
```

#### tuple：不可修改

```python
pair = (1.0, 2.0)
a, b = pair       # 解包
```

#### dict：键值表

```python
params = {"Rs": 0.5, "Ld": 0.001}
print(params["Rs"])
params["Ld"] = 0.002
```

C 对照：

```c
double iabc[3] = {1.0, -0.5, -0.5};  // 更像 list
struct { double Rs, Ld; } params;    // 更像 dataclass
```

### 1.7 索引和切片

```python
a = [10, 20, 30, 40, 50]

a[0]      # 10，索引从 0 开始
a[-1]     # 50，最后一个
a[1:4]    # [20, 30, 40]，不包含 4
a[:3]     # [10, 20, 30]
a[3:]     # [40, 50]
```

C 程序员最容易错：

- `range(n)` 不包含 `n`；
- 切片 `a[1:4]` 不包含下标 4；
- 负索引从末尾开始。

### 1.8 可变对象的“别名”问题

```python
a = [1, 2, 3]
b = a          # b 和 a 指向同一个 list
b[0] = 99
print(a)       # [99, 2, 3]

c = a.copy()   # 真拷贝
c[0] = 1
print(a)       # [99, 2, 3]
```

NumPy 也有 view/copy 问题，后面单独讲。

### 1.9 条件判断

```python
if x > 0:
    y = 1
elif x == 0:
    y = 0
else:
    y = -1
```

注意：

- `=` 是赋值，`==` 是比较；
- `and` / `or` / `not` 替代 `&&` / `||` / `!`；
- 没有 C 的 `?:`，用条件表达式：

```python
y = 1 if x > 0 else -1
```

### 1.10 `for` 是“遍历”，不是 C 的三段式

```python
for k in range(5):
    print(k)          # 0 1 2 3 4
```

C 对照：

```c
for (int k = 0; k < 5; k++) {
    printf("%d\n", k);
}
```

常用：

```python
for i, value in enumerate(values):
    print(i, value)

for a, b in zip(list1, list2):
    print(a, b)
```

`break` / `continue` 和 C 一样。

### 1.11 函数

```python
def clarke(ia, ib, ic):
    ialpha = 2.0 / 3.0 * (ia - 0.5 * ib - 0.5 * ic)
    ibeta = (ib - ic) / (3.0 ** 0.5)
    return ialpha, ibeta
```

调用：

```python
alpha, beta = clarke(1.0, -0.5, -0.5)
```

特点：

- `def` 定义；
- 缩进表示函数体；
- 可以返回多个值（本质是 tuple）；
- 没有 `void`，不返回就是 `None`。

#### 默认参数

```python
def clamp(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))
```

#### 默认参数的坑

```python
def bad(x, buf=[]):     # 错误：所有调用共享同一个 list
    buf.append(x)
    return buf
```

正确：

```python
def good(x, buf=None):
    if buf is None:
        buf = []
    buf.append(x)
    return buf
```

#### 类型提示

```python
def speed_rpm(omega_m: float, pole_pairs: int) -> float:
    return omega_m * 60.0 / (2.0 * 3.141592653589793)
```

类型提示**不会强制检查**，但 VS Code/Pylance 会提示，工程可读性更好。

#### 关键字参数和 `*`

```python
def run_foc(par, *, sensorless=False, t_end=None):
    ...
```

`*` 后面的参数必须用关键字传：

```python
run_foc(par, sensorless=True, t_end=1.0)
```

当前工程用它防止把 `True` 误传到位置参数。

### 1.12 `if __name__ == "__main__"`

```python
def main():
    print("run")

if __name__ == "__main__":
    main()
```

含义：

- 文件被直接运行时，`__name__` 是 `"__main__"`；
- 被其他文件 `import` 时，不执行 `main()`。

C 对照：类似用 `#ifdef TEST` 包住测试代码，但 Python 更常用。

### 1.13 类和对象

```python
class PI:
    def __init__(self, kp, ki, dt, lo, hi):
        self.kp = kp
        self.ki = ki
        self.dt = dt
        self.lo = lo
        self.hi = hi
        self.integ = 0.0

    def update(self, error):
        self.integ += self.ki * self.dt * error
        ...
```

要点：

- `class` 定义类；
- `__init__` 是构造函数；
- `self` 类似 C++ 的 `this`，但必须显式写；
- 属性不用提前声明，`self.x = ...` 就创建；
- 方法第一个参数必须是 `self`。

### 1.14 `@dataclass`：更像 C 的 struct

```python
from dataclasses import dataclass

@dataclass
class MotorParams:
    pole_pairs: int
    Rs_ohm: float
    Ld_h: float
```

`@dataclass` 自动生成 `__init__`，等价于手写：

```python
class MotorParams:
    def __init__(self, pole_pairs, Rs_ohm, Ld_h):
        self.pole_pairs = pole_pairs
        self.Rs_ohm = Rs_ohm
        self.Ld_h = Ld_h
```

创建：

```python
par = MotorParams(pole_pairs=4, Rs_ohm=0.5, Ld_h=1e-3)
print(par.Rs_ohm)
```

#### `frozen=True`

```python
@dataclass(frozen=True)
class PMSMParams:
    ...
```

冻结后不能改字段：

```python
par.Rs_ohm = 1.0   # 报错
```

要用 `dataclasses.replace` 创建新对象：

```python
from dataclasses import replace
new_par = replace(par, load_torque_nm=0.1)
```

#### `__post_init__`

```python
def __post_init__(self):
    if self.Rs_ohm <= 0:
        raise ValueError("Rs_ohm must be > 0")
```

对象创建后自动调用，适合做参数校验。

#### `@property`

```python
@property
def Ts(self):
    return 1.0 / self.fsw_hz
```

使用：

```python
par.Ts       # 不加括号，像字段一样访问
```

### 1.15 异常和错误

```python
if self.Rs_ohm <= 0:
    raise ValueError("Rs_ohm must be > 0")
```

捕获：

```python
try:
    x = float("abc")
except ValueError:
    print("bad number")
```

C 对照：`raise` 类似返回错误/`abort`，但可以用 `try/except` 在上层处理。

当前工程主要用 `raise` 做参数校验，用 pytest 的 `assert` 做测试。

### 1.16 模块、包、import

```python
import numpy as np
from dataclasses import dataclass
from .transforms import clarke, park
```

- `import numpy as np`：给模块起别名；
- `from x import y`：只导入某个名字；
- `.transforms`：当前包内的相对导入；
- 包目录里通常有 `__init__.py`。

当前工程：

```text
src/mcsim/
├─ __init__.py
├─ transforms.py
├─ svpwm.py
└─ ...
```

`from mcsim.transforms import clarke` 能找到，是因为工程用了 `src` 布局，并且安装/配置了 `pythonpath`。

**不要**把自己的文件命名为 `numpy.py`、`math.py`，会覆盖标准库/第三方包。

### 1.17 `Path` 和文件读写

```python
from pathlib import Path

out = Path("results/sensored_metrics.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text('{"speed": 1000}', encoding="utf-8")
```

- `Path` 比字符串拼接路径更可靠；
- `mkdir(parents=True, exist_ok=True)` 不存在就创建，存在不报错；
- `write_text` 写文本；
- `read_text` 读文本。

`step06_sweep.py` 还用了 `with open(...)`：

```python
with out.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=...)
    writer.writeheader()
    writer.writerows(rows)
```

`with` 会自动关闭文件，类似 C 里确保 `fclose`。

### 1.18 JSON 和 CSV

```python
import json

text = json.dumps(result.metrics, indent=2)
Path("metrics.json").write_text(text, encoding="utf-8")
```

`json.dumps` 把 dict 转成字符串；`indent=2` 方便阅读。

CSV 用标准库 `csv`，不是 pandas，保持依赖少。

### 1.19 列表推导式

```python
squares = [x * x for x in range(5)]
```

等价于：

```python
squares = []
for x in range(5):
    squares.append(x * x)
```

工程中用于角度误差：

```python
angle_error = np.array(
    [wrap_pi(a - b) for a, b in zip(theta_true, theta_hat)]
)
```

不熟悉时可以先写成普通 for 循环，结果一样。

### 1.20 C 程序员常见坑

| 坑 | 说明 | 处理 |
|---|---|---|
| 缩进 | Python 用缩进表示代码块 | 统一 4 空格 |
| `range(n)` | 不包含 `n` | 需要 1..n 用 `range(1, n+1)` |
| `/` | 总是浮点除 | 整除用 `//` |
| 索引 | 从 0 开始，支持负数 | 画图/数组注意 |
| 列表别名 | `b = a` 不是复制 | 用 `.copy()` |
| 可变默认参数 | `def f(buf=[])` 共享 | 用 `None` |
| `is` / `==` | `is` 比较身份 | 值比较用 `==` |
| `None` | 不是 0 | 用 `is None` |
| 循环变量 | 循环结束后仍存在 | 不要依赖块作用域 |
| 缩进混用 | Tab/空格混用报错 | 开 Ruff/格式化 |
| NaN | `NaN != NaN` | 用 `np.isnan` |
| 全局变量 | 难测试/难复现 | 显式传参/类状态 |
| 性能 | Python 循环慢 | 热循环用 NumPy/Numba/C++ |

### 1.21 当前阶段必须掌握的语法清单

- [ ] 变量、数字、字符串、f-string；
- [ ] `list` / `tuple` / `dict`、索引、切片；
- [ ] `if/elif/else`、`for range`、`enumerate`、`zip`；
- [ ] `def`、返回多值、默认参数、类型提示；
- [ ] `class`、`self`、`@dataclass`、`__post_init__`、`@property`；
- [ ] `import` / `from ... import`；
- [ ] `Path`、`json`、`with open`；
- [ ] 看懂 traceback 最后一行。

暂时不需要：装饰器高级用法、生成器、异步、元类、多线程。

---

## 2. NumPy：当前工程真正用到的部分

### 2.1 为什么不用 list 做数值计算

list 可以混合类型、逐元素循环慢；NumPy 的 `ndarray` 是连续内存 + 向量化。

```python
import numpy as np

a = np.array([1.0, 2.0, 3.0])
b = np.zeros(3)
print(a.shape, a.dtype)
```

输出：

```text
(3,) float64
```

C 对照：

```c
double a[3] = {1.0, 2.0, 3.0};
```

但 NumPy 数组有 `shape`、`dtype`，可以做整体运算。

### 2.2 创建数组

```python
np.array([1.0, 2.0, 3.0])
np.zeros(3)
np.ones(3)
np.arange(0.0, 1.0, 0.1)
```

当前工程主要用 `np.array`、`np.zeros`。

### 2.3 逐元素运算

```python
a = np.array([1.0, 2.0, 3.0])
print(a * 2.0)       # [2. 4. 6.]
print(a + 1.0)       # [2. 3. 4.]
print(np.sin(a))
print(np.clip(a, 0.0, 2.0))
```

不需要写 for 循环。

### 2.4 向量/矩阵

```python
v = np.array([1.0, 2.0, 3.0])
print(np.dot(v, v))       # 14.0
print(v @ v)              # 14.0

A = np.array([[1.0, 2.0], [3.0, 4.0]])
b = np.array([1.0, 0.0])
print(A @ b)
```

`@` 是矩阵乘法。

### 2.5 索引、切片、view/copy

```python
a = np.arange(6.0)
b = a[0:3]       # view：改 b 会影响 a
c = a[0:3].copy()  # 真拷贝
```

仿真记录波形时，如果保存“当前时刻快照”，要 `copy()`，否则后续修改会污染历史。

### 2.6 当前工程用到的 NumPy 函数

| 函数 | 用途 |
|---|---|
| `np.array` | 构造向量 |
| `np.zeros` | 初始化状态 |
| `np.sin` / `np.cos` | Park/反 Park/反电动势 |
| `np.hypot` | 电压/反电动势幅值 |
| `np.clip` | 占空比/输出限幅 |
| `np.tanh` | SMO 边界层 |
| `np.exp` | 离散 LPF 系数 |
| `np.isfinite` | 检查 NaN/Inf |
| `np.allclose` | 测试浮点近似 |
| `np.degrees` | 弧度转角度 |
| `np.mean` / `np.max` / `np.min` | 指标 |
| `np.sqrt` | 开方 |
| `np.pi` | π |
| `np.random.default_rng` | 测试随机数 |

### 2.7 形状错误

```python
a = np.array([1.0, 2.0])
b = np.array([[1.0, 2.0], [3.0, 4.0]])
# a + b 可能触发 broadcasting 或报错
```

遇到：

```text
ValueError: operands could not be broadcast together with shapes
```

先打印：

```python
print(a.shape, b.shape)
```

不要猜。

### 2.8 NumPy 标量和 Python float

```python
x = np.float64(1.0)
print(type(x))
print(float(x))
```

大多数时候能混用；需要 JSON/打印/接口时用 `float()` 转成 Python 标量。

### 2.9 性能

- 小数组/控制循环：Python + NumPy 足够；
- 大循环/长仿真：NumPy 向量化、Numba、C++；
- 不要为了“看起来像 C”把所有东西写成 Python for 循环。

---

## 3. Matplotlib：只讲当前用到的

### 3.1 基本结构

```python
import matplotlib
matplotlib.use("Agg")       # 不弹窗，只保存文件
import matplotlib.pyplot as plt

fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
ax[0].plot(t, speed)
ax[0].set_ylabel("speed (rpm)")
ax[0].grid(True)
ax[1].plot(t, iq)
ax[1].set_xlabel("time (s)")
fig.tight_layout()
fig.savefig("results/speed.png", dpi=120)
```

- `fig`：画布；
- `ax`：坐标轴；
- `subplots(2,1)`：两行一列；
- `sharex=True`：共享 x 轴；
- `savefig`：保存；
- `Agg`：无界面后端，自动化/离线友好。

### 3.2 当前工程中的 `plots.py`

`plot_sensored`：

- 第一张：速度 + 参考；
- 第二张：id/iq/iq*；
- 第三张：vd/vq。

`plot_sensorless`：

- 真实/估计速度；
- 角度误差；
- 电流；
- `valid`。

不需要学 Matplotlib 全部 API，会改标题/曲线/保存即可。

### 3.3 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 不弹窗 | 用了 `Agg` | 正常，去 `results` 看 PNG |
| 图片空白 | 没 `savefig`/路径错 | 检查 `results` |
| 中文乱码 | 字体问题 | 当前图轴标签用英文，避免该问题 |
| `plt.show()` 卡住 | 阻塞窗口 | 脚本批处理用 `Agg` + `savefig` |

---

## 4. pytest：当前工程的测试写法

### 4.1 一个测试就是一个函数

```python
def test_clarke_balanced_amplitude():
    iabc = np.array([1.0, -0.5, -0.5])
    iab = clarke(iabc)
    assert np.allclose(iab, [1.0, 0.0])
```

规则：

- 文件名 `test_*.py`；
- 函数名 `test_*`；
- 用 `assert`；
- 失败会打印表达式。

### 4.2 浮点比较

不要：

```python
assert x == 1.0
```

用：

```python
assert abs(x - 1.0) < 1e-9
# 或
assert np.allclose(x, 1.0, atol=1e-9)
```

### 4.3 运行

```powershell
python -m pytest -q
python -m pytest tests/test_transforms.py -q
python -m pytest -q -k clarke
```

当前工程 12 个测试：

```text
test_transforms.py   3
test_svpwm.py        3
test_pmsm.py         4
test_closed_loop.py  2
```

### 4.4 读失败信息

```text
assert np.allclose(iab, [1.0, 0.0])
E   assert False
E    + where False = ...
```

先看：

1. 哪个测试；
2. 哪一行；
3. 实际值 vs 期望值；
4. 是符号、缩放、形状，还是精度。

### 4.5 测试的意义

- 修改 `transforms.py` 后，先跑测试；
- 修改 `foc.py` 后，跑闭环测试；
- 测试失败时不要继续加功能。

---

## 5. 工程结构与 import

### 5.1 目录

```text
sim_tutorial/
├─ pyproject.toml
├─ src/
│  └─ mcsim/
│     ├─ __init__.py
│     ├─ params.py
│     ├─ transforms.py
│     └─ ...
├─ scripts/
└─ tests/
```

### 5.2 `src` 布局

`src/mcsim` 是包；`pyproject.toml` 里：

```toml
[tool.setuptools.packages.find]
where = ["src"]
```

安装时：

```powershell
python -m pip install -e ".[dev]"
```

`-e` 让源码修改立即生效。

### 5.3 两种 import

脚本中：

```python
from mcsim.foc import run_foc
from mcsim.params import PMSMParams
```

包内部：

```python
from .transforms import clarke
```

`.transforms` 表示“当前包内的 transforms.py”。

### 5.4 常见 import 错误

| 错误 | 原因 |
|---|---|
| `ModuleNotFoundError: mcsim` | 没安装/目录不对/解释器不对 |
| `ImportError: attempted relative import with no known parent package` | 直接运行了包内文件，或路径不对 |
| `ModuleNotFoundError: numpy` | 没激活 venv/没装依赖 |
| 自己写的 `numpy.py` 覆盖了库 | 改名 |

### 5.5 `python -m` 是什么

```powershell
python -m pytest -q
```

表示“用当前 Python 解释器运行 pytest 模块”，比直接 `pytest` 更可靠。

同理：

```powershell
python -m mcsim.cli
```

如果以后加了 CLI，也建议这样运行。

---

## 6. 看懂 traceback 和调试

### 6.1 traceback 结构

```text
Traceback (most recent call last):
  File "scripts\step04_sensored.py", line 10, in <module>
    result = run_foc(par)
  File "src\mcsim\foc.py", line 42, in run_foc
    ...
ValueError: ...
```

看最后一行：

- `ValueError`：值不合法；
- `TypeError`：类型/参数数量不对；
- `IndexError`：下标越界；
- `AttributeError`：对象没有该属性；
- `ModuleNotFoundError`：模块找不到；
- `IndentationError`：缩进错；
- `NameError`：变量名拼错。

再看看最后一行前面“最近的一行自己的代码”。

### 6.2 VS Code 调试

1. 行号左侧点红点设断点；
2. `F5` 启动；
3. 左侧 Variables 看变量；
4. F10 单步跳过，F11 单步进入；
5. Debug Console 可以输入表达式。

类似 C 的 gdb/Visual Studio 调试器。

### 6.3 常用调试语句

```python
print(type(x), x)
print(x.shape)
print(f"t={t:.6f} speed={speed:.2f}")
```

不要每拍打印 20 kHz 数据；每 1000 拍打印一次，或者记录数组后画图。

### 6.4 断言

```python
assert np.isfinite(x).all(), "x contains NaN"
```

`assert` 适合内部检查；不要用它替代用户输入校验（`python -O` 会禁用 assert）。

---

## 7. 逐文件语法讲解（当前工程）

这一节把当前工程用到的 Python 语法和文件对应起来。看代码时对照这里。

### 7.1 `params.py`

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class PMSMParams:
    pole_pairs: int = 4
    Rs_ohm: float = 0.5
    Ld_h: float = 1.0e-3
    ...

    def __post_init__(self) -> None:
        if self.pole_pairs < 1:
            raise ValueError("pole_pairs must be >= 1")
        ...

    @property
    def Ts(self) -> float:
        return 1.0 / self.fsw_hz
```

语法点：

- `@dataclass(frozen=True)`：自动生成构造函数，禁止修改字段；
- 字段后的 `: int` / `: float` 是类型提示；
- `= 4` 是默认值；
- `__post_init__`：构造后校验；
- `raise ValueError`：非法参数直接报错；
- `@property`：`par.Ts` 像字段一样访问，不写括号；
- `-> None` / `-> float`：返回值类型提示。

### 7.2 `transforms.py`

```python
import numpy as np

SQRT3 = np.sqrt(3.0)


def clarke(iabc: np.ndarray) -> np.ndarray:
    ia, ib, ic = iabc
    return np.array([
        2.0 / 3.0 * (ia - 0.5 * ib - 0.5 * ic),
        (ib - ic) / SQRT3,
    ])
```

语法点：

- `import numpy as np`：别名；
- `SQRT3 = ...`：模块级常量；
- `def` 定义函数；
- `iabc: np.ndarray`：参数类型提示；
- `-> np.ndarray`：返回类型；
- `ia, ib, ic = iabc`：序列解包；
- `return np.array([...])`：返回 NumPy 数组。

### 7.3 `pmsm.py`

```python
def pmsm_deriv(x, vab, load_torque, par):
    ia, ib, wm, thm = x
    theta_e = par.pole_pairs * thm
    omega_e = par.pole_pairs * wm

    emf_a = -par.psi_f_wb * omega_e * np.sin(theta_e)
    emf_b = par.psi_f_wb * omega_e * np.cos(theta_e)

    dia = (vab[0] - par.Rs_ohm * ia - emf_a) / par.Ld_h
    ...
    return np.array([dia, dib, dwm, wm])
```

语法点：

- 函数参数不需要类型也可以；
- `x` 是数组，解包成四个标量；
- `par.pole_pairs` 访问对象字段；
- `np.sin`/`np.cos` 是逐元素函数；
- `return np.array([...])` 返回状态导数。

### 7.4 `pi.py`

```python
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
        return float(max(self.lo, min(self.hi, p + self.integ)))
```

语法点：

- `@dataclass` 生成构造函数；
- `integ: float = 0.0` 是带默认值的字段；
- `self` 访问实例状态；
- `if/elif`；
- `max/min` 限幅；
- `float(...)` 转成 Python float。

### 7.5 `observers.py`

```python
@dataclass
class ObserverOutput:
    theta_e: float
    omega_e: float
    omega_m: float
    valid: bool
    confidence: float


class SmoPll:
    def __init__(self, par, k=20.0, ...):
        self.par = par
        self.theta = 0.0
        self.i_hat = np.zeros(2)
        ...
```

语法点：

- 一个文件里可以定义多个类；
- `ObserverOutput` 是纯数据类；
- `SmoPll.__init__` 保存配置和状态；
- `np.zeros(2)` 初始化 αβ 电流估计；
- `def update(self, vab, iab, dt)` 返回 `ObserverOutput(...)`；
- `if e_norm > 0.1:` 判断观测器是否有效；
- `np.tanh`、`np.hypot`、`np.exp`、`np.arctan2` 都是 NumPy 数学函数。

### 7.6 `foc.py`

```python
@dataclass
class SimResult:
    t: np.ndarray
    speed_rpm: np.ndarray
    ...
    metrics: dict[str, float | int | bool]


def run_foc(par, *, sensorless=False, t_end=None, ...):
    if t_end is None:
        t_end = 1.0 if sensorless else 0.8
    ...
    log = {
        "t": [],
        "speed_rpm": [],
        ...
    }
    ...
    for k in range(n):
        ...
        log["t"].append(t)
        ...
    data = {name: np.array(values) for name, values in log.items()}
```

语法点：

- `SimResult` 用 `dict[str, float | int | bool]` 表示指标；
- `*` 后是关键字参数；
- `if t_end is None:` 判空；
- 条件表达式 `1.0 if sensorless else 0.8`；
- dict 的值是 list，用 `.append` 记录；
- 字典推导式 `{name: np.array(values) for ...}`；
- `for k in range(n)` 固定步长循环。

指标部分：

```python
angle_error = np.array(
    [wrap_pi(a - b) for a, b in zip(theta_true, theta_hat)]
)
...
angle_rmse_deg = float(np.degrees(np.sqrt(np.mean(angle_error[angle_mask] ** 2))))
```

语法点：

- 列表推导 + `zip`；
- 布尔掩码 `angle_mask` 索引数组；
- `** 2` 平方；
- `np.mean` / `np.sqrt` / `np.degrees`；
- `float(...)` 转 Python 标量，方便 JSON。

### 7.7 `plots.py`

```python
fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
ax[0].plot(result.t, result.speed_rpm, label="speed")
ax[0].set_ylabel("speed (rpm)")
ax[0].grid(True)
ax[0].legend()
...
fig.tight_layout()
fig.savefig(path, dpi=120)
plt.close(fig)
```

语法点：

- `fig, ax = ...` 解包返回值；
- `ax[0]` 是子图数组索引；
- 链式调用；
- `path` 是 `str | Path`；
- `_save` 内部 `Path(path).parent.mkdir(...)`。

### 7.8 `tests/`

```python
def test_clarke_park_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(100):
        theta = rng.uniform(-np.pi, np.pi)
        idq = rng.normal(size=2)
        iab = inv_park(idq, theta)
        assert np.allclose(park(iab, theta), idq, atol=1e-12)
```

语法点：

- `rng` 是随机数生成器；
- `for _ in range(100)`：`_` 表示不用的循环变量；
- `np.allclose` 带容差；
- 测试函数没有参数（pytest 自动发现）。

### 7.9 `scripts/`

```python
from pathlib import Path
import json

from mcsim.foc import run_foc
from mcsim.params import PMSMParams

par = PMSMParams()
result = run_foc(par)

out = Path("results/sensored_metrics.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result.metrics, indent=2), encoding="utf-8")
```

语法点：

- 顶层代码直接运行；
- `Path` 构造路径；
- `.parent.mkdir`；
- `json.dumps`；
- `write_text` 编码参数。

---

## 8. 当前工程的编程方法

### 8.1 数据与算法分开

- `params.py` 只放参数；
- `pmsm.py` 只放 plant；
- `pi.py` 只放控制器；
- `foc.py` 负责把它们连起来；
- `plots.py` 只画图；
- `scripts/` 只做运行入口。

好处：换电机只改参数/plant；改控制只改 `foc.py`；画图不影响算法。

### 8.2 显式状态

不要在函数里藏全局变量。PI 的积分、观测器的 `i_hat`、`theta` 都是对象字段。

### 8.3 先单元测试，再接闭环

顺序：

```text
transforms → svpwm → pmsm → pi → observers → foc
```

每步都有测试/可运行脚本。

### 8.4 一拍延迟要显式保存

```python
x = rk4_step(x, vab_applied, ...)
vab_applied = inverter_average(duty, ...)
```

不要用当前指令同时驱动 plant 和观测器。

### 8.5 只改一个变量

调参时：

1. 记录当前值；
2. 只改一个；
3. 跑测试/脚本；
4. 看指标；
5. 不行就改回。

### 8.6 结果要有指标

不要只看“曲线挺好看”。当前工程输出：

- 最终转速；
- 最大 id/iq；
- 角度 RMSE；
- 加载最低转速；
- 是否有 NaN；
- 最大电压。

---

## 9. 练习题

### 9.1 语法练习

1. 在 `step02_transforms.py` 里加一行打印 `theta` 的度数。
2. 把 `step01_rl.py` 的 `DT` 从 `2e-6` 改成 `1e-3`，观察欧拉发散，再改回。
3. 在 `tests/test_transforms.py` 加一个测试，验证 `wrap_pi(-np.pi)`。
4. 用列表推导式生成 `[0, 1, 4, 9, 16]`。

### 9.2 工程练习

1. 在 `PMSMParams` 里加 `speed_ref_rpm` 校验：必须大于 0。
2. 在 `foc.py` 的 metrics 里加 `final_speed_ref_rpm`。
3. 在 `step06_sweep.py` 增加 `0.15 N·m` 负载。
4. 在 `plots.py` 里给速度图加标题。
5. 在 `tests/test_pi.py` 里加一个“积分限幅”测试。

### 9.3 阅读练习

打开 `foc.py`，回答：

1. 速度环多久执行一次？
2. 电流环多久执行一次？
3. `vab_applied` 为什么在 plant 积分之后才更新？
4. `theta_ctrl` 在无感模式从哪里来？
5. `has_nan` 检查了哪些数组？

---

## 10. 语法速查卡

| 需求 | 写法 |
|---|---|
| 打印 | `print(f"{x:.2f}")` |
| 列表 | `a = [1.0, 2.0]` |
| 数组 | `a = np.array([1.0, 2.0])` |
| 零数组 | `np.zeros(3)` |
| 循环 | `for k in range(n):` |
| 带索引 | `for i, x in enumerate(a):` |
| 并行遍历 | `for a, b in zip(x, y):` |
| 条件 | `if x > 0:` / `elif` / `else` |
| 函数 | `def f(x): return x * 2` |
| 多返回值 | `return a, b`，调用 `a, b = f()` |
| 类 | `class PI:` |
| 构造 | `def __init__(self, ...):` |
| 数据类 | `@dataclass` |
| 只读数据类 | `@dataclass(frozen=True)` |
| 属性 | `@property` |
| 类型提示 | `def f(x: float) -> float:` |
| 导入 | `import numpy as np` |
| 包内导入 | `from .transforms import clarke` |
| 路径 | `Path("results/x.png")` |
| 写 JSON | `path.write_text(json.dumps(data, indent=2))` |
| 测试 | `def test_x(): assert ...` |
| 近似比较 | `np.allclose(a, b, atol=1e-9)` |
| 角度弧度转换 | `np.degrees(x)` / `np.radians(x)` |
| 限幅 | `np.clip(x, lo, hi)` |
| 检查 NaN | `np.isfinite(x).all()` |

---

## 11. 最后：先会用，再求全

你不需要先学完 Python 才能做仿真。当前阶段只要做到：

1. 看懂变量、list/dict、for/if、函数、dataclass；
2. 看懂 NumPy 数组的基本运算；
3. 会运行脚本和 pytest；
4. 会读 traceback；
5. 会改参数、加测试、看曲线。

这五件事掌握了，当前 `sim_tutorial` 的代码就能读懂和修改。后面遇到新语法，再按需查即可。
