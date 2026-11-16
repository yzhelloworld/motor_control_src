# 无感 FOC 转子位置/速度估算方法详解：SMO、PLL、HFI

> 适用平台：PMSM 无感 FOC（ST MCSDK、DengFOC、自研算法均可参照）
> 核心目标：在不使用 Hall/编码器/旋变的前提下，通过电流、电压和电机模型实时估算转子电角度 $\hat\theta_e$ 与电角速度 $\hat\omega_e$，从而完成坐标变换和闭环控制。

---

## 0. 为什么需要无感估算？

| 方案 | 优点 | 缺点 |
|---|---|---|
| Hall 传感器 | 简单、便宜 | 分辨率低（60° 电气），低速抖动，需安装 |
| 编码器/旋变 | 精度高 | 贵、占用空间、线缆多、安装要求高 |
| **无感（Sensorless）** | 无传感器、成本低、可靠性高、免维护 | 算法复杂，低速/零速辨识困难 |

无感方案本质上是**模型观测**：根据电机电压方程（反电动势包含位置信息）或**磁路凸极性**（d/q 轴电感差异包含位置信息），重构出转子位置。下面先详细解释这两个核心概念，再进入三种估算方法的讲解。

---

## 1. 基础概念：反电动势与凸极性

### 1.1 反电动势（Back-EMF）

#### 1.1.1 定义与物理来源

**反电动势**（Back Electromotive Force，BEMF）是指转子永磁体旋转时，其磁场被定子绕组"切割"，依据**法拉第电磁感应定律**在绕组中感应出的电动势：

$$
e = -\frac{d\psi}{dt}, \qquad \psi = \psi_f \cos\theta_e
$$

- $\psi_f$：转子永磁体在定子绕组上耦合的磁链幅值（常数，由磁钢强度与匝数决定）；
- $\theta_e$：转子电角度；
- 电动势由磁链的变化率产生，**方向遵循楞次定律**：感应电动势总是"阻碍"引起它的磁通变化，即与外加驱动电压方向相反，故称"反"电动势（电机学中也称感应电动势）。

#### 1.1.2 数学表达（三相 → αβ 坐标）

A 相绕组反电动势为：

$$
e_a = \frac{d(\psi_f\cos\theta_e)}{dt} = -\psi_f\omega_e \sin\theta_e
$$

三相相差 $120°$，经 Clarke 变换到 $\alpha\beta$ 静止坐标（本节式与第 2 节 SMO 中一致）：

$$
\boxed{\ \begin{cases} e_\alpha = -\psi_f \omega_e \sin\theta_e \\ e_\beta = \ \ \ \psi_f \omega_e \cos\theta_e \end{cases} \ }
$$

#### 1.1.3 两个决定性特性

1. **幅值正比于转速**：

$$
|e_{\alpha\beta}| = \psi_f\,\omega_e = K_e \cdot \omega_e
$$

   - 转速越高，反电动势越大；转速趋近于零时，反电动势也趋近于零。
   - **这正是 SMO/PLL 在中低速失效的根本原因**——低速下反电动势信号被噪声淹没，信噪比不足以重构位置。
   - $K_e$（反电动势常数）与转矩常数 $K_t$ 在 SI 单位制下数值相等：$K_e = K_t$（能量守恒的必然结果：$P = e\cdot i = \tau\cdot\omega$）。

2. **相位直接对应转子位置**：

   - $e_\alpha$、$e_\beta$ 恰为转子电角度的正弦、余弦函数，**反电动势矢量的方向就是转子磁极方向**：
   - $\theta_e = \arctan2(-e_\alpha,\ e_\beta)$——只要得到反电动势矢量，位置就唯一确定。这就是"反电动势包含位置信息"的含义。

#### 1.1.4 为什么不能直接"测"到反电动势？

电机的端电压方程：

$$
v = Ri + L\frac{di}{dt} + e
$$

- 反电动势并不单独出现在接线端子上，而是**叠加在电阻压降和电感压降之中**；
- 若直接对 $v - Ri$ 积分求 $e$，会因直流偏置、采样噪声和积分漂移而发散；
- 因此需要用**观测器（SMO/磁链观测器）**把 $e$ 从 $v$、$i$ 中"剥离"出来——这就是 SMO 存在的意义。

#### 1.1.5 与电机类型的关系

| 电机类型 | 反电动势波形 | 说明 |
|---|---|---|
| SPMSM（正弦波） | 正弦波 | FOC 直接使用，谐波小 |
| BLDC（方波控制） | 梯形波 | 六步换相可利用"反电动势过零检测"定位 |
| IPMSM | 正弦波（含谐波） | 谐波会给 SMO 估计引入位置误差 |

#### 1.1.6 工程注意点

- **温度影响**：温度升高时磁钢退磁，$\psi_f$ 减小 → 反电动势变小，高速运行时可能出现"反电动势不足"失控，需在高速区加弱磁保护；
- **逆变器饱和**：反电动势过大（超高速）时，驱动器输出电压可能不足以抵消反电动势，电流失控；
- **电压采样点**：SMO 使用的 $v_{\alpha\beta}$ 一般取**指令电压**（占空比折算）而非实测电压，死区效应会导致指令电压与实际电压偏差，需做死区补偿。

---

### 1.2 凸极性（Saliency）

#### 1.2.1 定义

**凸极性**指电机转子在 **d 轴（永磁体磁极方向）** 与 **q 轴（超前 d 轴 90° 电气角）** 两个方向上的**磁路磁阻不同**，导致两个轴向的电感不相等：

$$
L_d \ne L_q
$$

凸极率定义为 $\rho = L_q / L_d$（IPMSM 典型值 1.5~3）。这一"磁路上的不对称性"在高速运转与静止状态下**始终存在**，与转速无关——这是 HFI 能在零速工作的物理基础。

#### 1.2.2 物理来源

| 类型 | 结构 | 电感关系 | 说明 |
|---|---|---|---|
| **结构凸极**（内置式 IPMSM） | 永磁体埋入转子铁芯内部 | $L_d < L_q$ | d 轴磁路必须**穿过永磁体**，磁钢磁导率接近空气（$\mu_r\approx1$），磁阻大 → 电感小；q 轴磁路全走铁芯，磁阻小 → 电感大 |
| **表贴式 SPMSM** | 永磁体贴在转子表面 | $L_d \approx L_q$ | d/q 磁路几何对称，几乎无凸极，HFI 无法直接使用 |
| **饱和凸极**（饱和效应） | 任意结构，电流使磁路饱和 | $L_d$ 下降 | 定子电流使 d 轴磁路进入饱和后 $L_d$ 减小，出现"感应凸极"，表贴电机可借此做低速辨识，但信号弱 |

> 直观理解（IPMSM）：想象转子是一个"磁阻不圆"的轮子——顺着磁极方向（d 轴）磁场被磁钢"堵住"，电感小；垂直于磁极方向（q 轴）磁路通畅，电感大。转子转到不同角度时，从定子看进去的电感就会随转角周期变化。

#### 1.2.3 数学描述：电感矩阵随位置变化

dq 旋转坐标系下电感是对角矩阵（无交叉耦合时）：

$$
\mathbf{L}_{dq} = \begin{bmatrix} L_d & 0 \\ 0 & L_q \end{bmatrix}
$$

经坐标变换到 $\alpha\beta$ 静止坐标系（令 $L_0 = \dfrac{L_d+L_q}{2}$ 平均电感，$L_1 = \dfrac{L_d-L_q}{2}$ 半差电感）：

$$
\boxed{\ 
\mathbf{L}_{\alpha\beta}(\theta_e) =
\begin{bmatrix}
L_0 + L_1\cos 2\theta_e & L_1\sin 2\theta_e \\
L_1\sin 2\theta_e & L_0 - L_1\cos 2\theta_e
\end{bmatrix}
\ }
$$

**关键结论**：静止坐标系下的电感矩阵随 $2\theta_e$ 周期性变化——**位置信息以"2 倍电角度"的形式隐藏在电感（磁路）里**。若 $L_d = L_q$（无凸极，$L_1=0$），矩阵变为常数 $L_0\mathbf{I}$，位置信息完全消失，这也是为什么 HFI 对凸极电机才有效。

#### 1.2.4 为什么高频注入能看到凸极？

- 电感的差异只与**磁路结构**有关，与转速、反电动势无关——电机静止时凸极性依然存在；
- 在高频激励下（$\omega_h$ 很大），绕组阻抗由感抗主导：$Z \approx j\omega_h L$；
- 向电机注入高频电压 → 高频电流的幅值由导纳矩阵 $\mathbf{Y}(\theta_e) = \mathbf{L}_{\alpha\beta}^{-1}(\theta_e)$ 决定 → **电流响应随转子位置变化**；
- 用同步解调（混频 + LPF）把"载波"（高频注入信号）剥掉，剩下的包络就包含 $2\theta_e$（或经 PLL 直接收敛到 $\theta_e$）。

#### 1.2.5 工程注意点

- **凸极率越小，信号越弱**：$L_d-L_q$ 越小，高频电流包络调制深度越小，解调信噪比越低；表贴电机必须依赖饱和凸极，实现难度大、易受负载影响；
- **磁饱和会改变凸极性**：大电流下 $L_d$、$L_q$ 都会随电流变化，凸极方向可能发生偏移（交叉饱和），导致位置估计带偏差；
- **凸极率可测**：出厂/上电自学习（如离线辨识 $L_d$、$L_q$），用于 HFI 参数标定。

### 1.3 两种信息来源的本质对比

| 项目 | 反电动势路线 | 凸极性路线 |
|---|---|---|
| 利用的物理量 | 永磁磁链的**幅值 × 转速**（$\psi_f\omega_e$） | 磁路的**电感差异**（$L_d-L_q$） |
| 信息载体 | 反电动势矢量的**相位** | 电感矩阵中的 $2\theta_e$ 项 |
| 与转速的关系 | 正比于转速，**零速为零** | 与转速无关，**零速仍存在** |
| 与负载的关系 | 基本无关 | 受磁饱和影响 |
| 对电机的要求 | 任何 PMSM 均可 | 需要凸极性（IPMSM 最佳） |
| 对应方法 | SMO、PLL、磁链观测器 | HFI 高频注入 |

**一句话总结**：反电动势路线"看得见"磁场的方向，但转速越低越看不清；凸极性路线"摸得着"磁阻的差异，与转速无关——两者互补，构成"低速 HFI + 中高速 SMO/PLL"的完整无感方案。

---

## 2. SMO（Sliding Mode Observer，滑模观测器）

### 1.1 适用场景

- **中高速段**：一般 5%~10% 额定转速以上（取决于负载和电机参数）。
- 低速时反电动势幅值过小、信噪比低，SMO 性能急剧下降。
- 对电机参数变化（如电阻温漂、电感饱和）鲁棒性好——这是滑模的天然优点。

### 1.2 核心原理

PMSM 在 $\alpha\beta$ 静止坐标系下的电压方程为（表贴式 PMSM，$L_d = L_q = L_s$）：

$$
\begin{cases}
v_\alpha = R_s i_\alpha + L_s \dfrac{di_\alpha}{dt} + e_\alpha \\[6pt]
v_\beta = R_s i_\beta + L_s \dfrac{di_\beta}{dt} + e_\beta
\end{cases}
$$

其中反电动势（Back-EMF）：

$$
\begin{cases}
e_\alpha = -\psi_f \omega_e \sin\theta_e \\[4pt]
e_\beta = \ \ \ \psi_f \omega_e \cos\theta_e
\end{cases}
$$

**关键点**：反电动势 $e_{\alpha\beta}$ 中同时包含位置 $\theta_e$ 和速度 $\omega_e$ 的信息。只要估计出 $e_{\alpha\beta}$，就能反解出：

$$
\theta_e = \arctan2\left(-\hat e_\alpha,\ \hat e_\beta\right)
$$

但直接由方程积分得到 $e_{\alpha\beta}$ 会受噪声、积分漂移影响，因此用**滑模结构**来"观测"电流。

### 1.3 滑模观测器方程

构造电流观测器：

$$
\frac{d\hat i_\alpha}{dt} = -\frac{R_s}{L_s}\hat i_\alpha + \frac{1}{L_s}\left(v_\alpha - k \cdot \mathrm{sgn}(\hat i_\alpha - i_\alpha)\right)
$$

$$
\frac{d\hat i_\beta}{dt} = -\frac{R_s}{L_s}\hat i_\beta + \frac{1}{L_s}\left(v_\beta - k \cdot \mathrm{sgn}(\hat i_\beta - i_\beta)\right)
$$

取电流误差 $s = \hat i - i$ 为滑模面：

- 当观测电流与实际电流产生偏差时，符号函数 $\mathrm{sgn}(s)$ 提供一个高频切换项 $u = k\,\mathrm{sgn}(s)$；
- 只要切换增益满足 **$k > |e_{\alpha\beta}|_{\max}$**（可达性条件），系统会被强制收敛到滑模面 $s = 0$；
- 在滑模面上，**等效控制量** $u_{eq}$ 在统计意义上等于反电动势：

$$
u_{eq} = e_{\alpha\beta}
$$

因此对切换项做**低通滤波**（LPF）即可得到反电动势估计值 $\hat e_{\alpha\beta}$：

$$
\hat e_\alpha = \mathrm{LPF}\left(k\,\mathrm{sgn}(s_\alpha)\right), \qquad
\hat e_\beta = \mathrm{LPF}\left(k\,\mathrm{sgn}(s_\beta)\right)
$$

最后：

$$
\boxed{\ \hat\theta_e = -\arctan2(\hat e_\alpha,\ \hat e_\beta) \ } \quad \text{（或经 PLL 平滑，见第 3 节）}
$$

### 1.4 实现要点

1. **切换增益选取**：$k$ 必须大于最大反电动势幅值（正比于 $\psi_f\omega_e$）。$k$ 过小 → 无法收敛（不进入滑模）；$k$ 过大 → 抖振（chattering）严重，滤波后相位滞后大。
2. **符号函数平滑**：用饱和函数/双曲正切代替 $\mathrm{sgn}$，减小抖振：

   $$
   \mathrm{sat}(s) = \begin{cases} s/\varepsilon & |s| \le \varepsilon \\ \mathrm{sgn}(s) & |s| > \varepsilon \end{cases}
   $$

3. **LPF 相位补偿**：低通滤波引入相位滞后 $\varphi = -\arctan(\omega/\omega_c)$，会导致位置估计滞后，需按当前电角速度做**角度补偿**：

   $$
   \hat\theta_{comp} = \hat\theta_{LPF} + \arctan\!\left(\frac{\hat\omega_e}{\omega_c}\right)
   $$

   其中 $\omega_c$ 为 LPF 截止频率。
4. **反电动势幅值 → 转速**：$|\hat e| = \psi_f \hat\omega_e$，故 $\hat\omega_e = |\hat e|/\psi_f$。
5. **数字化离散**：采用前向欧拉法，以电流环周期（如 10~20 kHz）离散实现。

### 1.5 典型结构框图

```
u_αβ ──┐
       ├──▶ 电流观测器(带滑模项) ──▶ 误差 s ──▶ k·sgn(s) ──▶ LPF ──▶ ê_αβ
i_αβ ──┘                          (式见1.3)                    │
                                                               ├──▶ θ̂e = -atan2(êα, êβ)
                                                               └──▶ ω̂e = |ê| / ψf
```

### 1.6 优缺点

| 优点 | 缺点 |
|---|---|
| 对参数误差（R、L 变化）鲁棒性强 | 抖振问题，需滤波与补偿 |
| 实现简单，工程应用成熟 | 低速反电动势小，无法工作 |
| 无需精确磁链观测 | LPF 带来相位滞后，高速时明显 |

---

## 3. PLL（Phase-Locked Loop，锁相环）位置跟踪器

### 2.1 适用场景

- **中高速段**，通常与 SMO / 扩展反电动势观测器 / 磁链观测器**配合使用**：观测器输出含噪声的反电动势或磁链矢量，PLL 负责"锁住"其相位，输出平滑、无滞后的连续角度和转速。
- 也可以单独用于基于反电动势的过零检测（如方波控制六步换相）。

### 2.2 核心原理

PLL 是一个**闭环相位跟踪器**：将"真实角度 $\theta_e$"与"估计角度 $\hat\theta_e$"的误差信号送入 PI 调节器，PI 输出作为角速度估计 $\hat\omega_e$，再积分得到 $\hat\theta_e$，构成一个二阶跟踪环。

给定反电动势矢量 $\hat e_{\alpha\beta}$，其相位误差可由叉积构造：

$$
\varepsilon = -\hat e_\alpha \cos\hat\theta_e - \hat e_\beta \sin\hat\theta_e
$$

（等价于把 $\hat e_{\alpha\beta}$ 旋转 $-\hat\theta_e$，取 q 轴分量。）

当 $\hat\theta_e \to \theta_e$ 时：

$$
\varepsilon = |e| \sin(\theta_e - \hat\theta_e) \approx |e|\,(\theta_e - \hat\theta_e)
$$

误差信号近似与角度差成正比，送入 PI 后：

$$
\hat\omega_e = \mathrm{PI}(\varepsilon), \qquad
\hat\theta_e = \int \hat\omega_e\, dt
$$

稳态时误差被 PI 积分清零，$\hat\theta_e$ 精确锁定 $\theta_e$。

### 2.3 闭环传函与参数整定

PLL 线性化后是**二阶系统**，其闭环传函（$\theta_e \to \hat\theta_e$）：

$$
\frac{\hat\theta_e(s)}{\theta_e(s)} = \frac{k_p s + k_i}{s^2 + k_p s + k_i}
$$

（设反电动势幅值归一化为 1）。对照标准二阶系统 $s^2 + 2\zeta\omega_n s + \omega_n^2$：

$$
k_i = \omega_n^2, \qquad k_p = 2\zeta\omega_n
$$

典型取 $\zeta = 0.707$（阻尼最优），$\omega_n$ 取电流环带宽的 1/5 ~ 1/10（如 100~200 Hz 的 PLL 带宽）：

$$
k_p = 2 \times 0.707 \times \omega_n = 1.414\,\omega_n, \qquad k_i = \omega_n^2
$$

> 注意：若误差信号中包含反电动势幅值 $|e|$（未归一化），实际增益需乘 $1/|e|$ 或做归一化处理，否则低速（$|e|$ 小）时环路增益下降、带宽变小。

### 2.4 与 SMO 的组合结构（工程标准做法）

```
ê_αβ（含噪声+相位滞后）
   │
   ▼
  PLL：ε = -êα·cosθ̂ - êβ·sinθ̂ ──▶ PI ──▶ ω̂e ──∫──▶ θ̂e
        （叉积相位误差）                              │
                                                     └──▶ 反馈回坐标变换
```

优点：
- PLL 本质是低通跟踪环，**天然滤波**，替代 SMO 末级的 LPF + 相位补偿；
- 输出连续光滑的 $\hat\theta_e$、$\hat\omega_e$，可直接供速度环使用；
- 无角度"跳变"，切换（如电流环 → 无感运行）更平滑。

### 2.5 实现要点

1. 误差信号 $\varepsilon$ 归一化：除以 $|\hat e|$ 或直接构造归一化矢量的叉积，保证带宽不随转速变化。
2. PI 输出限幅：限制 $\hat\omega_e$ 最大/最小电角速度。
3. 角度积分用**2π 取模**，避免角度溢出。
4. 带宽与噪声权衡：带宽高 → 跟踪快但噪声大；带宽低 → 平滑但滞后大。

---

## 4. HFI（High-Frequency Injection，高频注入）

### 3.1 适用场景

- **零速/低速**（含零速带载、堵转、正反转切换），这是 SMO/PLL 无法工作的区间。
- 仅适用于**凸极电机**（内置式 IPMSM，$L_d \ne L_q$）；表贴式 SPMSM 需利用磁饱和引起的凸极效应（如 d 轴饱和注入法），实现难度更高。

### 3.2 核心原理

在低速时反电动势 ≈ 0，无法从模型中获得位置，因此**主动向电机注入高频信号**，利用转子凸极性（d/q 轴电感不等）产生与转子位置相关的电流响应，再解调出位置。

高频电压与电流关系（忽略电阻和反电动势，仅考虑高频阻抗）：

$$
\underbrace{\begin{bmatrix} v_{dh} \\ v_{qh} \end{bmatrix}}_{\text{高频分量}} =
\begin{bmatrix} Z_d & 0 \\ 0 & Z_q \end{bmatrix}
\begin{bmatrix} i_{dh} \\ i_{qh} \end{bmatrix},
\qquad Z_d = j\omega_h L_d,\quad Z_q = j\omega_h L_q
$$

变换到 $\alpha\beta$ 坐标系：

$$
\begin{bmatrix} i_{\alpha h} \\ i_{\beta h} \end{bmatrix} =
\mathbf{Y}(\theta_e)
\begin{bmatrix} v_{\alpha h} \\ v_{\beta h} \end{bmatrix}
$$

导纳矩阵 $\mathbf{Y}(\theta_e)$ 中同时含有 $\sin 2\theta_e$、$\cos 2\theta_e$ 项——**位置信息藏在高频电流的幅值包络里**：

$$
i_{\alpha\beta h} = \frac{v_h}{2}\left[
\frac{Y_d + Y_q}{2}\text{（与位置无关）}
+ \underbrace{\frac{Y_d - Y_q}{2} \begin{bmatrix} \cos 2\theta_e & \sin 2\theta_e \\ \sin 2\theta_e & -\cos 2\theta_e \end{bmatrix}}_{\text{含位置信息}} 
\right]
$$

解调策略：用与注入频率同步的参考信号（$\sin\omega_h t$）对高频电流**混频（相乘）**，再经低通滤波，得到含 $2\theta_e$（或直接含 $\theta_e$，取决于注入方式）的包络信号，最后用 PLL（同上）或反正切提取角度。

### 3.3 主流实现方式

#### 3.3.1 旋转高频电压注入（旋转注入）

- 在 $\alpha\beta$ 静止坐标注入**旋转电压矢量**：

$$
v_{\alpha\beta h} = V_h \cdot e^{j\omega_h t}
$$

- 高频电流响应中包含正序分量（与位置无关）和**负序分量（幅值正比于 $L_d-L_q$，相位含 $2\theta_e$）**：

$$
i_{\alpha\beta h} = i_{pos}\,e^{j\omega_h t} + i_{neg}\,e^{j(2\theta_e - \omega_h t)}
$$

- 提取负序分量 → 同步解调 → PLL 锁 $2\theta_e$。

#### 3.3.2 脉振高频电压注入（脉振注入）

- 在**估计 d 轴**注入脉振正弦电压：

$$
v_{dh} = V_h \cos\omega_h t \qquad (\text{施加于} \ \hat d \ \text{轴})
$$

- 当估计轴与真实轴存在角度误差 $\tilde\theta = \theta_e - \hat\theta_e$ 时，**q 轴（估计系）高频电流响应与 $\sin 2\tilde\theta$ 成正比**：

$$
i_{\hat q h} \propto \frac{L_d - L_q}{2 L_d L_q} V_h \sin(2\tilde\theta)
$$

- 用 $\cos\omega_h t$ 混频 + LPF 得到误差信号 $\varepsilon \propto \sin 2\tilde\theta \approx 2\tilde\theta$，送入 PLL 即可收敛到 $\tilde\theta=0$。

#### 3.3.3 方波/脉冲高频注入

- 在估计 d 轴交替注入**高频方波电压**（±$V_h$，频率常取开关频率的 1/2，如 5~10 kHz）。
- 检测电流在相邻注入周期内的**差值/变化率**，可免去混频解调，直接得到误差信号，动态响应更快，且无注入信号带来的电流纹波谐波。

### 3.4 信号处理链路（脉振注入示例）

```
v_dh = Vh·cos(ωh·t) 注入估计d轴
        │
        ▼
电流环采样 i_αβ ──▶ 带通/带阻滤波(ωh) 提取高频电流 i_qh(估计q轴)
        │
        ▼
混频:  i_qh × cos(ωh·t) ──▶ LPF ──▶ ε ∝ sin2(θe-θ̂) ≈ 2Δθ
        │
        ▼
PLL/观测器 ──▶ ω̂e, θ̂e ──▶ 反馈调整注入轴方向（收敛）
```

### 3.5 实现要点（工程关键）

1. **滤波器设计**：
   - 带通（BPF）提取高频电流，带阻（Notch）滤除注入分量对电流环的干扰；
   - 滤波器引入群延时，必须**同路径一致补偿**，否则解调相位错误 → 收敛到错误角度。
2. **注入频率选择**：低于电流环开关频率（通常取 0.5~2 kHz，方波注入可到 5~10 kHz），避开电流环带宽和机械谐振。
3. **注入幅值**：够大以保证信噪比，够小以限制转矩脉动、噪声和损耗（通常 5%~15% 额定电压）。
4. **采样同步**：电流采样需与注入信号同步（如方波注入在注入脉冲中点采样），消除纹波干扰。
5. **PWM 占空比限制**：高频分量会占用 PWM 调制裕量，重载时可能饱和，需做限幅处理。
6. **与中高速过渡**：低速（HFI）与中高速（SMO+PLL）双观测器之间需做**平滑切换/加权过渡**（如按转速线性加权或状态保持切换），避免角度跳变。

---

## 5. 三种方法总结对比

| 项目 | SMO 滑模观测器 | PLL 锁相环 | HFI 高频注入 |
|---|---|---|---|
| 适用速度 | 中高速（>5~10% 额定） | 中高速（跟踪用） | 零速/低速 |
| 依赖信号 | 反电动势（模型） | 反电动势/磁链/误差包络 | 凸极效应（$L_d\ne L_q$） |
| 位置信息来源 | $\hat e_{\alpha\beta}$ 相位 | 相位误差的 PI 闭环 | 高频电流响应包络 |
| 输出角度 | $\hat\theta_e$（需滤波补偿） | 连续平滑 $\hat\theta_e$、$\hat\omega_e$ | 经 PLL 输出连续角度 |
| 参数敏感度 | 对 R、L 鲁棒，依赖 $\psi_f$ | 低（带宽内） | 依赖 $\Delta L = L_d - L_q$ |
| 主要缺点 | 抖振、相位滞后、低速失效 | 需要先有相位误差信号源 | 注入噪声/损耗、仅凸极电机 |
| 计算量 | 小 | 小 | 中（滤波+解调） |
| 典型组合 | **低速：HFI → 中高速：SMO+PLL**（双观测器切换） | | |

## 6. 工程中三者的典型配合架构

```
               ┌─────────────────────────────────────────┐
               │             转子位置/速度估计            │
               │                                         │
  低速区 ──▶  HFI 高频注入 ──▶ θ̂hf, ω̂hf ──┐              │
                                        ├── 加权/切换 ──▶ θ̂e, ω̂e ──▶ FOC 坐标变换
  中高速区 ─▶ SMO 滑模观测器 ──▶ êαβ ──▶ PLL ──▶ θ̂sm, ω̂sm ─┘              │
               │                                         │
               └─────────────────────────────────────────┘
```

- **启动策略**：零速/低速用 HFI（甚至开环强拖），达到切换转速后切换至 SMO+PLL，切换前确保两个观测器角度一致（例如 SMO 在低速时已用 HFI 角度预热）。
- 在 ST MCSDK 中对应：`HFI`（高/低频注入）模块 + `SMO` 模块 + 内置 PLL 式角度跟踪器；DengFOC 等开源方案中常见 SMO + PLL 组合、双采样等简化做法。

---

## 7. 关键公式速查表

| 环节 | 公式 |
|---|---|
| 反电动势（感应定律） | $e_a = -\dfrac{d\psi}{dt},\ \ \psi = \psi_f\cos\theta_e,\ \ e_a = -\psi_f\omega_e\sin\theta_e$ |
| αβ 反电动势 | $e_\alpha = -\psi_f\omega_e\sin\theta_e,\ \ e_\beta = \psi_f\omega_e\cos\theta_e$ |
| αβ 电感矩阵（凸极） | $\mathbf{L}_{\alpha\beta} = \begin{bmatrix} L_0 + L_1\cos 2\theta_e & L_1\sin 2\theta_e \\ L_1\sin 2\theta_e & L_0 - L_1\cos 2\theta_e \end{bmatrix},\ \ L_0=\frac{L_d+L_q}{2},\ L_1=\frac{L_d-L_q}{2}$ |
| SMO 电流观测 | $\dfrac{d\hat i}{dt} = -\dfrac{R_s}{L_s}\hat i + \dfrac{1}{L_s}\left(v - k\,\mathrm{sgn}(\hat i - i)\right)$ |
| SMO 收敛条件 | $k > |e_{\alpha\beta}|_{\max}$ |
| 位置反解 | $\hat\theta_e = -\arctan2(\hat e_\alpha,\ \hat e_\beta)$ |
| 转速反解 | $\hat\omega_e = \dfrac{\sqrt{\hat e_\alpha^2 + \hat e_\beta^2}}{\psi_f}$ |
| PLL 误差信号 | $\varepsilon = -\hat e_\alpha\cos\hat\theta_e - \hat e_\beta\sin\hat\theta_e \approx \lvert e\rvert(\theta_e - \hat\theta_e)$ |
| PLL 参数 | $k_i = \omega_n^2,\ \ k_p = 2\zeta\omega_n,\ \ \zeta\approx0.707$ |
| 旋转注入负序电流 | $i_{neg} = \dfrac{V_h}{2\omega_h}\dfrac{L_d - L_q}{L_d L_q} e^{j(2\theta_e - \omega_h t)}$ |
| 脉振注入误差信号 | $\varepsilon \propto \dfrac{L_d - L_q}{2L_dL_q}V_h\sin 2(\theta_e - \hat\theta_e)$ |

---

## 8. 参考资料

- ST MCSDK 文档：`UM1052`（FOC SDK）、`AN4076`（无感 FOC SMO 实现）
- TI 应用笔记：`SPRABQ0`（无感 FOC 概述）、`SPRABB8`（InstaSPIN-FOC）
- 专著：《永磁同步电机无传感器控制技术》（张猛等）、《Modern Electric Vehicle Technology》
