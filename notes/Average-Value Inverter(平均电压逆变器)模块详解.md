# Simulink Average-Value Inverter（平均电压逆变器）模块详解

> **文档来源**：MathWorks Motor Control Blockset 官方帮助文档（R2021b）
> 原文地址：<https://www.mathworks.com/help/releases/R2021b/mcb/ref/averagevalueinverter.htm>
>
> **一句话结论**：Average-Value Inverter 模块是三相全桥逆变器的**平均值等效模型**——它不模拟开关管的开通/关断过程，而是根据控制器给出的**三相占空比** $D_a, D_b, D_c$ 和**直流母线电压** $V_{dc}$，直接算出（一个开关周期平均意义上的）**电机端三相相电压** $V_a, V_b, V_c$，作为电机模型的输入。

---

## 1. 模块作用总览

| 维度 | 内容 |
|---|---|
| **核心作用** | 由占空比 + 直流电压 计算三相交流输出电压（平均意义） |
| **角色定位** | FOC 仿真中"功率级 / 被控对象（plant）"的逆变器本体 |
| **建模方式** | 平均值模型（average-value model），等效为受控电压源，忽略开关过程 |
| **典型搭档** | 前级：PWM 参考发生器（生成占空比）；后级：PMSM / 感应电机模型 |
| **引入版本** | R2020a |
| **库路径** | Motor Control Blockset / Electrical Systems / Inverters |
| **代码生成** | 支持（Simulink Coder，C/C++） |
| **定点支持** | 支持（Fixed-Point Designer） |
| **官方示例** | ① 带霍尔传感器的 PMSM 磁场定向控制；② 带编码器的感应电机（ACIM）磁场定向控制 |

**它解决的问题**：真实逆变器的桥臂输出是幅值为 $V_{dc}$ 的高频方波（PWM）。如果逐个建模 6 个开关管，仿真步长必须远小于开关周期，模型复杂、速度极慢；而电机控制器的设计（电流环、速度环、观测器）只关心低频的平均效果，开关纹波是"不需要的细节"。平均模型用一个受控电压源代替整个开关功率级，保留了占空比 → 电压的全部低频动态，仿真速度可提高几个数量级。

---

## 2. 官方公式

$$D_0 = \frac{D_a + D_b + D_c}{3}$$

$$V_a = V_{dc} \times (D_a - D_0)$$
$$V_b = V_{dc} \times (D_b - D_0)$$
$$V_c = V_{dc} \times (D_c - D_0)$$

| 符号 | 含义 | 范围/单位 |
|---|---|---|
| $D_a, D_b, D_c$ | 三相调制比（占空比） | $[0, 1]$ |
| $V_{dc}$ | 逆变器直流母线电压 | V |
| $V_a, V_b, V_c$ | 输出三相相电压 | V |
| $D_0$ | 三相占空比的平均值（零序/共模分量） | $[0, 1]$ |

---

## 3. 公式的物理推导（为什么必须减 $D_0$）

以三相全桥逆变器（3 个半桥 + 6 个开关管）为例，设 a 相上桥臂开关状态为 $S_a \in \{0,1\}$，则桥臂中点 a 相对直流母线中点 O 的瞬时电压为：

$$v_{aO} = S_a \cdot V_{dc}$$

在一个开关周期内取平均（$D_a$ 就是上管的平均导通时间占比）：

$$\langle v_{aO} \rangle = D_a \cdot V_{dc}$$

b、c 相同理。**但电机看到的是相电压 $v_{aN}$（相对电机中性点 N），而不是对母线中点的电压**，必须再减去中性点电位。

电机为三相对称、中性点悬空（三相三线制）的负载，恒有 $i_a + i_b + i_c = 0$，在三相对称条件下：

$$\langle v_{aN} \rangle + \langle v_{bN} \rangle + \langle v_{cN} \rangle = 0$$

由此可解出电机中性点 N 对母线中点 O 的平均电位：

$$V_{nO} = \frac{\langle v_{aO} \rangle + \langle v_{bO} \rangle + \langle v_{cO} \rangle}{3} = V_{dc} \cdot \frac{D_a + D_b + D_c}{3} = V_{dc} \cdot D_0$$

于是得到电机实际承受的相电压：

$$V_a = \langle v_{aO} \rangle - V_{nO} = V_{dc}(D_a - D_0)$$

**结论：$D_0$ 就是三相占空比的零序（共模）分量，"减 $D_0$"这一步本质上是在自动计算中性点电位、抵消共模电压。** 模块内部把"桥臂平均电压 → 中性点 → 相电压"这条链路一步做完了。

### 3.1 关键性质（工程上很有用）

1. **输出恒为零序电压**：$V_a + V_b + V_c = V_{dc}[(D_a+D_b+D_c) - 3D_0] = 0$；线电压 $V_{ab}=V_{dc}(D_a-D_b)$ 也不含共模。
2. **共模注入不变性**：给三相占空比同时叠加任意公共量 $k$（$D_x \to D_x + k$），$D_0$ 同步增加 $k$，输出 $V_x = V_{dc}[(D_x+k)-(D_0+k)]$ **不变**。
   - 所以 SPWM、SVPWM（min-max 注入）、DPWM 只要线电压相同，经本模块输出的相电压**完全相同**——PWM 策略的差异（开关损耗、线性区范围）不会体现在平均模型的输出上。这也是同一套 FOC 控制器可以搭配不同 PWM 策略的原因。
3. **幅值范围**：$D_{abc} \in [0,1]$，最大瞬时相电压出现在 $(D_a,D_b,D_c)=(1,0,0)$ 时：$V_a = V_{dc}(1-\tfrac13)=\tfrac23 V_{dc}$，即 $|V_x| \le \tfrac23 V_{dc}$。
4. **与调制方式的关系**：模块本身只做"平均"，能合成多大的正弦电压由**前级占空比生成模块**决定：
   - "围绕 0.5 对称"的 SPWM：$D_a = 0.5 + V_a^*/V_{dc}$，受 $D_a \le 1$ 限制，相电压幅值上限 $V_{dc}/2$；
   - SVPWM：零序注入把占空比"重新居中"，相电压幅值上限提高到 $V_{dc}/\sqrt{3}$（高约 15.47%）。
5. **与标幺制（PU）的对应**（MCB 官方约定）：
   - SVPWM 时电压基值 $V_{base} = V_{dc}/\sqrt{3}$，线性调制区恰好对应 **1.0 pu**，此时占空比恰好落在 $[0,1]$；
   - SPWM 时 $V_{base} = V_{dc}/2$。
   （见 [[电机驱动板从零学习制作路线]] 相关的标幺制说明，或 MCB 文档《Per-Unit System》）

---

## 4. 端口与数据类型

### 4.1 输入

| 端口 | 名称 | 说明 | 数据类型 |
|---|---|---|---|
| `Dabc` | 三相占空比 | 三相调制比（索引），范围 $[0,1]$，标量 | `single` / `double` / 定点 |
| `Vdc` | 逆变器直流电压 | 直流母线电压 $V_{dc}$，标量 | `single` / `double` / 定点 / `uint8` / `uint16` / `uint32` |

> ⚠️ **注意**：`Dabc` 的单位是**占空比（0~1）而不是伏特**。如果你手上的信号是三相电压参考 $V_a^*, V_b^*, V_c^*$，必须先按调制策略转换成占空比（例如 $D_a = 0.5 + V_a^*/V_{dc}$）再输入。
>
> ✅ `Vdc` 是**输入端口**而不是参数，所以可以接动态母线电压（如电池放电跌落、母线纹波的低频包络），模拟母线电压变化对输出电压的影响。

### 4.2 输出

| 端口 | 名称 | 说明 | 数据类型 |
|---|---|---|---|
| `Vabc` | 三相电压输出 | 与输入占空比对应的三相电压（V），标量 | `single` / `double` / 定点 |

### 4.3 其他

- 模块**没有可配置参数**（纯代数运算），采样时间由信号速率决定/自动继承；工程上通常运行在**控制中断速率（PWM 更新率）**下。
- 支持 C/C++ 代码生成与定点转换：既可以做仿真被控对象，也可以把"逆变器 + 电机"模型作为 plant model 在目标板/HIL 上实时运行。

---

## 5. 在 FOC 仿真中的位置（信号链路）

MCB 的 FOC 示例模型（如 `mcb_pmsm_foc_hall_f28069m`）中的典型接法：

```mermaid
flowchart LR
    SPD[转速 PI<br/>速度环] --> IQREF[Iq* 参考]
    IQREF --> CUR[电流环 PI<br/>d-q 轴]
    CUR --> IPARK[反 Park 变换]
    IPARK --> SVMG[PWM 参考发生器<br/>SVPWM / SPWM<br/>输出 Dabc 0~1]
    SVMG --> AVI[Average-Value Inverter<br/>Va = Vdc·Da - D0]
    VDC[Vdc 直流母线电压] --> AVI
    AVI --> PMSM[PMSM / IM 电机模型<br/>三相绕组 + 机械方程]
    PMSM --> ADC[相电流采样]
    ADC --> CUR
    PMSM --> POS[位置 / 转速反馈]
    POS --> IPARK
    POS --> SPD
```

- **控制侧**：电流环输出 d-q 电压 → 反 Park → 电压参考 → **PWM 参考发生器（旧称 Space Vector Generator）** 按 SVM/SPWM/DPWM 算出三相占空比 $D_{abc}$。
- **功率级（plant）**：$D_{abc}$ + $V_{dc}$ 送入 **Average-Value Inverter** → 输出 $V_{abc}$ → 施加到 PMSM/感应电机模型 → 产生电流/转速反馈，形成闭环。
- **部署到真实硬件时**：同一组 $D_{abc}$ 送入 ePWM 外设驱动真实功率级（真实开关动作发生在硬件里）；Average-Value Inverter + 电机模型构成仿真用 plant，部署时通常被条件使能/禁用，以保证"模型在环"与硬件行为的一致性。

> 用一句话概括链路两端的分工：
> **PWM 参考发生器决定"怎么调"（生成占空比），Average-Value Inverter 决定"调出来是多少伏"（占空比 → 电压）。**

---

## 6. 数值算例（帮助理解公式）

设 $V_{dc} = 24\ \text{V}$，控制器给出占空比 $D_a = 0.8,\ D_b = 0.3,\ D_c = 0.2$。

**第一步：零序分量**

$$D_0 = \frac{0.8 + 0.3 + 0.2}{3} = 0.4333$$

**第二步：桥臂平均电压（对母线中点 O）**

| 桥臂 | 占空比 | 平均电压 $\langle v_{xO}\rangle = V_{dc} D_x$ |
|---|---|---|
| a | 0.8 | 19.20 V |
| b | 0.3 | 7.20 V |
| c | 0.2 | 4.80 V |

**第三步：中性点电位与相电压**

$$V_{nO} = V_{dc} D_0 = 24 \times 0.4333 = 10.40\ \text{V}$$

| 相 | 计算 | 相电压 |
|---|---|---|
| a | $19.20 - 10.40$ | **8.80 V** |
| b | $7.20 - 10.40$ | **−3.20 V** |
| c | $4.80 - 10.40$ | **−5.60 V** |

验证：$8.8 - 3.2 - 5.6 = 0$ ✓（三相和恒为零）

**线电压**：$V_{ab}=12.0\ \text{V}$，$V_{bc}=2.4\ \text{V}$，$V_{ca}=-14.4\ \text{V}$（同样不含共模）。

> 物理直觉：三相占空比各自"偏向"的程度决定差分电压，三者的平均（共模）部分被电机中性点自动抵消，不产生相电流。

---

## 7. 典型应用场景

1. **FOC 控制算法开发与验证**（最主要用途）：
   - 电流环/速度环 PI 参数整定、解耦验证、弱磁控制验证；
   - 观测器（如 [[龙伯格观测器]] 相关笔记中的 Luenberger 观测器）与无感算法的闭环验证。
2. **官方示例**：
   - Field-Oriented Control of PMSM Using Hall Sensor（`mcb_pmsm_foc_hall_*`）；
   - Field-Oriented Control of Induction Motor Using Speed Sensor（带正交编码器的 ACIM FOC）。
3. **快速批量仿真**：参数扫描（电机电感、电阻、母线电压）、蒙特卡洛式验证。
4. **代码生成 / 实时仿真（HIL、PIL）**：模块支持 C 代码生成与定点，可作为目标板上的被控对象模型。
5. **教学**：直观建立"占空比 → 相电压"的映射，验证你对 SVPWM 占空比计算的理解（把任意 $D_{abc}$ 输入，观察 $V_{abc}$ 过滤掉共模后的结果）。

---

## 8. 局限性与适用边界（什么时候不要用它）

平均模型刻意丢弃了开关过程，因此**不能**用它分析：

- 开关频率及其边带谐波、**相电流纹波**、THD、转矩脉动的高频成分；
- **死区效应与死区补偿**（死区造成的电压偏差/波形畸变）；
- 开关损耗、器件导通压降、二极管续流过程；
- 电流采样时刻与开关噪声的关系（单电阻/三电阻采样策略验证）；
- EMI、过压尖峰等高频现象；
- 直流母线电压的高频波动对输出的影响（母线低频跌落可以建模，因为 $V_{dc}$ 是输入）。

需要以上分析时，应使用**开关级详细模型**：例如 Simscape Electrical 的三相变换器 / Universal Bridge + MOSFET/IGBT + 真实 PWM 信号，或 MCB 的开关级逆变器硬件模型。

> 前提假设也不可忽略：理想开关、忽略死区与压降、三相负载对称且中性点不接地。负载严重不对称时，$V_a+V_b+V_c=0$ 的前提不再成立。

---

## 9. 平均模型 vs 开关级详细模型 对比

| 对比项 | Average-Value Inverter（平均模型） | 开关级详细模型 |
|---|---|---|
| 开关器件 | 不建模，等效为受控电压源 | 6 个开关管 + 二极管逐一建模 |
| 数学形式 | 纯代数：$V_{dc}(D-D_0)$ | 微分方程 + 开关网络 |
| 仿真步长要求 | 控制周期量级即可（如 50 µs / 与中断同速率） | 需远小于开关周期（ns~µs） |
| 仿真速度 | 快（常快 2~4 个数量级） | 慢 |
| 电流纹波 / 谐波 | ❌ 不包含 | ✅ 包含 |
| 死区 / 开关损耗 / EMI | ❌ 不包含 | ✅ 可包含 |
| 控制算法验证 | ✅ 完全够用（低频动态一致） | ✅ 但代价高 |
| 硬件级分析（THD、损耗、采样） | ❌ 不适用 | ✅ 必须使用 |
| 代码生成 / 定点 | ✅ 支持 | 通常不支持 |

---

## 10. 容易混淆的点（FAQ）

1. **它是 PWM 生成器吗？**
   不是。它不产生开关波形，输入端接收的已经是占空比（来自 PWM 参考发生器/SVPWM 模块或外部算法）。它是"逆变器本体"的平均模型。

2. **输出不就是 $V_{dc} \times D_{abc}$ 吗？**
   不是。必须再减去零序分量 $D_0$，否则三相电压会带上共模偏置（对应的是"相对母线中点"的桥臂电压，而不是电机看到的相电压）。

3. **为什么输出和 SVPWM 的零序注入"无关"？**
   因为共模注入在 $D_x - D_0$ 中被自动抵消（§3.1 性质 2）。平均模型只保留差分（线电压）信息。

4. **它和 Simscape 的逆变器模型是什么关系？**
   二者描述同一个物理对象，只是精度层级不同：本模块 = 基波/平均层级；Simscape 开关模型 = 开关层级。控制设计用前者，硬件验证用后者。

5. **占空比超出 [0,1] 会怎样？**
   文档规定输入范围是 $[0,1]$；超出范围对应实际功率级无法实现的占空比，过调制/饱和行为应由前级调制模块保证。不要指望该模块做饱和钳位。

---

## 11. 工程使用建议

- **采样时间**：与 PWM 更新周期（控制中断）一致即可看到正确的闭环行为；无需为了"开关动作"加密步长。
- **母线电压**：用测量值（或母线模型）接入 `Vdc`，可复现母线跌落导致的电压输出下降。
- **与前级配合**：确保 `Dabc` 与 `Vdc` 的量纲一致（SI 标量或同一标幺基准）；用标幺制时注意 SVM 基准是 $V_{dc}/\sqrt{3}$。
- **定点实现**：注意 $D_0$ 计算中的"除以 3"在定点下的舍入处理。
- **与实测对照**：示波器测到的相电压含高频开关成分，应对比其低频包络/基波而不是瞬时值；平均模型输出天然等于该包络。

---

## 12. 相关模块关系图

```mermaid
flowchart LR
    subgraph CTRL[控制算法]
        FOC[FOC 电流环/速度环] --> IP[反 Park]
    end
    subgraph MOD[调制]
        IP --> PRG[PWM 参考发生器<br/>SVM/SPWM/DPWM<br/>Dabc ∈ 0~1]
    end
    subgraph PLANT[被控对象 plant]
        PRG --> AV[Average-Value Inverter<br/>Vabc = Vdc·(Dabc - D0)]
        VDC[Vdc] --> AV
        AV --> MOT[Surface Mount PMSM /<br/>Interior PMSM / Induction Motor]
    end
```

**官方 See Also**：Space Vector Generator（PWM 参考发生器）、Induction Motor、Interior PMSM、Surface Mount PMSM。

---

## 13. 总结

| 问题 | 答案 |
|---|---|
| 它是什么？ | 三相全桥逆变器的平均值等效模型（受控电压源） |
| 输入/输出？ | $D_{abc}\,[0,1]$ + $V_{dc}$ → $V_{abc}$（V） |
| 核心公式？ | $V_x = V_{dc}(D_x - D_0)$，$D_0=\frac{D_a+D_b+D_c}{3}$ |
| 减 $D_0$ 的意义？ | 自动求中性点电位，抵消零序/共模，输出恒满足 $V_a+V_b+V_c=0$ |
| 为什么用它？ | 忽略开关细节、仿真快、与控制器同速率、支持代码生成/定点 |
| 何时别用它？ | 分析纹波、谐波、THD、死区、损耗、EMI、采样噪声时改用开关级模型 |
| 在 FOC 中的角色？ | 仿真中"功率级"的逆变器本体：接 PWM 参考发生器，驱动 PMSM/IM 模型 |

## 14. 与 Simscape Universal Bridge 的区别及选型

> 两者经常被放在一起比较，但它们**不在同一个抽象层级**：Average-Value Inverter 是"电机控制视角"的平均模型（信号域），Universal Bridge 是"电力电子视角"的通用桥式变换器模型（物理域），默认是**开关级**的。

### 14.1 本质区别

| 对比项 | Average-Value Inverter（MCB） | Universal Bridge（Simscape/SPS） |
|---|---|---|
| 所属库 | Motor Control Blockset → Electrical Systems / Inverters | Simscape / Electrical / Specialized Power Systems / Power Electronics |
| 建模域 | **信号域**：纯 Simulink 输入/输出端口 | **物理域**：电气 conserving 端口（A/B/C、+/-）+ 门极脉冲输入 `g` |
| 建模层级 | 只做平均（唯一模式） | 默认**详细开关级**（Diodes / Thyristors / GTO / MOSFET / IGBT / Ideal Switch 可选），另有 `Switching-function based VSC` 和 `Average-model based VSC`（输入 uref、无谐波）两种等效模式 |
| 器件细节 | 无（理想受控源） | Ron、Lon、正向压降 $V_f$、缓冲电路 $R_s/C_s$、器件电压/电流测量 |
| 输入形式 | 占空比 $D_{abc}\in[0,1]$ + $V_{dc}$ | 三臂时门极脉冲向量 `[Q1...Q6]`（PWM/死区需自行产生）；平均模式输入 uref |
| 求解器/前置条件 | 无特殊要求，可固定步长按控制周期直接跑 | 需要 powergui 块；连续 stiff 求解器或离散定步长（典型 µs 级） |
| 仿真速度 | 极快 | 慢（比平均模型慢几个数量级） |
| 谐波 / 电流纹波 | ❌ 不包含 | ✅ 详细模式包含开关谐波与纹波 |
| 损耗 / 死区 | ❌ 不包含 | 导通损耗/压降可含；死区需自己在脉冲上实现 |
| 直流侧 | 不建模（不产生直流电流） | 自然包含双向功率流、母线动态、制动能量回馈 |
| 代码生成 | ✅ Simulink Coder（文档明确支持） | R2021b 词条同样标注 C/C++ 代码生成，但面向实时仿真/HIL（Simulink Real-Time、Speedgoat 等，依赖离散求解器设置），不属于 MCU 部署用途 |
| 定点支持 | ✅ Fixed-Point Designer | ❌ 不支持定点转换 |
| 引入版本 | R2020a | R2006a 之前 |
| 生命周期 | MCB 持续维护 | **SPS 已进入淘汰阶段**：社区反馈 R2025b 起库中已找不到该分组，MathWorks 当前文档标注其已于 R2026a 移除；官方提供 SPS Conversion Add-On（`spsConversionAssistant`）迁移到原生 Simscape |

### 14.2 选型建议（按目标场景）

| 你的目标 | 推荐 | 理由 |
|---|---|---|
| FOC 控制算法开发（闭环仿真、PI 整定、观测器验证） | **Average-Value Inverter** | 与 MCB 示例/控制器块同源，信号直连，仿真最快 |
| 控制器代码部署到 MCU（如 STM32G4 / TI C2000） | 被控对象用 **AVI**，且 plant 不参与部署 | 真实逆变器/电机替代 plant；AVI 支持代码生成与定点，保证同一模型既能仿真又能过代码生成 |
| HIL / 实时 plant（平均级精度即可） | AVI + 电机模型 | 轻量、可定点、容易跑实时 |
| 谐波、纹波、THD、损耗、死区、母线动态、故障研究 | **Universal Bridge**（详细器件模式）或原生 Simscape | 开关级现象只有开关级模型能反映；这类模型只用于仿真验证 |
| 开关级实时 HIL（实时机/FPGA） | 原生 Simscape Electrical + 实时目标工具链 | SPS 已淘汰；实时部署需专用目标与离散求解器 |

### 14.3 三句话结论

1. **"用于仿真"分两种**：只看低频/平均行为（控制开发）→ AVI；要看开关纹波/谐波/损耗（电力电子分析）→ Universal Bridge。
2. **"用于代码生成"分两种**：生成**控制器代码**（部署 MCU）时两个模块都不进代码（plant 被排除）；生成**被控对象代码**（HIL/实时仿真）时 AVI 是轻量首选，UB 的代码生成面向专业实时目标、不支持定点。
3. **前瞻**：SPS/Universal Bridge 已进入淘汰期，新项目建议直接用 MCB（AVI 等）+ 原生 Simscape Electrical；常规流程是"AVI 快速开发闭环 → 开关级模型做最终验证"，两者并不互斥。

---

## 参考资料

1. MathWorks, *Average-Value Inverter*, Motor Control Blockset, R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/ref/averagevalueinverter.htm>
2. MathWorks, *PWM Reference Generator*（旧称 Space Vector Generator），R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/ref/pwmreferencegenerator.html>
3. MathWorks, *Per-Unit System*, Motor Control Blockset, R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/gs/per-unit-system.html>
4. MathWorks, *Field-Oriented Control of PMSM Using Hall Sensor*, R2021b：<https://www.mathworks.com/help/releases/R2021b/mcb/gs/foc-pmsm-using-hall-sensor-example.html>

**相关笔记**：[[Surface Mount PMSM模块详解]] · [[SVPWM]] · [[PMSM矢量控制系统模型和MATLAB仿真]] · [[电流环PI参数整定(IMC)]] · [[龙伯格观测器]]
