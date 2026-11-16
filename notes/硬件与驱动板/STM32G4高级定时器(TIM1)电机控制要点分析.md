# STM32G4 高级定时器（TIM1/TIM8/TIM20）电机控制必学要点 —— 结合 `STM32G4_FOC_SpeedLoop_T1` 源码分析

> **依据**：RM0440 Rev 9 第 29 章 “Advanced-control timers (TIM1/TIM8/TIM20)”（PDF 第 **1144** 页起；寄存器描述 P1235~1286）。
> **实例**：本仓库 `open_source_src/STM32G4_FOC_SpeedLoop_T1`（霍尔有感 + 3 电阻/内部 OPAMP 电流采样 + 双闭环 FOC，10 kHz 中心对齐 PWM）。
> **关联**：[[STM32G4开发板原理图AI分析]]（§5 电流采样/§5.8 采样时刻）、[[SVPWM]]、[[电流环PI参数整定(IMC)]]。
> **本文目的**：回答两个问题 —— ① 电机控制到底需要掌握高级定时器的哪些内容（按重要性排列）；② 每一项在本工程里对应哪一行代码、哪个寄存器位、哪条控制算法。
>
> 行号约定：`Core/...` 均指 `open_source_src/STM32G4_FOC_SpeedLoop_T1/`；`HAL:xxx.c` 指该工程 `Drivers/STM32G4xx_HAL_Driver/`。

---

## 0 必学清单速览（TL;DR）

| # | 必学内容 | 为什么电机控制必须掌握 | 本工程落点 | RM0440 |
|:--:|:---|:---|:---|:---|
| 1 | **时基**：PSC/ARR/CNT/CKD、中心对齐计数 | 决定 PWM 频率、控制周期、死区分辨率、采样时刻的“时间栅格” | `tim.c:70-82`；`main.c:156-163` | 29.3.3~29.3.4（P1151-1165） |
| 2 | **重复计数器 RCR 与 UEV** | UEV 决定预装载寄存器（CCR/ARR）何时生效；也决定中断/DMA 频率 | `tim.c:80`（RCR=1） | 29.3.5（P1165-1166） |
| 3 | **预装载机制**（OCxPE/ARPE/UG） | 避免运行中改 CCR 产生窄脉冲；理解“写入→生效”时刻 | `HAL` 在 `HAL_TIM_PWM_ConfigChannel` 置 OCxPE（`HAL:stm32g4xx_hal_tim.c:4244`）；`tim.c:82` ARPE=0 | 29.3.13（P1178-1186）、29.6.7 |
| 4 | **PWM1/PWM2 + 极性**（OCxM/CCxP/CCxNP） | CCR↔占空比↔相电压的符号与边界（0%/50%/100%）全靠这组位定义 | `tim.c:123-158`；`svpwm.h:195-208` | 29.3.13（P1178-1181）、29.6.11 |
| 5 | **互补输出与使能链**（CCxE/CCxNE/MOE/OSSR/OSSI/OISx） | 上/下桥臂能不能输出、关断时是“安全电平”还是 Hi-Z，全由这条链决定 | `motor_driver.h:77-112`；`HAL_TIM_PWM_Start` → MOE（`HAL:...tim.c:1455-1461`） | 29.3.17（P1189-1192）、29.6.11 Table 282（P1261） |
| 6 | **死区发生器**（BDTR.DTG / DTR2） | 防直通（炸管）的第一道保险；死区大小影响低速波形与采样窗口 | `tim.c:168`（DTG=120） | 29.3.17、29.6.20（P1267-1271） |
| 7 | **ADC 触发链**（CC4/TRGO/TRGO2） | 电流采样时刻 = 控制效果与噪声的命门 | `tim.c:151-158`、`main.c:161-163`、`adc.c:159/274` | 29.3.31（P1232）、29.3.16 |
| 8 | **刹车保护 Break/Break2** | 过流时硬件级关断 PWM（微秒级），比软件快一个数量级 | `tim.c:111-121/170-178`、`comp.c:57-72` | 29.3.18~29.3.19（P1192-1199） |
| 9 | **中断/DMA**（DIER/SR/EGR/DCR/DMAR） | COM/更新/CC 事件的中断与 DMA 批量刷新 CCR（多轴/高级 PWM 用） | 本工程仅使能 NVIC，未开对应 DIER 位（见 §11） | 29.3.32~29.3.34、29.6.4/29.6.5（P1244-1248） |
| 10 | **6-step / COM 事件**（CCPC/CCUS/COMG） | 方波 BLDC 换相/在线切换输出通道时的“影子寄存器提交”机制 | 本工程不用（FOC） | 29.3.21（P1201）、29.6.2/29.6.6 |
| 11 | **XOR + Hall / 编码器接口** | 位置反馈的一种硬件方案（TIM4 用得最多，高级定时器同样支持） | 本工程用 TIM4 Hall 模式（`tim.c:207-274`、`main.c:175`） | 29.3.25/29.3.28/29.3.29（P1207-1226） |
| 12 | **定时器同步**（TRGO→从定时器/ADC） | 多定时器相位对齐、把采样/换相节拍传给其他外设 | 本工程未用（单 TIM1 承担全部） | 29.3.30（P1227-1232） |
| 13 | **Dithering / UIFREMAP / 非对称 PWM** | 高分辨率 PWM、无锁读取计数值——中高端场合 | 未用（知道存在即可） | 29.3.13/29.3.27（P1181-1186/1225） |

> 📌 一句话记忆：**FOC 用的是“时基 + PWM + 互补/死区 + 触发 + 刹车”这五件事**；其余（6-step、编码器、同步、DMA burst）属于按需技能。

---

## 1 高级定时器在 FOC 系统中的位置

### 1.1 三条链路（本工程的真实数据流）

```
                     ┌─────────────────────── TIM1（高级定时器） ───────────────────────┐
  控制算法            │  时基: 中心对齐 10kHz                                             │
  (电流环/速度环)     │  CH1/CH2/CH3 ── PWM1+互补+死区 ──► PA8/9/10 + PB13/14/15 ──► FD6288T ──► 三相桥
       │              │  CH4  ── PWM2/CCR4=ARR-2 ── OC4REF ──►  ┌── ADC1 注入(U,W)        │
       │              │                                          ├── ADC2 注入(V)          │
       └──────────────┤  BRK ◄── COMP1 ◄── PB1(OPAMP3/ W相电流) ◄──┘  10kHz JEOS 中断 ──► FOC │
                      └──────────────────────────────────────────────────────────────────┘
```

* **驱动链**：TIM1 CH1~CH3（+CH1N~CH3N）→ 6 路 PWM → 栅极驱动 → 三相桥。代码：`motor_driver.h:77-136`、`main.c:586/606-611`。
* **采样链**：TIM1 CH4 比较事件 → ADC1/ADC2 注入组 → `HAL_ADCEx_InjectedConvCpltCallback`（`main.c:680-712`）→ FOC。代码：`adc.c:159/274`。
* **保护链**：W 相运放输出（PB1）→ COMP1（阈值来自 DAC3）→ `tim_brk` → 硬件清 MOE 关断输出。代码：`comp.c:57-72`、`tim.c:111-121`。

### 1.2 高级定时器和通用定时器的差异（为什么电机控制非它不可）

| 能力 | 高级（TIM1/8/20） | 通用（TIM2~5） | 对电机控制的意义 |
|:---|:--:|:--:|:---|
| 互补输出 + 死区（BDTR） | ✅ | ❌ | 半桥直通保护、驱动时序 |
| 刹车输入（BKIN/BKCMP） | ✅ | ❌ | 硬件过流关断 |
| 重复计数器 RCR | ✅ | ❌（无 RCR） | 更新节拍可调、可整周期更新 |
| ADC 触发（TRGO/TRGO2、CCx） | ✅ 丰富 | 部分支持 | 与电流采样时刻同步 |
| 6-step/COM 事件、CCPC/CCUS | ✅ | ❌ | 方波换相/在线切通道 |
| 编码器/Hall 接口 | ✅（含 XOR） | ✅（TIM4=Hall 常用） | 位置反馈 |

> 本工程把“重活”都给了 TIM1：PWM + ADC 触发 + 刹车；把 Hall 交给通用定时器 TIM4（`tim.c:207-274`）——这也是 ST 参考设计的常见分工（换相/测速与 PWM 解耦，互不牵制）。

---

## 2 必学点 ①：时基与 PWM 频率（RM 29.3.3~29.3.5）

### 2.1 需要掌握的寄存器与概念

| 寄存器/位 | 作用 | 容易踩的坑 |
|:---|:---|:---|
| `CR1.CEN` | 计数使能 | HAL 的 `HAL_TIM_PWM_Stop()` 会顺手清 CEN（`HAL:...tim.c:1508`），见 §11 的重启问题 |
| `CR1.CMS[1:0]` | 计数模式：00=边沿，01/10/11=中心对齐 1/2/3 | 中心对齐下 `DIR` 只读；运行中禁止写 CNT |
| `CR1.CKD[1:0]` | 时钟分频：定义 **tDTS**，供死区与数字滤波使用 | 很多人误以为它改计数频率；实际影响死区分辨率 |
| `PSC` | 预分频（1~65536） | 修改后要等 UEV 才装载（有缓冲） |
| `ARR` | 周期；中心对齐下实际周期=2×(ARR+1) 个计数 | ARPE=0 时写入立即生效 |
| `CNT` | 计数器 | 中心对齐运行中写 CNT 会出现异常行为（RM 明示） |
| `RCR` | 重复计数器：每 N+1 个“计数极值事件”产生一次 UEV | 中心对齐模式下**上溢+下溢都**算事件 |
| `EGR.UG` | 软件产生更新事件：把预装载值搬进影子寄存器 | 配置完、启动前调一次最稳（RM“safest way”） |

### 2.2 关键公式（直接用）

$$f_{PWM}=\frac{f_{tim\_ker\_ck}}{2\times(ARR+1)}\quad\text{(中心对齐)} \qquad t_{tick}=\frac{1}{160\,\text{MHz}}=6.25\,\text{ns}$$

$$t_{DTS}=2^{CKD}\times t_{tick}\qquad DT=DTG\times t_{DTS}\ \ (\text{DTG}[7:5]=0xx)$$

$$duty\approx\frac{CCR}{ARR+1}\quad\text{(PWM1 + 高有效，中心对齐)}$$

### 2.3 本工程数值（可对照 .ioc 与代码）

| 项目 | 值 | 来源 |
|:---|:---|:---|
| TIM1 时钟 `tim_ker_ck` | **160 MHz**（SYSCLK=160MHz，APB2 分频=1） | `main.c:117`、`RCC` 配置；工程注释同 |
| `PSC` | 0（`1-1`） | `tim.c:72`、`.ioc:360` |
| `ARR` | 7999（`8000-1`） | `tim.c:76`、`main.c:160` |
| `CMS` | 01（中心对齐模式 1） | `tim.c:74`、`.ioc:355` |
| `CKD` | DIV2 → **tDTS = 12.5 ns** | `tim.c:78`、`.ioc:354` |
| `RCR` | 1 → UEV 每 2 个极值事件（=每周期 1 次，10 kHz） | `tim.c:80`、`.ioc:362` |
| `ARPE` | 0（ARR 立即生效） | `tim.c:82` |
| PWM 频率 | 160 MHz /(2×8000) = **10 kHz** | `main.c:156-158` |
| 计数器时间栅格 | 6.25 ns/计数；整周期 16000 计数 = 100 µs | 自上三行推出 |

### 2.4 代码映射（配置顺序就是 RM 推荐的配置顺序）

```c
/* tim.c:70-82   基础时基 */
htim1.Instance = TIM1;
htim1.Init.Prescaler   = 1 - 1;                        /* PSC=0        */
htim1.Init.CounterMode = TIM_COUNTERMODE_CENTERALIGNED1;/* CR1.CMS=01  */
htim1.Init.Period      = 7999;                          /* ARR          */
htim1.Init.ClockDivision = TIM_CLOCKDIVISION_DIV2;      /* CR1.CKD=01   */
htim1.Init.RepetitionCounter = 1;                       /* RCR=1        */
htim1.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
HAL_TIM_Base_Init(&htim1);        /* -> TIM_Base_SetConfig 写 CR1/PSC/ARR/RCR */
...
HAL_TIM_Base_Start(&htim1);       /* main.c:162  -> CR1.CEN=1 */
```

### 2.5 工程实践要点

1. **中心对齐的收益**：三相 PWM 对称 → 低次谐波/共模电压更小；每个 PWM 周期有两个“零矢量窗口”（谷/峰两侧），天然适配下桥臂采样；死区在两个边沿均匀插入，低速畸变对称、便于补偿。
2. **RCR 的选择**：RCR=1 时 CCR 每周期更新一次（与 10 kHz 电流环同步）。若把 RCR=0，UEV 变成 20 kHz，可“半周期也刷新占空比”以提高等效分辨率，但同时把预装载/中断频率翻倍——改之前先想清楚时序代价（RM 29.3.5 明说 center-aligned 下可以每周期更新两次）。
3. **CMS=01 vs 10 vs 11**：只影响 `CCxIF` 在哪半周期置位（01=下计数、10=上计数、11=两者）。本工程不依赖 CC 中断，选 01 无影响；一旦要用 CC 中断做“非对称更新”，必须先弄清这点。

---

## 3 必学点 ②：PWM 输出、CCR→占空比与三相电压矢量（RM 29.3.13）

### 3.1 本工程 PWM 通道配置

| 通道 | 用途 | OCMode | CCR | 极性 | 代码 |
|:--:|:---|:---|:---|:---|:---|
| CH1/2/3 | U/V/W 上桥臂（+CH1N/2N/3N 下桥臂） | **PWM1** | 运行中由 SVPWM 更新 | 主/互补均高有效 | `tim.c:123-149` |
| CH4 | **只做 ADC 触发**（不引出引脚） | **PWM2** | 7998（=ARR−2） | — | `tim.c:151-158`、`main.c:161-163` |

`HAL_TIM_PWM_ConfigChannel` 会置 `OCxPE=1`（CCR 预装载，`HAL:...tim.c:4244`），因此 **CCR 写入在下一个 UEV 生效**——这正是 FOC 每周期刷新占空比不产生毛刺的机制（`motor_driver.h:160-173` 注释也强调了这点）。

### 3.2 CCR↔占空比↔相电压（调试必须能心算）

| CCR 值 | 上管占空比 | 三相桥状态 | 相电压(对 GND) |
|:---|:---|:---|:---|
| 0 | 0% | 下管恒通 | ≈0 V |
| 4000 | ≈50% | 零矢量（三相同占空比） | Vbus/2（等效 0 电压矢量） |
| 7999/8000 | 100% | 上管恒通 | ≈Vbus |
| >ARR+1 | 100%（钳位） | 上管恒通 | ≈Vbus |

* SVPWM 代码给出的比较值公式（`svpwm.h:195-208`）：
  $$t_i=\left(0.5-\frac{v_i+v_{offset}}{V_{bus}}\right)\times PWM\_PERIOD$$
  注意注释明确指出：**该式相对相电压是“反相”的**（PWM1+高有效下 CCR 越大相电压越高）。理解全链路符号（Park 反变换 → SVPWM → CCR → 相电压）是“电流环正反馈/负反馈”判断的关键，调试时务必用已知电压矢量实测核对（与 [[STM32G4开发板原理图AI分析]] §5.9.6 的极性章节配合看）。
* **自举充电**利用的就是“CCR=0 → 下管全通”：`motor_driver.h:127-136` 的 `motor_pwm_lowside_on()`，对应状态机 CHARGE_BOOT（`main.c:513-515`，10 ms）。
* **停止安全值**：状态机进入 RUN/校准前先写 50% 零矢量（`main.c:486-488`、`:566`），`motor_driver.h:183-187` 的 `motor_pwm_set_safe()` 同义。

### 3.3 控制算法视角：为什么“占空比刷新”必须绑定 UEV

* FOC 在 ADC ISR（10 kHz，PWM 周期末尾）里算出新 CCR → 下一个 UEV 生效 → 从采样到执行恰好 **一个 PWM 周期**的延迟（$T_{delay}=100\,\mu s$）。
* 这段延迟是电流环设计 $T_{\Sigma i}$ 的一部分（见 [[电流环PI参数整定(IMC)]]）；改 RCR/改更新时机等于改延迟，会直接影响带宽与稳定裕度。

---

## 4 必学点 ③：互补输出、死区与输出使能链（RM 29.3.17 + 29.6.11 + 29.6.20）

### 4.1 输出控制链（Table 282 的工程简化版）

| MOE | OSSI | OSSR | CCxE | CCxNE | 结果（对上/下管） |
|:--:|:--:|:--:|:--:|:--:|:---|
| 1 | x | 1 | 1 | 1 | 正常互补输出 + 死区 |
| 1 | x | 1 | 1 | 0 | 只输出上管（下管无效/Hi-Z，取决于 OSSR） |
| 1 | x | 1 | 0 | 1 | 只输出下管（注意：此时 **不反相**，RM 旁注） |
| 0 | 0 | x | x | x | **输出全断（Hi-Z/GPIO 接管）** |
| 0 | 1（+时钟） | x | x | x | 先异步到无效电平，再经死区到 OISx/OISxN 设定电平 |

* 本工程配置：`OSSR=0、OSSI=0`（`tim.c:162-164`）→ **一旦 MOE=0（停止/刹车），6 路输出被释放为 Hi-Z**。
  风险提示（结合 [[STM32G4开发板原理图AI分析]] §4.4：本板没有栅源下拉）：驱动芯片输入悬空/浮空电平是否安全要由 FD6288T 内部结构保证；若追求失效安全，建议 `OSSI=1` 并把 `OISx/OISxN` 配成明确电平（见 §11 改进建议）。
* MOE 的软件控制：`HAL_TIM_PWM_Start()` 会置 CCxE+MOE（`HAL:...tim.c:1455-1461`），`HAL_TIM_PWM_Stop()` 清 CCxE 且清 MOE（同文件 `1500-1505`）；本项目 `motor_driver.h:77-112` 把 6 个通道的启停封装了起来。
* 刹车事件的硬件动作：**MOE 被异步清零**（RM P1194），输出立刻进入安全状态，不需要 CPU 参与——这就是“硬件过流保护比软件快”的原因。

### 4.2 死区发生器（BDTR.DTG / DTR2）

RM 的 DTG 公式（P1271，原文照抄）：

```
DTG[7:5] = 0xx => DT = DTG[7:0] x tdtg , tdtg = tDTS
DTG[7:5] = 10x => DT = (64+DTG[5:0]) x tdtg , tdtg = 2 x tDTS
DTG[7:5] = 110 => DT = (32+DTG[4:0]) x tdtg , tdtg = 8 x tDTS
DTG[7:5] = 111 => DT = (32+DTG[4:0]) x tdtg , tdtg = 16 x tDTS
```

**本工程验算**：`DeadTime=120` = 0b0111_1000 → 命中 `0xx` 档 → DT = 120 × tDTS；`CKD=DIV2` → tDTS = 2×6.25 ns = 12.5 ns → **DT ≈ 1.5 µs**。
⚠️ 工程内注释写“约 375 ns @160 MHz”（`motor_driver.h:25`）、硬件分析文档写“≈900 ns”，三者不一致——按 RM 公式应为 1.5 µs，**建议示波器实测**（探 U31~U33/U28~U30 与对应 PWM，见 [[STM32G4开发板原理图AI分析]] §9）。

| 相关位 | 作用 | 本工程 |
|:---|:---|:---|
| `BDTR.DTG[7:0]` | 死区时长（10 位分档） | 120 |
| `DTR2.DTAE/DTGF` | 非对称死区（上升/下降沿不同值） | 未用（DTR2 保持复位） |
| `DTR2.DTPE` | 死区预装载（运行中在线改死区） | 未用 |
| `BDTR.LOCK` | 写保护（DTG/极性/OCxM 冻结） | OFF（调好再锁更安全） |

死区对**控制**的影响：任何半桥死区都会造成“实际相电压 ≠ 指令占空比”的偏差，低速/小电流时尤甚（需要死区补偿）；同时死区决定了零矢量采样窗口两侧的“安全边距”。

### 4.3 代码映射

```c
/* tim.c:160-190  刹车与死区 */
sBreakDeadTimeConfig.DeadTime = 120;                /* BDTR.DTG       */
sBreakDeadTimeConfig.BreakState = TIM_BREAK_ENABLE; /* BDTR.BKE=1     */
sBreakDeadTimeConfig.BreakPolarity = TIM_BREAKPOLARITY_HIGH; /* BKP=1 */
sBreakDeadTimeConfig.BreakFilter = 2;               /* BKF=0010: 4×160MHz≈25ns */
sBreakDeadTimeConfig.AutomaticOutput = TIM_AUTOMATICOUTPUT_DISABLE; /* AOE=0 */
sBreakDeadTimeConfig.OffStateRunMode  = TIM_OSSR_DISABLE;  /* OSSR=0 */
sBreakDeadTimeConfig.OffStateIDLEMode = TIM_OSSI_DISABLE;  /* OSSI=0 */
sBreakDeadTimeConfig.LockLevel = TIM_LOCKLEVEL_OFF;        /* LOCK=00 */
HAL_TIMEx_ConfigBreakDeadTime(&htim1, &sBreakDeadTimeConfig);
```

---

## 5 必学点 ④：ADC 触发与采样时刻（RM 29.3.31 / 29.3.16）

### 5.1 两条触发路径（必须会区分）

| 路径 | 机制 | 本工程 |
|:---|:---|:---|
| 通用触发总线 | `TRGO`（CR2.MMS）/`TRGO2`（CR2.MMS2）→ 其他外设 | 配了 `TRGO=OC4REF`（`tim.c:102`）但**没有消费者** |
| 直达触发线 | 定时器 CCx 事件直接进 ADC 的 JEXTSEL 表（G4: `0b00001 = tim1_oc4`） | ✅ **真正生效的路径**：`adc.c:159/274` |

> 📌 结论：**“谁触发 ADC”要看 ADC 的 JEXTSEL/JEXTEN，而不是定时器 TRGO。** 本工程两者都配了 OC4REF，但只有直达线在起作用；TRGO 那段配置属于冗余（无害）。

### 5.2 CH4 触发点的位置推导（为什么它恰好在零矢量窗口中心）

配置：CH4=PWM2、`CCR4=ARR−2=7998`（`main.c:161`，CubeMX 值 `PulseNoDither_4=8000-2`）；CH1~3=PWM1+高有效，稳态占空比≈50%（CCR≈4000）。

```
CNT 曲线（中心对齐）：
    7999
   /      \                     ← 峰值：三相全部“上管关、下管开”
  /        \                        （PWM1 高有效时输出低）
 /          \
0 ---------- 0 ----------------------- 谷：三相全部“上管开”
        ↑                ↑
   OC4REF 上升沿      下一次开关沿
   (CNT=7998)         (CNT=max(CCR_i))
   ← 距离 ≈ ARR−max(CCR_i) 个计数 →
```

* PWM2 模式：`CNT ≥ CCR4` 时 OC4REF 置位 → 上升沿发生在 **CNT=7998**（峰值前 1 个计数），即“三下管全开”窗口的中间位置——离前后两侧开关沿都最远，最大化避开开关噪声。这与 [[STM32G4开发板原理图AI分析]] §5.8 的结论一致（文档里“谷底/谷峰”的叫法取决于极性约定，判据只有一条：三下管同时导通且噪声已衰减）。
* **窗口余量公式**（调参时用）：
  $$T_{margin}\approx\frac{ARR-\max(CCR_i)}{160\ \text{MHz}}$$
  例：50% 占空比（max CCR=4000）→ 余量 ≈ 25 µs；深度调制时 max CCR=7600 → 余量仅 ≈ 2.5 µs，必须保证 **ADC 转换序列在此之内完成**（本工程 ADC 时钟 40 MHz，CH3 采样 6.5 周期 + 12 bit 转换 ≈ 0.5 µs/通道，ADC1 两通道 ≈ 1 µs，余量足够；但调制比再高就会“采样点越过开关沿”）。
* 触发频率 = PWM 频率 = 10 kHz，对应电流环 `CL_TS=0.0001 s`（`current_loop.h:80`）。

### 5.3 代码映射

| 动作 | 代码 |
|:---|:---|
| CH4 产生触发脉冲 | `tim.c:151-158`（PWM2/Pulse=7998）、`main.c:161-163`（CCR4 与启动） |
| 启动 ADC 注入组（等触发） | `main.c:143-154`（自校准后 `HAL_ADCEx_InjectedStart_IT(&hadc1)`、`...Start(&hadc2)`） |
| ADC 侧选择 T1_CC4、上升沿 | `adc.c:159/161`（ADC1）、`adc.c:274/276`（ADC2） |
| 中断回调（FOC 节拍） | `main.c:680-712` → `foc_high_freq_task()` `main.c:293-317` |

> ⚠️ 调试提示：CH4 没有引出引脚（`main.c:163` 注释“仅用于ADC触发，不输出PWM”）。若要用示波器直接看“触发时刻”，最省事的办法是在 ADC ISR 里翻转一个空闲 GPIO 作为“采样指示”。

---

## 6 必学点 ⑤：刹车保护 Break / Break2（RM 29.3.18~29.3.19 + AF1）

### 6.1 本工程的保护链（逐级对应硬件与代码）

```
W相采样电阻 → OPAMP3(增益7.33,偏置1.65V) → PB1 ──► COMP1(+)   ┐
                                                    COMP1(-) ◄── DAC3_CH1(3000≈2.42V)
                                                       │
COMP1 输出高(过流) ──► TIM1 AF1.BKCMP1E=1 ──► tim_brk ──► MOE 异步清零 ──► 6路输出关断
```

| 环节 | 代码/寄存器 | 说明 |
|:---|:---|:---|
| 比较器配置 | `comp.c:57-72` | `InputPlus=IO2(PB1)`、`InputMinus=DAC3_CH1`、非反相、无迟滞、上升沿中断 |
| 比较阈值 | `main.c:166-167` | DAC3=3000/4096 → 2.42 V → 对应 **W 相下管电流 ≈ +21 A**（(2.42−1.65)/36.67 mV/A） |
| 刹车源选择 | `tim.c:111-121` | `TIM_BREAKINPUTSOURCE_COMP1` → HAL 写 `AF1.BKCMP1E=1`（`HAL:...tim_ex.c:2314-2320/2394-2406`） |
| 刹车使能与极性 | `tim.c:169-172` | `BDTR.BKE=1`、`BKP=1`；`AF1.BKCMP1P=0` → 按 RM P1278 “不反相（BKP=1 时高有效）” → COMP1 高电平触发 |
| 滤波 | `tim.c:174` | `BKF=2` → 4 个 160 MHz 采样 ≈ 25 ns 去毛刺（注意：滤波开启后 break 不再完全异步） |

### 6.2 触发后的行为（RM Table 275 + P1194-1198）

| 条件 | 输出行为 |
|:---|:---|
| `tim_brk` 有效 | 先异步到“无效电平”（防直通），再经死区后按 `OISx/OISxN` 强制电平；`OSSI=0` 时直接释放为 Hi-Z |
| `tim_brk2` 有效 | **只能关闭**（inactive），不能强制到自定义电平；且要求 `OSSR=OSSI=1` 才建议使用 |
| 优先级 | `tim_brk` > `tim_brk2` |
| 状态标志 | `SR.BIF/SBIF/B2IF`；中断由 `DIER.BIE` 使能；软件刹车可写 `EGR.BG/B2G` |
| 恢复（AOE=0 时） | MOE 保持 0，必须软件重新置 1；且 **break 输入是电平有效**——故障未消失时 MOE 无法置位，`BIF` 也无法清除 |
| 双向模式（BKBID） | 断/复位安全销；需 `BKDSRM` 释放再轮询复位 |

### 6.3 本工程现状与改进建议（重要）

1. **只监了一相、只监了一个方向**：COMP1 只接 W 相（PB1），且只有在“PB1 电压 > 2.42 V”一边才触发（无迟滞）。A/B 相过流、负方向过流都不触发。
2. **软件“不知道”过流发生过**：`TIM1_BRK` 的 NVIC 打开了（`tim.c:298-300`），但 **DIER.BIE 没开**（HAL 配置项里没有），而且 `HAL_TIMEx_BreakCallback()`（弱函数，`HAL:...tim_ex.c:3309`）没有用户实现；`medium_freq_task` 的 `fault_inject` 恒为 `CL_FAULT_NONE`（`main.c:392`）。
   → 后果：Break 后 PWM 被硬件关断，但状态机仍在 RUN，速度环/电流环继续算，界面无故障提示，也不会自动停机。
   → 建议：`__HAL_TIM_ENABLE_IT(&htim1, TIM_IT_BREAK)` + 实现 `HAL_TIMEx_BreakCallback`（置故障标志、清 AOE/等确认），或至少在状态机里轮询 `BDTR.MOE`/`SR.BIF`。
3. **OSSI=0 的失效态是 Hi-Z**：本板无栅源下拉（原理图分析 §4.4），建议评估 `OSSI=1 + OISx=OISxN=0`（强制无效电平）是否更安全；若改，注意 `OSSR/OSSI/OIS` 都受 BDTR LOCK 影响，要在初始化一次写全。
4. **阈值可调**：DAC3 是运行时寄存器，可以把过流阈值做成参数（按电流标定 0.02197 A/LSB 反算 DAC 码）。

---

## 7 必学点 ⑥：中断、DMA 与事件（按需）

| 资源 | 位 | 用途 | 本工程 |
|:---|:---|:---|:---|
| 更新中断 | `DIER.UIE` / `SR.UIF` | 每 UEV 一次（RCR=1 → 10 kHz）中断，可做“慢任务节拍” | 未开（TIM1_UP 的 NVIC 开了但源未使能） |
| CC 中断 | `DIER.CCxIE` / `SR.CCxIF` | 捕获/比较事件，PMW 输入捕获/输出比较定时 | 未开 |
| 刹车中断 | `DIER.BIE` / `SR.BIF` | 过流事件软件化 | 未开（见 §11） |
| COM 中断 | `DIER.COMIE` / `SR.COMIF` | 换相事件（6-step / 通道切换） | 未用 |
| 更新 DMA | `DIER.UDE` | 每 UEV 批量写 CCR（**DMA burst**：`DCR.DBA/DBL` + `DMAR`，RM 29.3.32） | 未用（本工程软件直写 CCR，10 kHz 下 CPU 完全够） |
| CCRx DMA | `DIER.CCxDE` | 捕获数据搬运 | 未用 |

> 记忆点：**同一事件的中断/DMA 是“使能位在 DIER、标志位在 SR、产生在 EGR（软件触发）”三段式。** 看不到中断先查 DIER，再查 NVIC，最后查 SR 是否被别的代码清掉。

---

## 8 进阶能力（用到再学）

| 能力 | 章节 | 何时需要 | 要点 |
|:---|:---|:---|:---|
| **6-step PWM / COM 事件** | 29.3.21（P1201） | 方波 BLDC 驱动；FOC 里做“在线切换通道映射” | `CCPC=1` 让 CCxE/CCxNE/OCxM 进入预装载，`COMG`/COM 事件提交；`CCUS` 决定提交时机 |
| **XOR + Hall 接口** | 29.3.28/29.3.29（P1225-1226） | 用 1 个定时器输入抓 3 路 Hall（节拍=任一路跳变） | `CR2.TI1S=1` 把 TI1 接 XOR；从模式复位；捕获值算转速 |
| **编码器接口** | 29.3.25（P1207-1224） | 增量/正交编码器测速定位（G4 带 `ECR` 索引管理） | 单/双/四倍频，方向位、index、方向反转均在 `SMCR/CCMR/ECR` |
| **定时器同步** | 29.3.30（P1227-1232） | 多轴/多定时器相位锁定；TRGO 驱动从定时器复位/门控 | 主模式 `MMS` 输出，从模式 `SMS/TS` 接收 |
| **非对称/组合 PWM** | 29.3.14~29.3.16（P1186-1189） | 特殊调制、单电阻采样（3PWM 触发） | `GC5C`、`OC5M/OC6M`、TRGO2 与三次比较事件配合 |
| **Dithering** | 29.3.13（P1181） | 占空比分辨率不够（低频 PWM 场景） | `CR1.DITHEN`，CCR/ARR 低 4 位变“小数部分” |
| **UIFREMAP** | 29.3.27（P1225） | 需要原子读取 CNT+溢出标志 | `CNT[31]` 影子 UIF |

---

## 9 TIM1 寄存器速查（本工程切片）

地址偏移（RM 29.6，相对 TIM1 基址 `0x4001 2C00`）：

| 偏移 | 寄存器 | 本工程关键位/值 | 说明 |
|:---|:---|:---|:---|
| 0x00 | `CR1` | CMS=01、CKD=01、ARPE=0、CEN（运行时=1） | 计数模式/时钟分频/使能 |
| 0x04 | `CR2` | MMS=111（TRGO=OC4REF）、OISx/OISxN=0、TI1S=0 | TRGO 选择、刹车后电平、XOR |
| 0x08 | `SMCR` | 0（内部时钟，无从模式） | 时钟源/从模式 |
| 0x0C | `DIER` | 全部中断/DMA 使能位=0 | 见 §7/§11 |
| 0x10 | `SR` | 运行时 CCxIF/UIF/BIF 状态 | 标志 |
| 0x18/0x1C | `CCMR1/2` | CH1~3：OCxM=110(PWM1)、OCxPE=1；CH4：OCxM=111(PWM2)、OCxPE=1 | 模式与预装载 |
| 0x20 | `CCER` | CC1E/CC2E/CC3E/CC1NE/CC2NE/CC3NE/CC4E（启动后=1）；CCxP/CCxNP=0 | 输出使能与极性 |
| 0x24 | `CNT` | 运行时 0~7999 往返 | 计数 |
| 0x28 | `PSC` | 0 | 预分频 |
| 0x2C | `ARR` | 7999 | 周期 |
| 0x30 | `RCR` | 1 | 重复计数 |
| 0x34~0x40 | `CCR1~CCR4` | CCR1~3=SVPWM 结果；CCR4=7998 | 比较值 |
| 0x44 | `BDTR` | DTG=120、BKE=1、BKP=1、BKF=2、AOE=0、OSSR=0、OSSI=0、LOCK=00、**MOE=运行时有效** | 死区/刹车/主输出 |
| 0x60 | `AF1` | `BKCMP1E=1`、`BKCMP1P=0`（高有效触发）、ETRSEL/TI1SEL 默认 | 刹车输入源选择 |
| 0x3DC/0x3E0 | `DCR`/`DMAR` | 未用 | DMA burst |

**HAL 函数 ↔ 寄存器操作对照**（排查问题时很实用）：

| HAL 调用 | 主要寄存器动作 | 位置 |
|:---|:---|:---|
| `HAL_TIM_Base_Init` | CR1(CMS/CKD/ARPE/UDIS/URS)、PSC、ARR、RCR | `HAL:...hal_tim.c` `TIM_Base_SetConfig` |
| `HAL_TIM_PWM_ConfigChannel` | CCMR（OCxM/OCxPE/OCxFE）、CCER（CCxP/CCxNP） | `hal_tim.c:4220-4300` |
| `HAL_TIMEx_ConfigBreakDeadTime` | BDTR（DTG/OSSR/OSSI/LOCK/BKE/BKP/BKF/AOE/BKBID） | `hal_tim_ex.c` |
| `HAL_TIMEx_ConfigBreakInput` | AF1/AF2（BKINE/BKCMPxE/极性位） | `hal_tim_ex.c:2283-2410` |
| `HAL_TIM_Base_Start` | CR1.CEN=1 | `hal_tim.c:408` |
| `HAL_TIM_PWM_Start` / `HAL_TIMEx_PWMN_Start` | CCER.CCxE / CCxNE=1，BDTR.MOE=1，CR1.CEN=1 | `hal_tim.c:1438-1479`、`hal_tim_ex.c:1141` |
| `HAL_TIM_PWM_Stop` / `HAL_TIMEx_PWMN_Stop` | CCER.CCxE / CCxNE=0，BDTR.MOE=0，**CR1.CEN=0** | `hal_tim.c:1494-1516` |

---

## 10 调试与验收清单（用本板探针 U19~U35 + 代码打点）

| # | 验证项 | 方法 | 期望 |
|:--:|:---|:---|:---|
| 1 | 时基/频率 | 示波器测 U24（TIM1_CH1） | 周期 100 µs（10 kHz），中心对齐对称 |
| 2 | 互补 + 死区 | 同屏测 U24/U25（CH1/CH1N）或栅极 U28/U33 | 无重叠；量出死区 ≈ DTG 公式值（重点复核 1.5 µs 还是 375 ns） |
| 3 | 自举充电 | 观察 CHARGE_BOOT 阶段（10 ms）下管常通、栅极电压充到 ~12 V | 上电后半桥上管能正常开通 |
| 4 | 采样触发时刻 | ISR 翻转空闲 GPIO；或调 CCR4 观察电流波形变化 | 触发点落在“三下管全开”窗口；电流波形在触发处最干净 |
| 5 | 零矢量验证 | 50% 占空比时测三路栅极 | 三相上管全关（或全开，取决于极性约定）、电流在采样电阻上流动 |
| 6 | Break 保护 | 调低 DAC3 阈值（或注入电流）触发 COMP1 | MOE 被清、6 路 PWM 立刻关断；观察 BIF；验证恢复流程 |
| 7 | 中断/标志 | 调试器读 `TIM1->DIER/SR/BDTR` | 明确知道哪些中断“有 NVIC、无源”（见 §11） |
| 8 | CCR 生效时刻 | 大幅改 CCR，看 PWM 边沿何时变化 | 下一个 UEV 生效（无窄脉冲/毛刺） |

---

## 11 源码审查发现（TIM1 相关，建议逐条处理）

| # | 问题 | 证据 | 影响 | 建议 |
|:--:|:---|:---|:---|:---|
| 1 | **停止后重启可能卡在校准** | `motor_pwm_stop()`→`HAL_TIM_PWM_Stop()` 会清 **CEN**（`HAL:...hal_tim.c:1508`）；重启流程 OFFSET_CALIB 只写 CCR 不启动定时器（`main.c:485-489`），而校准样本依赖 CC4→ADC 触发（`current_loop.h:215-238`、`main.c:696-699`） | 第二次启动时 `calib_done` 可能永远不置位 → 状态机停在 OFFSET_CALIB | 在 OFFSET_CALIB 进入动作里补 `HAL_TIM_Base_Start(&htim1)`（或改成不停定时器、只关 MOE/CCxE）；修复后需回归测试“启-停-再启” |
| 2 | 死区注释与实际不符 | `motor_driver.h:25` 写 ~375 ns；RM 公式+j 工程 CKD/DTG 推算为 ~1.5 µs | 影响理解低频畸变/采样余量 | 示波器实测并在代码里改成实测值 |
| 3 | Break 无软件处理 | NVIC 开（`tim.c:298-300`）、BIE 未开；`HAL_TIMEx_BreakCallback` 未实现；`fault_inject` 恒 `CL_FAULT_NONE`（`main.c:392`） | 过流后硬件关波，但软件层无故障记录/提示，闭环仍在空转 | 开 BIE + 实现回调置故障；或轮询 `SR.BIF`/`BDTR.MOE` |
| 4 | 过流保护覆盖不全 | `comp.c:59-65`：仅 W 相、单方向、无迟滞 | A/B 相过流不保护 | 至少改三路比较器（COMP1/3/4 可接 OPAMP 输出），加迟滞 |
| 5 | `OSSI=0` 失效态为 Hi-Z | `tim.c:164`；本板无栅源下拉 | 失效安全性依赖驱动芯片输入特性 | 评估 `OSSI=1` + `OISx=0` 方案，并锁 LOCK |
| 6 | TRGO 配置冗余 | `tim.c:99-109` 配了 `MMS=OC4REF`，ADC 实际走 JEXTSEL 直达 | 无害，但易误导“以为是 TRGO 触发” | 注释说明或删除 |
| 7 | 中断源未使能但 NVIC 开着 | `tim.c:297-306` | 排障时误以为“有中断没进” | 注释说明，或补齐 `__HAL_TIM_ENABLE_IT` |

---

## 12 学习顺序与自测题（建议按周推进）

**学习顺序（结合本板练手）**

1. **时基**：改 PSC/ARR/CMS，用示波器验证频率公式；改 RCR 观察 UEV/占空比刷新变化。
2. **PWM 与 CCR**：用 CCR 手工输出 0%/50%/100%，同时算相电压；再对照 `svpwm.h` 的公式与 SVPWM 文档。
3. **互补/死区**：改 DTG，量出真实死区；思考它对低速电流波形的影响。
4. **触发链**：调 CCR4（往前/往后移），观察 ADC 采样点与电流波形噪声的关系；复现“触发点在窗口外”的坏波形。
5. **Break**：把 DAC3 阈值调到会触发的水平，观察 MOE/BIF/输出；实现一次“故障→停机→恢复”。
6. **进阶**：把 TIM1 的 Hall（XOR）模式跑通一次，理解为什么本工程仍选择 TIM4。

**自测题（能答上就算掌握）**

1. 本工程 PWM 频率怎么算？RCR=1 时 CCR 每次写入何时生效？
2. `DTG=120`、`CKD=DIV2`、`f=160 MHz` 的死区是多少？在哪查公式？
3. 为什么 ADC 触发点放在 `CCR4=ARR−2`？如果 `PWM1` 换成“低有效”，触发点应该往哪调？
4. MOE 被哪些事件清零？清零后输出是“安全电平”还是 Hi-Z，由哪些位决定？
5. Break 触发后，软件要经过哪些步骤才能重新输出 PWM？
6. `HAL_TIM_PWM_Stop()` 除了关通道，还会动哪个关键位？（提示：CEN）
7. 电流环改了 PWM 频率/更新时机，为什么 PI 参数要重算？

---

*文档生成：2026-09-29；依据 RM0440 Rev 9（P1144-1290）与 `open_source_src/STM32G4_FOC_SpeedLoop_T1` 源码逐行核对。代码行号以当前版本为准，改动代码后请同步更新本文。*
