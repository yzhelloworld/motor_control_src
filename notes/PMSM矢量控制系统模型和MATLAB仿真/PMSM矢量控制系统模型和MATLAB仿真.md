# 概述

本文参考袁雷老师的《现代永磁同步电机控制原理及MATLAB仿真》第2版中介绍的FOC控制方法. 
![image-20260712095700229](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712095700229.png)

# 内模控制IMC

## 结构框图
![image-20260711205922391](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260711205922391.png)

**各符号含义: **

| 符号 | 含义 | 在电流环中对应 |
|------|------|---------------|
| $R(s)$ | 给定输入 | $i_d^*$ 或 $i_q^*$（目标电流） |
| $Y(s)$ | 实际输出 | $i_d$ 或 $i_q$（实测电流） |
| $C(s)$ | IMC 控制器 | **待设计的控制器** |
| $G(s)$ | 被控对象 | PMSM 绕组（RL 负载） |
| $\hat{G}(s)$ | 内部模型 | $G(s)$ 的数学模型（$\approx G(s)$） |
| $Y_m(s)$ | 模型输出 | 模型预测的电流值 |
| $D(s)$ | 扰动估计 | $Y(s) - Y_m(s)$: 模型误差 + 外部扰动 |

**核心思想: ** IMC 将被控对象的数学模型 $\hat{G}(s)$ 嵌入控制器内部. 反馈信号不是输出 $Y(s)$, 而是**模型误差** $D(s) = Y(s) - \hat{G}(s)U(s)$. 在理想情况下（模型精确匹配、无外部扰动）, $D(s)=0$, 系统等价于开环控制. 

假设模型完美匹配（$\hat{G}(s) = G(s)$）且无外部扰动, 此时 $D(s) = Y(s) - \hat{G}(s)U(s) = 0$, 反馈通路完全断开: 
$$E(s) = R(s) - D(s) = R(s) - 0 = R(s)$$
$$E(s) = R(s)$$ 

系统退化为纯开环: 
$$U(s) = C(s) \cdot R(s)$$
$$Y(s) = G(s) \cdot U(s) = G(s)C(s)R(s)$$

如果要实现**完美跟踪**（$Y(s) = R(s)$）, 必须有: 
$$G(s)C(s) = 1 \quad\Rightarrow\quad \boxed{C(s) = \frac{1}{G(s)}}$$
**IMC 的核心设计原则: 理想控制器 = 被控对象的逆.** 

## IMC模型等效反馈控制器
> **为什么需要这一步？** 上一节告诉我们理想 IMC 控制器是 $C(s) = 1/G(s)$，但这个 $C(s)$ 往往不可物理实现。需要一个通用的"翻译器"——无论 $C(s)$ 最终设计成什么样（加滤波器后），都能把它转换为嵌入式代码中可直接使用的经典反馈控制器 $F(s)$。下面的推导就是找到这个翻译公式。

> **什么是"嵌入式代码中可直接使用的"？** $F(s)$ 的输入是 $R-Y$（给定减反馈），输出是 $U$（控制量）。这和嵌入式 C 代码的控制循环结构**完全一致**：
>
> ```c
> // 每个控制周期执行的代码——这就是 F(s) 的离散化实现
> float error = i_ref - i_measured;       // 对应 R(s) - Y(s)
> float u = Kp * error + Ki * integral;   // 对应 F(s) · Error(s)
> pwm_set_duty(u);                        // U(s) 驱动被控对象
> ```
>
> **为什么 $C(s)$ 不能直接这样用？** 因为 $C(s)$ 的输入在 IMC 结构中是 $E(s) = R - D$，而 $D = Y - \hat{G}U$ 需要内部模型 $\hat{G}$ 实时计算。C 代码要直接使用 $C(s)$ 就必须在固件里跑一个"虚拟电机模型"，这显然不现实。$F(s)$ 则通过结构图等效变换把 $\hat{G}$ "吸收"进了控制器内部，对外暴露的接口就是简单的"误差入、控制出"。

根据框图列出基本方程：
**Step 1 — 误差信号：**
$$E(s) = R(s) - D(s)$$
       $$ = R(s) - [Y(s) - \hat{G}(s)U(s)]$$

**Step 2 — 控制量：**
$$U(s) = C(s) \cdot E(s)$$

**Step 3 — 代入消去 E(s)：**
$$U(s) = C(s)\{R(s) - [Y(s) - \hat{G}(s)U(s)]\}$$
展开：
$$U(s) = C(s)R(s) - C(s)Y(s) + C(s)\hat{G}(s)U(s)$$
移项：
$$U(s) - C(s)\hat{G}(s)U(s) = C(s)[R(s) - Y(s)]$$
$$[1 - C(s)\hat{G}(s)] \cdot U(s) = C(s)[R(s) - Y(s)]$$

**Step 4 — 解出等效控制器：**
$$U(s) = \frac{C(s)}{1 - C(s)\hat{G}(s)} \cdot [R(s) - Y(s)]$$

定义**等效反馈控制器** $F(s)$：
$$\boxed{F(s) = \frac{C(s)}{1 - C(s)\hat{G}(s)}}$$

于是 IMC 结构等价于如下经典反馈结构：
```mermaid
flowchart LR
    R["R(s)"] -->|"+"| SUM["Σ"]
    SUM -->|"E'"| F["F(s)<br/>等效反馈控制器"]
    F -->|"U(s)"| G["G(s)<br/>被控对象"]
    G -->|"Y(s)"| OUT["输出"]
    OUT -->|"-"| SUM
```
> **关键：** 任何 IMC 控制器 $C(s)$ 都可以转换为等效的反馈控制器 $F(s)$。PI 控制器就是 $F(s)$ 取特定形式 ($K_p + K_i/s$) 时的结果。

通过结构图等效变换来直观展示：
**原始 IMC 结构（信号流图）：**
```mermaid
flowchart LR
    R["R(s)"] -->|"+"| S1["Σ₁"]
    S1 -->|"E(s)"| C["C(s)"]
    C -->|"U(s)"| SPLIT[" "]
    SPLIT --> G["G(s)"]
    G -->|"Y(s)"| S2["Σ₂"]
    S2 --> YOUT["Y(s) 输出"]
    SPLIT --> GHAT["Ĝ(s)"]
    GHAT -->|"Ym(s)"| S2
    S2 -->|"D(s)=Y-Ym"| S1
```

**Step A — 展开 $D = Y - \hat{G}U$，改写求和点：**
$$E = R - D = R - (Y - \hat{G}U) = (R - Y) + \hat{G}U$$
这一步相当于把原来的**一个求和点** $\Sigma_1$（输入 $R$ 和 $D$）拆成了**两个级联的求和点**：先做 $R-Y$，再加上 $\hat{G}U$。
```mermaid
flowchart LR
    R["R(s)"] -->|"+"| S1a["Σ₁a"]
    Y["Y(s)"] -->|"-"| S1a
    S1a -->|"R-Y"| S1b["Σ₁b"]
    S1b -->|"E(s)"| C["C(s)"]
    C -->|"U(s)"| SPLIT[" "]
    SPLIT --> G["G(s)"]
    G --> Y
    SPLIT --> GHAT["Ĝ(s)"]
    GHAT -->|"ĜU"| S1b
```

**Step B — 将 $\hat{G}U$ 的正反馈回路吸收进 $C(s)$：**
注意到 $C(s)$ 和 $\hat{G}(s)$ 形成了一个**局部反馈回路**，$\hat{G}U$ 以正号反馈到 $C$ 的输入端。根据 §2.4 的**反馈连接化简公式**，这个局部回路的等效传递函数为：
$$\frac{C(s)}{1 - C(s)\hat{G}(s)}$$

化简后得到：
```mermaid
flowchart LR
    R["R(s)"] -->|"+"| SUM["Σ"]
    SUM -->|"E'(s)=R-Y"| F["F(s)=C/(1-CĜ)"]
    F -->|"U(s)"| G["G(s)"]
    G -->|"Y(s)"| OUT["输出"]
    OUT -->|"-"| SUM
```
**这就是经典反馈结构！** 正向通路上的方块 $F(s) = \frac{C}{1-C\hat{G}}$ 以 $R-Y$ 为输入、以 $U$ 为输出——符合控制器的定义。

# 电流环PI参数计算
> 将前面介绍的 IMC 通用方法论应用到 PMSM 电流环。完整链路为：电压方程 → 前馈解耦 → 传递函数 $G_d(s)$ → 理想控制器 $C_{dm}(s)=1/G_d(s)$ → 加低通滤波器得 $C_d(s)$ → 等效变换 $F_d(s)=C_d/(1-C_d G_d)$ → PI 参数 $K_p, K_i$。

PMSM 在 d-q 旋转坐标系下的电压方程: 
$$u_d = R_s i_d + L_d \frac{di_d}{dt} \;-\; \omega_e L_q i_q$$
$$u_q = R_s i_q + L_q \frac{di_q}{dt} \;+\; \omega_e(L_d i_d + \psi_f)$$
其中 $\omega_e L_q i_q$ 和 $\omega_e(L_d i_d + \psi_f)$ 是 d-q 轴之间的**交叉耦合项**——q 轴电流的变化会影响 d 轴电压，反之亦然。这导致 d、q 轴无法独立控制。

---

**前馈解耦：** 在控制器输出端加上补偿项，恰好抵消耦合项。定义解耦后的等效电压 $u_{d0}, u_{q0}$：
$$u_{d0} = u_d + \omega_e L_q i_q = R_s i_d + L_d \frac{di_d}{dt}$$
$$u_{q0} = u_q - \omega_e(L_d i_d + \psi_f) = R_s i_q + L_q \frac{di_q}{dt}$$
> 解耦后，d 轴电压 $u_{d0}$ 只影响 d 轴电流 $i_d$，q 轴同理。两个轴变成完全独立的 SISO 系统，可以分别设计控制器。

拉普拉斯变换(零初始条件)：
$$U_{d0}(s) = R_s I_d(s) + s L_d I_d(s) = (R_s + s L_d) I_d(s)$$

因此，**解耦后的 d 轴电流环被控对象**为：
$$\boxed{G_d(s) = \frac{I_d(s)}{U_{d0}(s)} = \frac{1}{R_s + s L_d} = \frac{1/R_s}{1 + s \cdot L_d/R_s}}$$

整理为标准一阶惯性环节形式：
$$G_d(s) = \frac{K}{1 + \tau s}  \qquad K = \frac{1}{R_s}\;\text{(直流增益)}  \qquad \tau = \frac{L_d}{R_s}\;\text{(电气时间常数)}$$
> $K=1/R_s$ 表示"每伏电压产生多少安培稳态电流"；$\tau=L_d/R_s$ 表示"电流达到稳态值 63.2% 所需的时间"。$\tau$ 越小（小电感/大电阻），绕组电流响应越快。

---

根据 IMC 的核心设计原则：$C(s) = 1/G(s)$。对于 d 轴电流环：
$$C_{dm}(s) = \frac{1}{G_d(s)} = \frac{1 + \tau s}{K} = \frac{1 + s L_d/R_s}{1/R_s} = R_s + s L_d$$
**下标 "dm" 含义：** d 轴（d）、理想模型求逆（model inverse）。

展开：
$$C_{dm}(s) = R_s + sL_d$$
$R_s$：比例部分——稳态时输出电压 = 电流 × 电阻
$sL_d$：微分部分——瞬态时输出电压补偿电感产生的反电动势
**问题：** $C_{dm}(s)$ 的分子是 1 阶、分母是 0 阶——含有纯微分项 $sL_d$，在物理上**不可实现**

---

**引入低通滤波器：使控制器物理可实现**
**解决思路：** 在理想控制器后串联一阶低通滤波器，将分子分母阶次拉平，同时引入可调带宽参数。
$$C_d(s) = C_{dm}(s) \cdot \frac{\alpha}{s + \alpha}$$
其中 $\alpha$ 是**滤波器的截止频率（rad/s）**，也是**闭环系统的设计带宽**：$\alpha = \omega_c = 2\pi f_c$。$\alpha$ 越小，滤波越强、响应越慢、噪声抑制越好。

代入 $C_{dm}(s) = R_s + sL_d$：
$$\boxed{C_d(s) = (R_s + sL_d) \cdot \frac{\alpha}{s + \alpha} = \frac{\alpha R_s + \alpha L_d \cdot s}{s + \alpha}}$$

现在 $C_d(s)$ 分子 1 阶、分母 1 阶 → **物理可实现** ✅。$\alpha$ 是唯一的可调参数，决定了电流环的动态性能。

---

**等效变换：从 IMC 结构到经典反馈 PI**
$C_d(s)$ 虽然物理可实现，但它设计在 IMC 结构中（需要内部模型 $\hat{G}$ 并行运行）。需要代入公式 $F(s) = \dfrac{C(s)}{1 - C(s)\hat{G}(s)}$，将其转换为嵌入式代码可直接使用的**经典反馈控制器**，假设模型精确匹配（$\hat{G} = G$）：

**Step 1 — 计算 $C_d(s) \cdot G_d(s)$：**
$$C_d(s) \cdot G_d(s) = \left[(R_s + sL_d) \cdot \frac{\alpha}{s+\alpha}\right] \cdot \left[\frac{1}{R_s + sL_d}\right] = \frac{\alpha}{s+\alpha}$$

> $(R_s + sL_d)$ 与被控对象的分母恰好**完全抵消**，乘积只剩滤波器 $\alpha/(s+\alpha)$。这个抵消不是巧合——它正是 IMC"理想控制器 = 被控对象逆"这一设计原则的直接后果。

**Step 2 — 计算分母 $1 - C_d(s)G_d(s)$：**
$$1 - C_d(s)G_d(s) = 1 - \frac{\alpha}{s+\alpha} = \frac{s + \alpha - \alpha}{s+\alpha} = \frac{s}{s+\alpha}$$

**Step 3 — 代入 $F_d(s)$ 公式：**
$$F_d(s) = \frac{C_d(s)}{1 - C_d(s)G_d(s)} = \frac{(R_s + sL_d) \cdot \dfrac{\alpha}{s+\alpha}}{\dfrac{s}{s+\alpha}}$$

分母和分子的 $(s+\alpha)$ 相约：
$$F_d(s) = (R_s + sL_d) \cdot \frac{\alpha}{s} = \frac{\alpha R_s}{s} + \alpha L_d$$

**Step 4 — 整理为标准 PI 形式 $F(s) = K_p + \dfrac{K_i}{s}$：**
$$\boxed{K_p = \alpha L_d}$$
$$\boxed{K_i = \alpha R_s}$$
其中 $\alpha$ 是唯一的可调参数，物理含义为**闭环带宽**（rad/s）：$\alpha = \omega_c = 2\pi f_c$。

常用 $\alpha$ 选取方式
| $\alpha$ 选值 | 含义 | 适用场景 |
|:---|:---|:---|
| $\alpha = R_s / L_d = 1/\tau$ | 带宽 = 电气极点频率（rad/s） | **保守设计**：响应速度与绕组自然动态匹配 |
| $\alpha = 2\pi R_s / L_d$ | 推荐值 | **标准设计**：带宽 ≈ 电气频率（Hz）对应的角频率 |
| $\alpha = 2\pi f_{PWM} / 10$ | 带宽 ≈ PWM 频率的 1/10 | **工程经验**：兼顾响应与稳定性 |
| $\alpha = 2\pi \times 1000$ | 带宽 = 1kHz | **高性能设计**：电流环带宽 1kHz，适合高速伺服 |
> **设计含义：** 推荐的 $\alpha = 2\pi R_s/L_d$ 意味着将电流环带宽设定为 $R_s/L_d$（单位 Hz）对应的角频率。与保守设计 $\alpha = R_s/L_d$（带宽 = 电气极点频率 rad/s）相比，推荐值更激进（大 $2\pi \approx 6.28$ 倍），适用于高性能伺服场景。

# 转速环PI参数计算
PMSM 的机械运动方程为：
$$J \frac{d\omega_m}{dt} = T_e - T_L - B$$
其中：
| 符号 | 含义 | 单位 |
|------|------|------|
| $J$ | 转动惯量（电机转子 + 负载折算到电机轴） | kg·m² |
| $\omega_m$ | 机械角速度 | rad/s |
| $T_e$ | 电磁转矩 | N·m |
| $T_L$ | 负载转矩 | N·m |
| $B$ | 粘滞摩擦系数 | N·m·s |

在 $i_d = 0$ 矢量控制策略下，电磁转矩简化为：
$$\boxed{T_e = \frac{3}{2} p_n \psi_f i_q}$$
其中 $p_n$ 为极对数，$\psi_f$ 为永磁体磁链（Wb），$i_q$ 为 q 轴电流（A）。

---

将电磁转矩方程代入运动方程，并假设**空载起动**（$T_L = 0$）：
$$J \frac{d\omega_m}{dt} = \frac{3}{2} p_n \psi_f i_q - B\omega_m$$
整理为以 $i_q$ 为输入、$\omega_m$ 为输出的传递函数形式。先做拉普拉斯变换（零初始条件）：
$$J s \cdot \omega_m(s) = \frac{3}{2} p_n \psi_f \cdot i_q(s) - B \cdot \omega_m(s)$$
$$(Js + B) \cdot \omega_m(s) = \frac{3}{2} p_n \psi_f \cdot i_q(s)$$
$$\boxed{G_s(s) = \frac{\omega_m(s)}{i_q(s)} = \frac{1.5 p_n \psi_f}{Js + B}}$$

---

将 $G_s(s)$ 整理为"直流增益 × 一阶惯性"的标准形式：
$$G_s(s) = \frac{1.5 p_n \psi_f / B}{1 + s \cdot J/B} = \frac{K_m}{1 + \tau_m s}$$

其中：
$$K_m = \frac{1.5 p_n \psi_f}{B}  \qquad \tau_m = \frac{J}{B}$$
| 参数 | 物理含义 |
|------|---------|
| $K_m$ | 转速环直流增益：每安培 q 轴电流产生多少稳态机械角速度 (rad/s)/A |
| $\tau_m$ | 机械时间常数：转速达到稳态值 63.2% 所需的时间 |

---

$G_s(s)$ 的开环极点为：
$$s = -\frac{B}{J} = -\frac{1}{\tau_m}$$
**关键问题：** 在实际 PMSM 系统中，粘滞摩擦系数 $B$ 通常**非常小**（电机轴承摩擦极小），导致：
 - 开环极点 $s = -B/J$ 非常靠近虚轴（即原点附近）
 - 机械时间常数 $\tau_m = J/B$ 非常大
 - 自然响应**极其缓慢**且呈现**弱阻尼振荡**特性

---

**有功阻尼**
实际的 PMSM 系统中 $B$ 太小，导致系统自然阻尼不足。我们可以在控制算法中**人为引入一个等效的阻尼项**，将系统的开环极点从 $s = -B/J$ 向左移动到一个更合理的位置 $s = -\beta$。

具体做法：将 q 轴电流指令 $i_q^*$ 重新定义为：
$$\boxed{i_q^* = i_q' - B_a \cdot \omega_m}$$

其中：
| 符号 | 含义 |
|------|------|
| $i_q^*$ | 实际送入电流内环的 q 轴电流给定 |
| $i_q'$ | 转速环 PI 控制器输出的"纯加速电流"分量 |
| $B_a$ | **有功阻尼系数**（人为引入的等效摩擦系数） |
| $B_a \omega_m$ | 用于模拟阻尼转矩的电流分量 |

这相当于在算法层面"伪造"了一个与转速成正比的**阻尼转矩**：$\Delta T_e = 1.5p_n\psi_f \cdot B_a\omega_m$。转速越高，算法自动减少 q 轴电流给定，模拟了物理阻尼的效果。

> **对应《自动控制原理》参考章节：**
> - 胡寿松《自动控制原理》(第7版) **第4章** §4.3 根轨迹的绘制法则 —— 根轨迹的起点是开环极点。引入有功阻尼的本质是**重新配置开环极点**：将极点从不可控的 $s = -B/J$ 移动到人为指定的 $s = -\beta$。这相当于根轨迹分析中的"极点配置"思想。
> - **第6章** §6.2 根轨迹法校正 —— 校正（补偿）的目的是改变根轨迹的形状，使其经过期望的闭环极点位置。有功阻尼就是一种**串联校正**：在被控对象前串联一个比例反馈环节 $i_q = i_q' - B_a\omega_m$，等效于改变了系统的开环极点位置。

---

**引入有功阻尼后的被控对象**
将 $i_q = i_q' - B_a \omega_m$ 代入原运动方程（空载，$T_L=0$）：
$$J \frac{d\omega_m}{dt} = \frac{3}{2} p_n \psi_f (i_q' - B_a\omega_m) - B\omega_m$$
$$= \frac{3}{2} p_n \psi_f \cdot i_q' - \frac{3}{2} p_n \psi_f B_a \cdot \omega_m - B \cdot \omega_m$$
$$= \frac{3}{2} p_n \psi_f \cdot i_q' - \left(\frac{3}{2} p_n \psi_f B_a + B\right) \omega_m$$

拉普拉斯变换：
$$J s \cdot \omega_m(s) = \frac{3}{2} p_n \psi_f \cdot i_q'(s) - \left(\frac{3}{2} p_n \psi_f B_a + B\right) \omega_m(s)$$
$$\left[Js + B + \frac{3}{2} p_n \psi_f B_a\right] \cdot \omega_m(s) = \frac{3}{2} p_n \psi_f \cdot i_q'(s)$$

重新整理为新的传递函数

将方程两边同除以$J$，整理为标准一阶形式：
$$\left[s + \frac{B + 1.5 p_n \psi_f B_a}{J}\right] \cdot \omega_m(s) = \frac{1.5 p_n \psi_f}{J} \cdot i_q'(s)$$

定义**新的开环极点**（即等效阻尼带宽）：
$$\boxed{\beta = \frac{B + 1.5 p_n \psi_f B_a}{J}}$$
> **注意：** 分子中 $B$ **不乘** $1.5p_n\psi_f$。原因是 $B$ 本身就是机械阻尼系数（单位 N·m·s），已在机械运动方程中直接体现；只有 $B_a$（有功阻尼系数，单位 A·s/rad）需要通过转矩常数 $1.5p_n\psi_f$ 转换为等效机械阻尼。二者量纲不同，不可简单相加后再统一乘系数。

则有功阻尼系数可由目标极点反算：
$$\boxed{B_a = \frac{\beta J - B}{1.5 p_n \psi_f}}$$

引入有功阻尼后，转速环被控对象（从 $i_q'$ 到 $\omega_m$）变为：
$$\boxed{G_s'(s) = \frac{\omega_m(s)}{i_q'(s)} = \frac{1.5 p_n \psi_f / J}{s + \beta}}$$
即：
$$\boxed{G_s'(s) = \frac{K}{s + \beta}  \qquad K = \frac{1.5 p_n \psi_f}{J}}$$

---

对比：引入有功阻尼前后
| 特性 | 原始被控对象 $G_s(s)$ | 引入有功阻尼后的 $G_s'(s)$ |
|:---|:---|:---|
| **传递函数** | $\dfrac{1.5 p_n \psi_f}{Js + B}$ | $\dfrac{1.5 p_n \psi_f / J}{s + \beta}$ |
| **开环极点** | $s = -B/J$（靠近原点） | $s = -\beta$（可任意配置） |
| **极点决定因素** | 物理参数 $B, J$（不可控） | 设计参数 $\beta$（可控） |
| **自然响应** | 极缓慢、弱阻尼 | 快速、可按需设计 |
| **物理本质** | 仅靠物理摩擦阻尼 | 算法模拟 + 物理摩擦阻尼 |

---

**转速环 PI 参数整定**
闭环系统框图
引入有功阻尼后，转速环从 $i_q'$ 到 $\omega_m$ 的被控对象为 $G_s'(s) = K/(s+\beta)$。在此对象上设计 PI 控制器，构成闭环转速控制系统：
```mermaid
flowchart LR
    R["ω_m*<br/>给定转速"] -->|"+"| SUM["Σ"]
    SUM -->|"e_ω"| PI["C(s) = k_{pω} + k_{iω}/s<br/>转速环PI控制器"]
    PI -->|"i_q'"| G["G_s'(s) = K/(s+β)<br/>有功阻尼后的转速对象"]
    G -->|"ω_m"| OUT["实际转速"]
    OUT -->|"-"| SUM
```
**符号说明：**
| 符号 | 含义 |
|------|------|
| $\omega_m^*$ | 目标机械角速度（给定） |
| $\omega_m$ | 实际机械角速度（反馈） |
| $e_\omega = \omega_m^* - \omega_m$ | 转速偏差 |
| $C(s) = k_{p\omega} + k_{i\omega}/s$ | 转速环 PI 控制器 |
| $i_q'$ | 转速环输出的"纯加速电流"指令 |
| $G_s'(s) = K/(s+\beta)$ | 引入有功阻尼后的被控对象 |
| $K = 1.5 p_n \psi_f / J$ | 被控对象增益 |

---

**典型 I 型系统设计**
转速环的开环传递函数为：
$$G_{open}(s) = C(s) \cdot G_s'(s) = \left(k_{p\omega} + \frac{k_{i\omega}}{s}\right) \cdot \frac{K}{s + \beta}$$

$$= \frac{K(k_{p\omega} s + k_{i\omega})}{s(s + \beta)}$$

对应的**单位负反馈闭环传递函数**为（对消前，完整二阶形式）：
$$\boxed{G_{close}(s) = \frac{G_{open}(s)}{1 + G_{open}(s)} = \frac{K(k_{p\omega}s + k_{i\omega})}{s^2 + (K k_{p\omega} + \beta)s + K k_{i\omega}}}$$

其中 $K = \dfrac{1.5 p_n \psi_f}{J}$。分母展开后：
$$G_{close}(s) = \frac{(1.5p_n\psi_f/J)(k_{p\omega}s + k_{i\omega})}{s^2 + \left(\dfrac{1.5k_{p\omega}p_n\psi_f}{J} + \beta\right)s + \dfrac{1.5k_{i\omega}p_n\psi_f}{J}}$$
这是一个**二阶系统**，其动态性能（超调量、调节时间）由闭环极点在 $s$ 平面上的位置决定。

**设计策略：** 采用零极点对消法，将 PI 控制器的零点配置在 $s = -\beta$ 处，即令：
$$\frac{k_{i\omega}}{k_{p\omega}} = \beta \quad \Rightarrow \quad \boxed{k_{i\omega} = \beta \cdot k_{p\omega}}$$

> **自控原理知识点 —— 零极点对消（胡寿松《自动控制原理》第4章 根轨迹法）：**
>
> 将控制器的零点放在被控对象的极点位置上（$s = -\beta$），两者正好"对消"。对消后开环传递函数降为一阶积分环节，系统从二阶降为一阶，实现无超调的快速响应。
>
> **补充说明（第3章 §3.6 高阶系统的时域分析、第6章 §6.4 串联校正）：**
> - 对消前的开环传递函数 $K(k_{p\omega}s + k_{i\omega})/[s(s + \beta)]$ 是**二阶系统**（分母 $s$ 最高次幂 = 2，对应**Ⅰ型系统**——有一个纯积分环节 $1/s$）
> - 对消后变为 $K k_{p\omega}/s$，是**一阶无差系统**——对阶跃输入的稳态误差为零（Ⅰ型系统的固有特性）
> - **零极点对消的注意事项**：理论上完美对消的前提是模型精准（$\beta$ 准确已知），实际中参数误差会导致不完全对消，残留的"偶极子"（dipole）可能引起慢速拖尾。因此 $\beta$ 的选取也要考虑参数鲁棒性
> - **PI 控制器的频域解释**：$C(s) = k_{p\omega}(1 + \beta/s)$ 在低频段提供高增益（积分作用消除静差），在高频段增益趋于 $k_{p\omega}$（比例作用保证稳定性）

对消后的开环传递函数为：
$$G_{open}(s) = \frac{K \cdot k_{p\omega} (s + \beta)}{s(s + \beta)} = \frac{K \cdot k_{p\omega}}{s}$$

**零极点对消验证：** 将 $k_{i\omega} = \beta k_{p\omega}$ 代入对消前的完整闭环传递函数：

$$G_{close}(s) = \frac{K k_{p\omega}(s + \beta)}{s^2 + (K k_{p\omega} + \beta)s + K \beta k_{p\omega}} = \frac{K k_{p\omega}(s + \beta)}{(s + K k_{p\omega})(s + \beta)} = \frac{K k_{p\omega}}{s + K k_{p\omega}}$$
分子分母的 $(s + \beta)$ 因子恰好对消，系统从**二阶降为一阶**。这就是零极点对消法的数学本质。

> **设计选择：Ⅰ型系统 vs Ⅱ型系统**
>
> 本设计采用**Ⅰ型系统**（零极点对消）方法，使闭环系统成为一阶惯性环节，实现**无超调**的转速响应。这是伺服应用中转速环最常用的设计策略。
>
> 另一种思路是按**Ⅱ型系统**（典型三阶优化）设计，将 PI 参数按 $k_{p\omega} = \dfrac{J}{3 \times 1.5p_n\psi_f T_{\Sigma}}$、$k_{i\omega} = \dfrac{k_{p\omega}}{4T_{\Sigma}}$ 整定（$T_{\Sigma}$ 为转速环等效小时间常数），此时系统为三阶，抗负载扰动能力更强但会有约 8% 的超调。对于一般伺服应用，Ⅰ型系统的无超调特性更受青睐。

闭环传递函数为：
$$G_{close}(s) = \frac{G_{open}(s)}{1 + G_{open}(s)} = \frac{K \cdot k_{p\omega} / s}{1 + K \cdot k_{p\omega} / s} = \frac{1}{1 + \dfrac{s}{K \cdot k_{p\omega}}}$$
这是一个**标准一阶惯性环节**：$\dfrac{1}{1 + \tau s}$，其中 $\tau = \dfrac{1}{K \cdot k_{p\omega}}$。

---

**PI 参数公式推导**
设定期望的转速环闭环带宽为 $\omega_c$（rad/s），即希望闭环极点在 $s = -\omega_c$：
$$\frac{1}{1 + s / (K \cdot k_{p\omega})} \; \longleftrightarrow \; \text{时间常数} = \frac{1}{K \cdot k_{p\omega}}$$

取闭环时间常数 = $1/\beta$（即将闭环极点配置在 $s = -\beta$，与对消的零点/极点相同位置），则：
$$K \cdot k_{p\omega} = \beta$$
$$\boxed{k_{p\omega} = \frac{\beta}{K} = \frac{\beta J}{1.5 p_n \psi_f}}$$

配合零极点对消条件：
$$\boxed{k_{i\omega} = \beta \cdot k_{p\omega} = \frac{\beta^2 J}{1.5 p_n \psi_f}}$$

---




# 仿真模型

![image-20260712000639355](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712000639355.png)

模型初始化脚本如下：
```matlab
Vdc = 300;   
R = 0.9585;   
Ld = 0.004987;   
Lq = 0.005513;
flux = 0.1827;   
J = 0.0006329;   
B = 0.0003035;   
pn = 4;
Td = Ld/R;          % 电气时间常数（d 轴）
Tq = Lq/R;          % 电气时间常数（q 轴）
wd = 2*pi*1/Td;     % d 轴电流环带宽（rad/s）
wq = 2*pi*1/Tq;     % q 轴电流环带宽（rad/s）
```
wd 和 wq 就是 IMC 公式中的 α
$$wd = 2\pi \cdot \frac{1}{T_d} = 2\pi \cdot \frac{R}{L_d}  \qquad wq = 2\pi \cdot \frac{1}{T_q} = 2\pi \cdot \frac{R}{L_q}$$
这与**推荐公式** $\boxed{\alpha = 2\pi R_s/L_d}$一致

PI 参数与 IMC 公式的逐项对照
| 变量 | d 轴表达式 | d 轴数值 | q 轴表达式 | q 轴数值 | IMC 通用公式 |
|:---|:---|:---|:---|:---|:---|
| $\alpha$ | $wd = 2\pi R/L_d$ | $\approx 1208\text{ rad/s}$ | $wq = 2\pi R/L_q$ | $\approx 1092\text{ rad/s}$ | $\alpha = 2\pi R/L$ |
| $K_p$ | $L_d \cdot wd$ | $0.004987 \times 1208 \approx 6.02$ | $L_q \cdot wq$ | $0.005513 \times 1092 \approx 6.02$ | $\alpha L$ |
| $K_i$ | $R \cdot wd$ | $0.9585 \times 1208 \approx 1158$ | $R \cdot wq$ | $0.9585 \times 1092 \approx 1047$ | $\alpha R$ |

![image-20260712001217434](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712001217434.png)

## 仿真模型中两处红框标注的分析

仿真模型中有两处用红框标出的运算模块，它们分别对应 FOC 控制中的两个关键补偿环节：

---

### 红框一：电流环前馈解耦（Feedforward Decoupling）

**位置：** 位于电流环 PI 控制器输出之后、dq 反变换（或 SVPWM）之前。

**功能：** 计算 d-q 轴之间的交叉耦合补偿项，抵消电压方程中的耦合分量。

**数学原理：**

PMSM 在 d-q 旋转坐标系下的电压方程含有交叉耦合项：

$$u_d = R_s i_d + L_d \frac{di_d}{dt} \;-\; \omega_e L_q i_q$$

$$u_q = R_s i_q + L_q \frac{di_q}{dt} \;+\; \omega_e(L_d i_d + \psi_f)$$

其中 $\omega_e L_q i_q$ 和 $\omega_e(L_d i_d + \psi_f)$ 使得 d、q 轴**互相影响**——q 轴电流变化会扰动 d 轴电压，反之亦然。

PI 控制器是基于**解耦后的独立一阶对象** $G_d(s)=1/(R_s+sL_d)$ 设计的，输出的是"纯净"的 $u_{d0}$ 和 $u_{q0}$。要得到实际施加到电机上的电压指令，必须将耦合项加回去：

$$\boxed{u_d^* = u_{d0} - \omega_e L_q i_q}$$

$$\boxed{u_q^* = u_{q0} + \omega_e (L_d i_d + \psi_f)}$$

**Simulink 中的实现：**

红框一中的运算模块执行以下计算（使用模型初始化脚本中的参数）：

| 运算 | 表达式 | 使用的变量 |
|:---|:---|:---|
| d 轴补偿量 | $-\omega_e \cdot L_q \cdot i_q$ | `wm × pn`（电角速度 $\omega_e$）、`Lq`、`Iq` |
| q 轴补偿量 | $+\omega_e \cdot (L_d \cdot i_d + \psi_f)$ | `wm × pn`、`Ld`、`Id`、`flux` |

> **为什么叫"前馈"解耦？** 因为补偿量是根据**当前测量值**（$\omega_e, i_d, i_q$）直接计算后加到前向通道上的，不经过反馈回路。这与 PI 控制器的反馈校正（依赖误差积分）形成互补——前馈负责"预判"耦合效应，反馈负责消除残余误差。

```mermaid
flowchart LR
    subgraph PI_D["d轴PI控制器"]
        DPI["PI_d"]
    end
    subgraph PI_Q["q轴PI控制器"]
        QPI["PI_q"]
    end
    subgraph DECOUPLE["红框一：前馈解耦"]
        DCP_D["−ωe·Lq·iq"]
        DCP_Q["+ωe·(Ld·id+ψf)"]
    end
    DPI -->|"ud0"| SUM_D["Σ"]
    DCP_D -->|"补偿量"| SUM_D
    SUM_D -->|"ud*"| SVPWM["SVPWM + 逆变器"]
    QPI -->|"uq0"| SUM_Q["Σ"]
    DCP_Q -->|"补偿量"| SUM_Q
    SUM_Q -->|"uq*"| SVPWM
    SVPWM --> PMSM["PMSM"]
    PMSM -->|"id, iq, ωe"| DECOUPLE
```

---

### 红框二：转速环有功阻尼（Active Damping）

**位置：** 位于转速环 PI 控制器输出之后、进入 q 轴电流环给定之前。

**功能：** 在算法层面人为引入等效阻尼，将转速环开环极点从 $s=-B/J$ 左移至 $s=-\beta$。

**数学原理：**

详见上文「转速环PI参数计算 → 有功阻尼」章节的推导。核心公式：

$$\boxed{i_q^* = i_q' - B_a \cdot \omega_m}$$

其中：

| 符号 | 含义 | 来源 |
|:---|:---|:---|
| $i_q'$ | 转速 PI 输出的"纯加速电流" | 转速环 PI 控制器 |
| $B_a$ | 有功阻尼系数 | $B_a = \dfrac{\beta J - B}{1.5 p_n \psi_f}$ |
| $B_a \omega_m$ | 阻尼补偿电流 | 红框二的输出 |
| $i_q^*$ | 实际送入电流环的 q 轴给定 | 减法器的输出 |

**Simulink 中的实现：**

红框二包含一个**增益模块**（乘以 $B_a$）和一个**减法器**：

```
转速PI输出(i_q') ──→ [Σ: +] ──→ i_q*（送入电流环）
                      ↑
                      │ (-)
实测转速(ω_m) ──→ [×B_a] ──→ B_a·ω_m
```

**物理直觉：** 这相当于在算法层面"伪造"了一个与转速成正比的摩擦转矩。转速越高，自动从 q 轴电流指令中扣减越多，模拟了物理阻尼的制动效果——但不产生额外功耗。

---

### 两处红框的对比

| 对比维度 | 红框一：前馈解耦 | 红框二：有功阻尼 |
|:---|:---|:---|
| **作用层次** | 电流环（内环） | 转速环（外环） |
| **解决的问题** | d-q 轴电磁耦合 | 机械阻尼不足 |
| **数学模型来源** | d-q 电压方程 | 机械运动方程 |
| **补偿量形式** | 电压量（V） | 电流量（A） |
| **依赖的测量量** | $\omega_e, i_d, i_q$ | $\omega_m$ |
| **如果不加** | d、q 轴互相串扰，电流跟踪精度下降 | 转速响应振荡、超调严重 |
| **控制理论归类** | 前馈补偿（按扰动补偿） | 反馈校正（极点配置） |

> **共同点：** 两者都是基于电机精确数学模型的**前馈/补偿技术**，目的是将复杂的耦合/欠阻尼系统转化为简单的解耦/适度阻尼系统，使得在此基础上设计的 PI 控制器能够达到预期的动态性能。

---

# 仿真结果
![image-20260712001404130](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712001404130.png)

![image-20260712001417322](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712001417322.png)

![image-20260712001441641](PMSM矢量控制系统模型和MATLAB仿真.assets/image-20260712001441641.png)







# 从 Simulink 仿真到 MCU 实现：FOC 控制软件架构设计

---

## 一、从 Simulink 到 C 代码：核心问题

Simulink 仿真验证的是**算法在数学上正确**。将仿真模型落地到 MCU 固件，本质是将"连续域信号流图"转化为"离散中断驱动的模块化软件"。关键变化：

| 维度 | Simulink 仿真 | MCU 固件 |
|:---|:---|:---|
| 执行模型 | 信号流图，所有模块"同时"计算 | 中断驱动，逐模块顺序执行 |
| 数据类型 | 连续域双精度浮点 | 离散采样，定点或单精度浮点 |
| 时间基准 | 连续时间/固定步长求解器 | PWM 定时器中断（如 20 kHz） |
| 物理量单位 | SI 物理单位（V, A, rad/s） | ADC 计数值、标幺值或定点 Q 格式 |

> **核心思路：** 将 Simulink 模型中的每个功能块映射为一个软件模块，模块之间通过**共享数据结构**传递信号——这对应 Simulink 中的连线。

---

## 二、软件分层架构

FOC 固件采用经典嵌入式分层架构，从底层硬件到上层算法共分四层：

```mermaid
flowchart TD
    subgraph "第 4 层：应用层"
        APP["FOC 主控制循环<br/>• 状态机（启动/运行/故障）<br/>• 转速指令生成<br/>• 故障处理"]
    end
    subgraph "第 3 层：算法层"
        ALGO["控制算法模块<br/>• 电流环 PI<br/>• 转速环 PI + 有功阻尼<br/>• 前馈解耦<br/>• 弱磁控制（可选）"]
    end
    subgraph "第 2 层：数学层"
        MATH["坐标变换 & 调制<br/>• Clarke / Park / InvPark<br/>• SVPWM 扇区计算<br/>• 三角函数（查表或 FPU）"]
    end
    subgraph "第 1 层：驱动层"
        DRV["硬件抽象<br/>• ADC 电流采样触发<br/>• TIM1 PWM 输出<br/>• 编码器/Hall 位置读取<br/>• 过流保护比较器"]
    end
    
    APP --> ALGO
    ALGO --> MATH
    MATH --> DRV
    DRV -->|"中断触发"| APP
```

### 各层职责

| 层次 | 职责 | 不负责 | 执行时机 |
|:---|:---|:---|:---|
| **驱动层** | ADC 读数→实际电流换算；PWM 占空比→寄存器写入；编码器脉冲→角度累计 | 任何算法逻辑 | ADC 完成中断、TIM 更新中断 |
| **数学层** | 向量变换（abc↔αβ↔dq）、SVPWM 时间计算 | 控制决策 | 被算法层调用 |
| **算法层** | PI 计算、前馈补偿量计算、有功阻尼计算 | 硬件操作 | 被应用层在 PWM 中断中调用 |
| **应用层** | 状态机调度、转速斜坡生成、故障判断与保护 | 具体数学实现 | 主循环 + PWM 中断 |

---

## 三、模块划分与 Simulink 对应关系

将你图中的 Simulink 模型拆解为以下软件模块，每个模块有明确的**输入/输出接口**：

```mermaid
flowchart TD
    subgraph "中断入口（PWM 定时器触发，20kHz）"
        M1["模块1：电流采样<br/>────────<br/>输入：ADC 寄存器<br/>输出：Ia, Ib, Ic (A)<br/>对应Simulink：Ia,Ib,Ic 信号线"]
        M2["模块2：Clarke & Park<br/>────────<br/>输入：Ia, Ib, Ic, θe<br/>输出：Id, Iq<br/>对应Simulink：abc→dq0 变换块"]
        M3["模块3：电流环 PI<br/>────────<br/>输入：Id*, Iq*, Id, Iq<br/>输出：Vd0, Vq0<br/>对应Simulink：PI(s) 控制器块"]
        M4["模块4：前馈解耦<br/>────────<br/>输入：ωe, Id, Iq<br/>输出：Vd_ff, Vq_ff<br/>对应Simulink：红框一（解耦补偿）"]
        M5["模块5：InvPark<br/>────────<br/>输入：Vd, Vq, θe<br/>输出：Vα, Vβ<br/>对应Simulink：dq0→abc 变换块"]
        M6["模块6：SVPWM<br/>────────<br/>输入：Vα, Vβ, Vdc<br/>输出：Ta, Tb, Tc 占空比<br/>对应Simulink：Uref→pwm 生成"]
    end
    
    subgraph "低速循环（1~10kHz，在 PWM 中断中分频调用）"
        M7["模块7：速度计算<br/>────────<br/>输入：编码器脉冲 / θe 增量<br/>输出：ωm (机械角速度)<br/>对应Simulink：wm 信号"]
        M8["模块8：转速环 PI + 有功阻尼<br/>────────<br/>输入：ωm*, ωm<br/>输出：Iq*（送入模块3）<br/>对应Simulink：转速PI + 红框二"]
    end

    M1 --> M2 --> M3 --> M4 --> M5 --> M6
    M7 --> M8 --> M3
```

### Simulink 信号线 → 软件数据流

| Simulink 中的连线 | 软件中的实现 |
|:---|:---|
| 模块间的信号线 | 全局结构体（`FOC_Context`）中的成员变量，上一模块写、下一模块读 |
| 反馈回路（输出→输入） | 同一结构体变量，本次中断写入、下次中断读取 |
| 多速率信号（电流环 20kHz、转速环 2kHz） | 分频计数——转速环每 N 次电流中断执行一次 |
| Scope/Display 监视 | 调试器变量观察窗口 或 DAC 输出到示波器 |

---

## 四、控制时序设计

FOC 系统中，不同的控制任务有不同的实时性要求，需要分配不同的执行频率和中断优先级：

```mermaid
flowchart LR
    subgraph "PWM 定时器中断（最高优先级，20kHz）"
        ISR["电流环全链路<br/>采样→Clarke→Park→PI→解耦→InvPark→SVPWM<br/>（约 30~50μs 内完成）"]
    end
    subgraph "分频计数器"
        CNT["每 N 次电流中断触发一次"]
    end
    subgraph "转速环（1~5kHz）"
        SPD["速度计算 + 速度 PI + 有功阻尼<br/>输出新的 Iq 给定"]
    end
    subgraph "主循环（最低优先级）"
        MAIN["状态机、通信、故障判断<br/>参数更新、LED指示"]
    end

    ISR --> CNT --> SPD
    ISR -.->|"空闲时"| MAIN
```

### 时序参数建议

| 任务 | 执行频率 | 理由 |
|:---|:---|:---|
| **电流环** | = PWM 频率（16~20 kHz） | 电流环带宽需 ≥ 1 kHz，需高频执行 |
| **转速环** | 电流环的 1/5~1/10（1~4 kHz） | 机械响应慢于电气响应，无需与电流环同频 |
| **位置环**（如有） | 转速环的 1/2~1/5 | 位置响应最慢 |
| **故障保护** | PWM 中断中判断 | 过流保护必须在 1 个 PWM 周期内响应 |

---

## 五、数据结构设计：全局上下文

所有模块通过一个全局结构体共享数据。这相当于 Simulink 中连接所有模块的信号线的集合。结构体按功能分为以下几组：

```mermaid
flowchart TD
    subgraph "FOC_Context 全局结构体"
        subgraph "电机参数（只读，初始化时填入）"
            PARAM["Rs, Ld, Lq, flux, pole_pairs<br/>额定电流, 额定转速"]
        end
        subgraph "PI 参数 & 状态"
            PI["pi_id{Kp,Ki,integral,outLim}<br/>pi_iq{Kp,Ki,integral,outLim}<br/>pi_spd{Kp,Ki,integral,outLim}"]
        end
        subgraph "采样 & 变换结果（每周期更新）"
            MEAS["Ia, Ib, Ic → Id, Iq<br/>θe, ωe, ωm"]
        end
        subgraph "控制指令（每周期更新）"
            CMD["Id_ref, Iq_ref, ωm_ref<br/>Vd, Vq → Vα, Vβ"]
        end
        subgraph "输出（每周期写入硬件）"
            OUT["Ta, Tb, Tc → TIM CCR 寄存器"]
        end
    end
```

> **数据流单向原则：** 在一个控制周期内，数据按"采样→变换→PI→解耦→SVPWM"的顺序单向流动。每个模块只读取上一模块的输出和自己的状态变量，不跨模块直接访问。

---

## 六、各模块的接口定义

### 模块接口规范

```mermaid
flowchart LR
    subgraph "每个模块的标准接口"
        IN["输入参数<br/>（const 指针）"] --> PROC["处理函数<br/>（纯计算，不访问硬件）"]
        PROC --> OUT["输出参数<br/>（指针写入）"]
    end
```

### 6.1 驱动层接口

| 函数 | 功能 | 输入 | 输出 | 调用时机 |
|:---|:---|:---|:---|:---|
| `ADC_GetPhaseCurrents()` | 读取 ADC 结果寄存器 → 换算为实际电流 (A) | 无（读硬件寄存器） | Ia, Ib, Ic | PWM 中断开始 |
| `Encoder_GetAngle()` | 读取编码器计数值 → 换算为电角度 | 无（读硬件寄存器） | θe, ωm | PWM 中断开始 |
| `PWM_SetDuty()` | 将三相占空比写入 TIM1 CCR 寄存器 | Ta, Tb, Tc (0~1) | 无（写硬件寄存器） | PWM 中断结束 |

### 6.2 数学层接口

| 函数 | 功能 | 输入 | 输出 |
|:---|:---|:---|:---|
| `Clarke_Transform()` | abc → αβ | Ia, Ib, Ic | Iα, Iβ |
| `Park_Transform()` | αβ → dq | Iα, Iβ, θe | Id, Iq |
| `InvPark_Transform()` | dq → αβ | Vd, Vq, θe | Vα, Vβ |
| `SVPWM_Calc()` | αβ 电压 → 三相占空比 | Vα, Vβ, Vdc | Ta, Tb, Tc |

### 6.3 算法层接口

| 函数 | 功能 | 输入 | 输出 | 内部状态 |
|:---|:---|:---|:---|:---|
| `PI_Calc()` | 通用 PI 计算（含抗饱和） | ref, fbk | 控制量 | integral 累加值 |
| `Decoupling_Calc()` | 前馈解耦补偿量 | ωe, Id, Iq, Ld, Lq, flux | Vd_ff, Vq_ff | 无状态 |
| `ActiveDamping_Calc()` | 有功阻尼电流补偿 | ωm, Ba | 阻尼电流分量 | 无状态 |

---

## 七、控制流程图（一个 PWM 周期内）

```mermaid
flowchart TD
    START["PWM 定时器中断触发"] --> S1["① 读取 ADC → Ia, Ib, Ic (A)"]
    S1 --> S2["② 读取编码器 → θe, ωm"]
    S2 --> S3["③ Clarke: (Ia,Ib,Ic) → (Iα, Iβ)"]
    S3 --> S4["④ Park: (Iα, Iβ, θe) → (Id, Iq)"]
    S4 --> S5["⑤ 电流环 PI:<br/>Vd0 = PI(Id_ref, Id)<br/>Vq0 = PI(Iq_ref, Iq)"]
    S5 --> S6["⑥ 前馈解耦:<br/>Vd = Vd0 - ωe·Lq·Iq<br/>Vq = Vq0 + ωe·(Ld·Id + flux)"]
    S6 --> S7["⑦ InvPark: (Vd, Vq, θe) → (Vα, Vβ)"]
    S7 --> S8["⑧ SVPWM: (Vα, Vβ) → 三相占空比"]
    S8 --> S9["⑨ 写入 TIM CCR → 输出 PWM"]
    S9 --> CHECK{"转速环计数到?"}
    CHECK -->|"是"| SPD["⑩ 转速环 PI + 有功阻尼<br/>更新 Iq_ref"]
    CHECK -->|"否"| END_P["中断返回"]
    SPD --> END_P
    
    style S5 fill:#e8f5e9
    style S6 fill:#fff3cd
    style SPD fill:#e3f2fd
```

> 图中绿色块为电流环 PI（模块3），黄色块为前馈解耦（模块4），蓝色块为转速环（模块7+8）。

---

## 八、关键设计决策

### 8.1 PI 离散化方式

| 方式 | 公式 | 适用场景 |
|:---|:---|:---|
| **后向欧拉** | `integral += Ki * error * Ts` | 通用，简单稳定 |
| **双线性变换** | `integral += Ki * (error + error_prev) * Ts/2` | 对精度要求高的场景 |
| **增量式 PI** | `Δu = Kp*(e(k)-e(k-1)) + Ki*e(k)` | 需要无扰切换的场景 |

对于电机 FOC，**后向欧拉**足够（$T_s = 50\mu s$ 远小于电气时间常数）。

### 8.2 抗积分饱和策略

| 策略 | 做法 | 优缺点 |
|:---|:---|:---|
| **Clamping** | 输出超限时冻结积分 | 最简单 |
| **Back-calculation** | 输出超限时按比例回退积分 | 退出饱和更平滑 |
| **条件积分** | 仅在未饱和时累加 | 无额外计算 |

推荐 **Back-calculation**——性能最好，计算量可接受。

### 8.3 三角函数实现

| 方式 | 精度 | 速度 | 适用 MCU |
|:---|:---|:---|:---|
| `math.h` 的 `sinf()/cosf()` | FP32 全精度 | ~100 cycles（带 FPU） | STM32G4（有 FPU） |
| 查表 + 线性插值 | 取决于表大小 | ~20 cycles | 无 FPU 的 MCU |
| CORDIC 硬件加速 | 高精度 | ~10 cycles | STM32G4 专用外设 |

### 8.4 标幺化 vs 物理单位

| 方式 | 优点 | 缺点 |
|:---|:---|:---|
| **物理单位**（V, A） | 直观，与 Simulink 一致，易调试 | 需浮点，范围不统一 |
| **标幺值**（-1~1） | 统一范围，抗溢出，便于定点化 | 需定义基值，调试不直观 |

> **建议：** 有 FPU 的 MCU（如 STM32G4）用物理单位——与 Simulink 参数直接对应，减少换算错误。

---

## 九、调试方法论：从仿真到实际的分级验证

```mermaid
flowchart TD
    L1["阶段1：开环验证<br/>────────<br/>✓ 不接电机，PWM 输出正常<br/>✓ SVPWM 波形对称<br/>✓ 死区时间正确<br/>✓ ADC 采样噪声在允许范围"]
    L2["阶段2：电流闭环<br/>────────<br/>✓ 接电机，转子锁定<br/>✓ Id=0, Iq=小阶跃<br/>✓ 电流跟踪无振荡<br/>✓ 与Simulink仿真波形对比"]
    L3["阶段3：速度闭环<br/>────────<br/>✓ 空载启动<br/>✓ 低速→中速→高速<br/>✓ 加减速无过冲<br/>✓ 与Simulink仿真波形对比"]
    L4["阶段4：整机测试<br/>────────<br/>✓ 满载运行<br/>✓ 负载突加/突卸<br/>✓ 长时间温升<br/>✓ EMI/EMC 验证"]

    L1 --> L2 --> L3 --> L4

    style L1 fill:#ffebee
    style L2 fill:#fff3cd
    style L3 fill:#e8f5e9
    style L4 fill:#e3f2fd
```

### 各阶段的关键检查点

| 阶段 | 必须确认 | 可能的问题 |
|:---|:---|:---|
| **开环** | PWM 波形、死区、ADC 采样噪声 | 运放增益计算错误、采样时序偏移 |
| **电流闭环** | Id/Iq 阶跃响应波形 | PI 参数符号反了、坐标变换角度偏移 |
| **速度闭环** | 转速跟踪、加减速过程 | 有功阻尼系数不匹配、编码器方向反了 |
| **整机** | 效率、温升、带载能力 | IGBT 开关损耗过大、散热不足 |

---

## 十、与你项目中 stm32g4_foc 的对照

| 本文软件模块 | `stm32g4_foc` 工程中的对应位置 |
|:---|:---|
| 电流采样（模块1） | `Src/pwm_curr_fdbk.c` — ADC 注入组触发与三相电流重构 |
| Clarke/Park（模块2） | `Src/mc_math.c` — `MC_Clarke()`, `MC_Park()` |
| 电流环 PI（模块3） | `Src/mc_tasks.c` — `MC_ExecRegularConv()` 内的 PI 调用 |
| 前馈解耦（模块4） | `Src/mc_tasks.c` — `pFF_Component1`, `pFF_Component2` |
| InvPark（模块5） | `Src/mc_math.c` — `MC_RevPark()` |
| SVPWM（模块6） | `Src/mc_tasks.c` — 调用 `PWMC_SetPhaseVoltage()` |
| 速度计算（模块7） | `Src/mc_tasks.c` — `MCI_ExecSPD()` |
| 转速环 PI（模块8） | `Src/mc_tasks.c` — `MCT_ExecSpeedControl()` |
| 状态机 | `Src/mc_tasks.c` — 全局状态变量 `State`（Idle→Align→Start→Run→Fault） |
| 参数配置 | `Inc/pmsm_motor_parameters.h`, `Inc/mc_parameters.h` |

---

## 十一、总结

从 Simulink 到 MCU 的核心工作不是"翻译代码"，而是**架构设计**：

| 步骤 | 内容 |
|:---|:---|
| **① 拆模块** | 将 Simulink 信号流图拆为独立模块，定义每个模块的输入/输出 |
| **② 定层次** | 驱动层→数学层→算法层→应用层，每层只调用下一层 |
| **③ 画时序** | 确定每个模块的执行频率和中断优先级 |
| **④ 定接口** | 全局结构体承载信号，模块函数仅通过参数传递数据 |
| **⑤ 分级调** | 开环→电流闭环→速度闭环→整机，每步与 Simulink 仿真对比 |

> **一句话：** Simulink 仿真验证"数学上对不对"，软件架构设计解决"代码怎么组织"。好的架构让每个模块可独立测试、独立替换，出现问题能快速定位到具体模块。















