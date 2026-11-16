# Surface Mount PMSM（表贴式永磁同步电机）模块详解

> **文档来源**：MathWorks Motor Control Blockset 官方帮助文档（R2021b）
> 原文地址：<https://www.mathworks.com/help/releases/R2021b/mcb/ref/surfacemountpmsm.html>
>
> **本文内容**：模块功能与数学模型概述 + **`MtrSpd` 输出信号详解** + **机械角速度 $\omega_m$ 与电角速度 $\omega_e$ 的换算分析**。

---

## 1. 模块概述

| 项目 | 内容 |
|---|---|
| **功能** | 三相表贴式永磁同步电机（正弦反电动势）模型：用三相输入电压调节各相电流，从而控制转矩或转速 |
| **所属库** | Motor Control Blockset / Electrical Systems / Motors（亦在 Powertrain Blockset / Propulsion / Electric Motors and Inverters） |
| **电感特点** | 表贴式：$L_d = L_q = L_{dq}$（凸极式 PMSM 请用 Interior PMSM 模块） |
| **仿真类型** | `Continuous`（默认，连续采样）/ `Discrete`（定步长、代码生成时用，需设采样时间 Ts） |
| **代码生成** | ✅ 支持（Simulink Coder，C/C++） |
| **引入版本** | R2017a |
| **典型用途** | FOC 示例中的 plant 电机模型（与 [[Average-Value Inverter(平均电压逆变器)模块详解]] 串联使用） |

---

## 2. 数学模型（官方公式）

### 2.1 电角速度定义

$$\omega_e = P \cdot \omega_m$$

### 2.2 dq 轴电压方程（电机磁链参考系，折算到定子侧）

$$\frac{d}{dt} i_d = \frac{1}{L_d} v_d - \frac{R}{L_d} i_d + \frac{L_q}{L_d} P\,\omega_m\, i_q$$

$$\frac{d}{dt} i_q = \frac{1}{L_q} v_q - \frac{R}{L_q} i_q - \frac{L_d}{L_q} P\,\omega_m\, i_d - \frac{\lambda_{pm} P \omega_m}{L_q}$$

其中耦合项 $\frac{L_q}{L_d}P\omega_m i_q$、$-\frac{L_d}{L_q}P\omega_m i_d$ 来自坐标旋转，$\lambda_{pm} P \omega_m = \lambda_{pm}\omega_e$ 是反电动势项——**注意这里用的就是电角速度 $\omega_e = P\omega_m$**。

### 2.3 电磁转矩

$$T_e = 1.5\,P\left[\lambda_{pm}\, i_q + (L_d - L_q)\, i_d\, i_q\right]$$

表贴式下 $L_d = L_q$，简化为：

$$T_e = 1.5\,P\,\lambda_{pm}\, i_q \quad\Rightarrow\quad i_d = 0 \text{ 时转矩与 } i_q \text{ 成正比（FOC 的基础）}$$

### 2.4 机械方程

$$\frac{d}{dt}\omega_m = \frac{1}{J}\left(T_e - T_f - F\omega_m - T_m\right), \qquad \frac{d\theta_m}{dt} = \omega_m$$

### 2.5 电机常数换算（$\lambda_{pm}$ / $K_e$ / $K_t$）

模块支持用**反电动势常数 $K_e$** 或**转矩常数 $K_t$** 录入参数，内部按公式换算 $\lambda_{pm}$（在 Parameters 标签页选择 `Back-emf` 或 `Torque constant`）：

| 录入方式 | 换算公式 | 参数单位约定 |
|---|---|---|
| Back-emf | $$\lambda_{pm} = \frac{1}{\sqrt{3}} \cdot \frac{K_e}{1000\,P} \cdot \frac{60}{2\pi}$$ | $K_e$：Vpk_LL/krpm（线电压**峰值**每千转） |
| Torque constant | $$\lambda_{pm} = \frac{2}{3} \cdot \frac{K_t}{P}$$ | $K_t$：N·m/A |

反向关系（便于手算核对）：$K_t = 1.5\,P\,\lambda_{pm}$。

> 物理含义：$K_e$ 是"转速→电压"系数（发电机视角），$K_t$ 是"电流→转矩"系数（电动机视角），二者通过 $P$、$\lambda_{pm}$ 统一——这是电机能量转换关系的两个侧面。

### 2.6 轴向约定

**a 相绕组轴线与永磁体磁链对齐时，电机机械角 $\theta_r = 0$**。FOC 中做 Park/反 Park 变换用的电角度 $\theta_e = P\theta_m$（取模 $2\pi$）必须以该约定为基准（霍尔安装偏差 `Hall offset` 校正的就是这个基准）。

---

## 3. 端口与参数速查

### 3.1 端口

**输入**

| 端口 | 说明 | 出现条件 |
|---|---|---|
| `LdTrq` | 负载转矩 $T_m$（N·m） | `Mechanical input configuration = Torque` |
| `Spd` | 电机轴转速 $\omega_m$（rad/s） | `Mechanical input configuration = Speed` |
| `PhaseVolt` | 定子端电压 $V_a,V_b,V_c$（1×3，V） | 始终存在 |

**输出**

| 端口 | 说明 | 出现条件 |
|---|---|---|
| `Info` | 总线：相电流 / dq 电流电压 / `MtrSpd`、`MtrPos`、`MtrTrq` / 功率信息 | 始终存在 |
| `PhaseCurr` | 三相电流 $i_a,i_b,i_c$（1×3，A） | 始终存在 |
| `MtrTrq` | 电磁转矩 $T_e$（N·m） | `Mechanical input configuration = Speed` |
| `MtrSpd` | 电机转速 $\omega_{mtr}$（rad/s） | `Mechanical input configuration = Torque` |

`Info` 总线信号清单（节选关键项）：

| 信号 | 含义 | 单位 |
|---|---|---|
| `IaStator` / `IbStator` / `IcStator` | 三相定子电流 | A |
| `IdSync` / `IqSync` | d / q 轴电流 | A |
| `VdSync` / `VqSync` | d / q 轴电压 | V |
| `MtrSpd` | 机械角速度 $\omega_m$ | rad/s |
| `MtrPos` | 机械角位置 $\theta_m$ | rad |
| `MtrTrq` | 电磁转矩 $T_e$ | N·m |
| `PwrInfo` | 功率信息（PwrBus 电功率、PwrElecLoss 电阻损耗、PwrMtr 机械功率等） | W |

**端口配置对照表**（`Mechanical input configuration`）：

| 配置 | 输入端口 | 输出端口 | 可见的机械参数 |
|---|---|---|---|
| `Torque`（默认） | `LdTrq` | **`MtrSpd`** | 可见：$J,F,T_f$ 及 `omega_init` |
| `Speed` | `Spd` | `MtrTrq` | 不可见（转速由输入决定） |

### 3.2 参数（分四组）

| 分组 | 参数 | 说明 |
|---|---|---|
| **Block Options** | Mechanical input configuration | `Torque` / `Speed` |
| | Simulation type | `Continuous` / `Discrete` |
| | Sample Time (Ts) | 离散仿真采样时间（s） |
| **Load Parameters** | File | 从参数辨识工具保存的 `.m`/`.mat` 文件加载；支持 Save to file |
| **Parameters** | Number of pole pairs (P) | **极对数**（不是极数！） |
| | Stator phase resistance per phase (Rs) | 相电阻（Ω） |
| | Stator d-axis inductance (Ldq_) | 定子电感（H），表贴式 $L_d=L_q$ |
| | Permanent flux linkage constant (lambda_pm) | 永磁磁链（Wb） |
| | Back-emf constant (Ke) | 反电动势常数（Vpk_LL/krpm），可选录入方式 |
| | Torque constant (Kt) | 转矩常数（N·m/A），可选录入方式 |
| | Physical inertia, viscous damping, and static friction | $J, F, T_f$（仅 `Torque` 配置） |
| **Initial Values** | Initial d/q current (idq0) | 初始 $i_q,i_d$（A） |
| | Initial mechanical position (theta_init) | 初始机械角（rad） |
| | Initial mechanical speed (omega_init) | 初始机械速度（rad/s，仅 `Torque` 配置） |

---

## 4. `MtrSpd` 输出信号详解

### 4.1 它是什么

**`MtrSpd` 不是模块对话框里的可设置"参数"，而是输出信号名**（"Motor Speed" 缩写）：

- **输出端口 `MtrSpd`**：当 `Mechanical input configuration = Torque`（默认）时，模块额外输出该端口；
- **`Info` 总线内信号 `MtrSpd`**：无论哪种配置都包含。

含义：**电机轴的机械角速度 $\omega_m$，单位 rad/s**。

### 4.2 与端口配置的关系

| 配置 | 输入 | 输出 | 物理场景 |
|---|---|---|---|
| `Torque`（默认） | `LdTrq`（负载转矩） | **`MtrSpd`（机械转速）** | 你给电机施加"负载转矩"，它跑出"机械转速"——最接近真实台架 |
| `Speed` | `Spd`（转速输入） | `MtrTrq`（电磁转矩） | 你强迫它转，它输出转矩——类似测功机/理想转速源 |

### 4.3 使用注意

1. **单位是 rad/s（机械量）**，不是 rpm、也不是电角速度；做转速环反馈常需换算（见 §5）。
2. **别与 `Initial mechanical speed (omega_init)` 混淆**：后者是"仿真初始时刻"的速度**参数**，`MtrSpd` 是运行中实时输出的速度**信号**。
3. 同族信号：`MtrPos`（机械角位置 $\theta_m$，rad）、`MtrTrq`（电磁转矩 $T_e$，N·m）。

---

## 5. $\omega_e$ 与 $\omega_m$ 详解与换算

### 5.1 两个量分别是什么

| 符号 | 名称 | 物理含义 | 单位 |
|---|---|---|---|
| $\omega_m$ | **机械角速度** | 转子/轴**实际转动**的快慢（每秒转过的机械角度） | rad/s（工程上也常说 rpm） |
| $\omega_e$ | **电角速度** | **电角度**的变化率——转子磁场矢量在"电空间"旋转的快慢；即定子电流/电压正弦量、反电动势的**同步角频率** | rad/s |

直观理解：转子每机械转一圈，电角度走 $P$ 圈——因为定子绕组（$P$ 对极）中感应出的正弦量每圈经历 $P$ 个电周期。

### 5.2 核心换算公式

$$\boxed{\omega_e = P \cdot \omega_m}$$

配套关系：

$$\theta_e = P \cdot \theta_m \ (\text{取模 } 2\pi), \qquad \omega_m\ [\text{rad/s}] = \frac{2\pi n}{60}\ (n:\text{rpm}), \qquad f_e = \frac{\omega_e}{2\pi} = \frac{P\,n}{60}$$

**数值例子**：$P = 4$（8 极）的 PMSM，$n = 3000$ rpm：

$$\omega_m = 3000 \times \frac{2\pi}{60} = 314.2\ \text{rad/s}, \qquad \omega_e = 4 \times 314.2 = 1256.6\ \text{rad/s}, \qquad f_e = 200\ \text{Hz}$$

含义：dq 坐标系以 1256 rad/s 旋转，绕组电流/反电动势是 200 Hz 正弦量。

### 5.3 在 FOC / PMSM 模型中的使用位置

| 场合 | 用哪个量 |
|---|---|
| Speed PMSM 模块的 `MtrSpd`、`MtrPos` 输出 | $\omega_m$、$\theta_m$（机械量） |
| Park / 反 Park 变换的角度输入 | $\theta_e = P\,\theta_m \ (\text{mod } 2\pi)$（电角度） |
| dq 电压方程耦合项、反电动势 $\lambda_{pm}\omega_e$ | $\omega_e$ |
| 速度环反馈、转速显示 | 一般先 $\omega_m \to$ rpm |
| 电流环带宽/控制周期设计 | 关注 $f_e = \omega_e/2\pi$（电频率越高，离散化影响越大） |

### 5.4 三个易错点

1. **$P$ 是"极对数"，不是"极数"**：铭牌"4 极"电机的 $P = 2$。用错会让电角度差一倍，FOC 直接失步。
2. **PMSM 无滑差，IM 有滑差**：同步电机稳态恒有 $\omega_e = P\omega_m$；而感应电机 $\omega_e^{\text{(stator)}} = P\omega_m + \omega_{slip}$，多一个滑差频率项（这就是 MCB 中 ACIM 示例与 PMSM 示例反馈换算的差异）。
3. **rpm ≠ rad/s**：Simulink 电机模块一律用 rad/s，数据手册常用 rpm，换算别漏 $2\pi/60$（或近似 $\div 9.55$）。

---

## 6. 与 FOC 控制器的衔接（plant 侧信号流）

```mermaid
flowchart LR
    CTRL["FOC 控制器"] -->|"Dabc"| AVI["Average-Value Inverter"]
    VDC["Vdc"] --> AVI
    AVI -->|"Vabc (1×3)"| PMSM["Surface Mount PMSM"]
    LTRQ["负载转矩 LdTrq"] --> PMSM
    PMSM -->|"MtrSpd: ωm (rad/s)"| RPM["换算 60/2π<br/>→ n (rpm)"]
    RPM -->|"速度反馈"| CTRL
    PMSM -->|"MtrPos: θm (rad)"| THE["×P, mod 2π<br/>→ θe (rad)"]
    THE -->|"电角度（Park 变换）"| CTRL
    PMSM -->|"Info: IdSync/IqSync/IaStator..."| CTRL
```

- **角度通路**：`MtrPos`（$\theta_m$）→ $\theta_e = P\theta_m \bmod 2\pi$ → Park/反 Park；
- **速度通路**：`MtrSpd`（$\omega_m$）→ rpm → 速度环反馈（MCB 示例中经标幺制 `PU_System.N_base` 归一化）；
- **电流通路**：`Info` 总线的 `IdSync`/`IqSync`（或 `IaStator` 等）→ 电流环反馈。

---

## 7. 总结表

| 问题 | 答案 |
|---|---|
| Surface Mount PMSM 是什么？ | 表贴式永磁同步电机（正弦反电动势）模型，$L_d=L_q$；用于 FOC 仿真的 plant |
| `MtrSpd` 是参数吗？ | **不是**。是输出信号 = 电机机械角速度 $\omega_m$，单位 rad/s（Torque 配置下成为输出端口，且始终在 `Info` 总线中） |
| $\omega_m$ 和 $\omega_e$ 是什么？ | 机械角速度 / 电角速度（电角度变化率，即电气正弦量频率） |
| 怎么换算？ | $\omega_e = P\omega_m$；$\theta_e = P\theta_m$；rpm ↔ rad/s 用 $2\pi/60$ |
| 最容易错的地方？ | $P$ 用成极数、rad/s 与 rpm 混用、把 IM 的滑差套到 PMSM 上 |
| 转矩常数关系？ | $T_e = 1.5P\lambda_{pm}i_q$（表贴式，$i_d=0$），即 $K_t = 1.5P\lambda_{pm}$；$K_e$ 与 $\lambda_{pm}P$ 成正比 |

---

## 参考资料

1. MathWorks, *Surface Mount PMSM*, Motor Control Blockset, R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/ref/surfacemountpmsm.html>
2. MathWorks, *Interior PMSM*（凸极式对照模块），R2021b
3. MathWorks, *Per-Unit System*, Motor Control Blockset, R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/gs/per-unit-system.html>

**相关笔记**：[[Average-Value Inverter(平均电压逆变器)模块详解]] · [[SVPWM]] · [[PMSM矢量控制系统模型和MATLAB仿真]] · [[电流环PI参数整定(IMC)]] · [[龙伯格观测器]]
