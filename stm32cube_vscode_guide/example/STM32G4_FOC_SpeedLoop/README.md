# STM32G4_FOC_SpeedLoop（从零构建的 STM32CubeIDE for VS Code 实例工程）

本工程是配套手册
[`../../docs/STM32CubeIDE_VSCode_完全使用手册.md`](../../docs/STM32CubeIDE_VSCode_完全使用手册.md)
第 10 章“从零构建实例工程：图文步骤实录”的最终产物：

- **不是从旧工程迁移/复制**：工程骨架由 **STM32CubeMX 6.18.1** 从空 MCU 工程（`STM32G431CBUx / UFQFPN48`）新建、逐项配置外设后生成全新 CMake 工程；
- 新 `.ioc` 文件为 `STM32G4_FOC_SpeedLoop.ioc`（`MxCube.Version=6.18.1`、`MxDb.Version=DB.6.0.181`、`STM32Cube FW_G4 V1.6.3`）；
- 9 个纯 C FOC 算法模块、`main.c` / `stm32g4xx_it.c` 的 USER CODE 应用代码、VS Code 调试/索引配置均在 **VS Code + STM32Cube 官方扩展环境** 中从零编写；
- 旧工程 `E:\stm32_src\STM32G4_FOC_SpeedLoop_2` 仅作为硬件外设参数与 FOC 参数（PI、220° 相位补偿、2 对极等）的参考规格，未复制任何其工程文件；
- 未启用 `X-CUBE-ALGOBUILD`，因此没有 `Middlewares/`，FOC 数学函数仅依赖 GCC `libm`（根 `CMakeLists.txt` 链接 `m`）。

## 1. 硬件对照（原理图 V1.0）

| 功能 | MCU 引脚 | 外设配置 |
|---|---|---|
| MCU | STM32G431CBU6 (UFQFPN48) | HSE 24 MHz → PLL → SYSCLK 160 MHz |
| 三相 PWM 上桥 | PA8/PA9/PA10 | TIM1_CH1/2/3，中心对齐，10 kHz，互补输出 |
| 三相 PWM 下桥 | PB13/PB14/PB15 | TIM1_CH1N/2N/3N，死区 120，BRK 来自 COMP1 |
| A 相电流 | PA1/PA3 → OPAMP1 → PA2 → ADC1_IN3 | 注入组 rank1（JDR1） |
| B 相电流 | PA7/PA5 → OPAMP2 → PA6 → ADC2_IN3 | 注入组 rank1（JDR1） |
| C 相电流 | PB0/PB2 → OPAMP3 → PB1 → ADC1_IN12 | 注入组 rank2（JDR2） |
| 母线电压 | PA0 → ADC2_IN1 | 规则组（软件触发），分压比 26 |
| 过流保护 | PB1 → COMP1_INP，DAC3 阈值 | COMP1 输出至 TIM1 BRK |
| Hall 传感器 | PB8/PB7/PB6 → TIM4_CH1/2/3 | Hall 接口（异或输入 + 边沿捕获），TIM4 3.2 MHz |
| 启停按键 | PC13 (Button3) | EXTI13 上升沿中断 |
| 其他按键 | PC10/PC11 (Button1/2) | EXTI10/11 |
| LED | PC6 (LED1)、PC4 (LED2) | GPIO 输出（低电平点亮） |
| 串口调试 | PB10/PB11 (USART3 TX/RX) | 921600-8N1 + DMA1_Channel1 TX |
| CAN | PA11/PA12 | FDCAN1 500 kbps Classic（经 L9616 收发器），预留 |
| 调试口 | PA13/PA14 | SWDIO/SWCLK |

## 2. 控制架构

- **10 kHz 电流环**（`ADC1_2_IRQn` → `HAL_ADCEx_InjectedConvCpltCallback` → `foc_high_freq_task`）
  - Hall 角度外推 → 采样 Ia/Ib/Ic 与 Vbus → Clark/Park → Id/Iq PI → 反 Park → SVPWM → TIM1 CCR
- **1 kHz 中频任务**（`SysTick_Handler` → `medium_freq_task`）
  - 状态机 `IDLE → OFFSET_CALIB(1600 样本 @10 kHz ≈160 ms) → CHARGE_BOOT(10 ms) → RUN`
  - `RUN` 中执行转速环 PI（Kp=0.003389，Ki=0.00144，Iq 限幅 ±3 A），输出 `g_speed_loop.iq_ref`
  - `STOP` 等待 400 ms 后回 `IDLE`；故障立即关断 PWM
- **Hall 捕获**（`TIM4_IRQHandler` → `HAL_TIM_IC_CaptureCallback`）
  - 6 扇区绝对角度（220° 相位补偿）+ 速度一阶低通（α=0.3）+ 角度增量外推
- **启动/停止**：按 Button3 (PC13) 翻转 `g_motor_on_off`，由状态机接管 PWM。

所有算法模块位于 `User/Inc/`（header-only `static inline`，纯 C，无 HAL 依赖的核心）：

| 文件 | 职责 |
|---|---|
| `math_utils.h` | 角度归一化、限幅、符号、超出量、一阶低通 |
| `pi_controller.h` | 带抗积分饱和的通用 PI |
| `foc_transforms.h` | Clarke / Park / 反 Park |
| `svpwm.h` | 共模注入 SVPWM，参数化 PWM 周期 |
| `hall_sensor.h` | Hall 扇区查表、测速 LPF、角度外推 |
| `current_sense.h` | 电流零点辅助校准与换算、母线电压换算 |
| `motor_driver.h` | TIM1 三相互补 PWM 启停/占空比封装 |
| `speed_loop.h` | 1 kHz 转速环 PI |
| `current_loop.h` | 10 kHz 电流环 + 启停/故障状态机 |

## 3. 在 VS Code 中打开与构建

1. 用 VS Code 打开本目录 `example/STM32G4_FOC_SpeedLoop`（不是仓库根目录）。
2. 首次打开若提示发现 STM32Cube CMake 项目，选择“是/配置”，由扩展自动完成项目设置。
3. `Ctrl+Shift+P` → `CMake: Select Configure Preset` → **Debug**（若直接构建提示“无法获取生成目录”，就是尚未选择预设）。
4. 点击底部 **生成**（或 `CMake: Build`）。产物：`build/Debug/STM32G4_FOC_SpeedLoop.elf`、`.map`、`compile_commands.json`。

离线命令行等价构建（使用扩展自带 `cube-cmake` 与 Bundles）：

```powershell
$ext = "$env:USERPROFILE\.vscode\extensions"
$env:PATH = "$ext\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64;$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64;$env:PATH"
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
cube-cmake --preset Debug
cube-cmake --build --preset Debug
```

或直接在仓库的 `stm32cube_vscode_guide` 目录运行 `powershell -ExecutionPolicy Bypass -File tools\verify_example.ps1` 一键复验（Debug/Release + 符号 + clangd）。

## 4. 调试与串口

- 连接 ST-Link 到 SWD 接口（SWDIO/PA13、SWCLK/PA14、GND、3V3，建议接 NRST）。
- `F5` 选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`，扩展会先预构建再烧录并停在 `main`。
- 可在 Live Watch 监视 `g_dbg_v_bus`、`g_dbg_ia/ib/ic`、`g_dbg_theta`、`g_dbg_speed`、`g_dbg_iq_ref`、`g_dbg_id/iq`、`g_dbg_cl_state`、`g_curr_loop.state` 等。
- 串口：USART3，921600-8N1（扩展自带 Serial Monitor，或 ST-Link VCP / USB-TTL 对应 COM 口）。

> 当前环境未连接 ST-Link 与电机板：上板调试与电机旋转尚未执行；安全上电顺序见手册第 10.10 节。

## 5. 修改代码时的约定（防止 CubeMX 重新生成覆盖）

- CubeMX 生成文件（`Core/Src/*.c`、`Core/Inc/*.h`）中，**只把自己的代码写在 `/* USER CODE BEGIN ... */` /
  `/* USER CODE END ... */` 之间**；全部应用逻辑已按此规则放在 `main.c` 和 `stm32g4xx_it.c`。
- 自己的算法模块统一放在 `User/Inc`（或新增 `User/Src` 并在根 `CMakeLists.txt` 的 `target_sources` 中添加）；
  **不要改** `cmake/stm32cubemx/CMakeLists.txt`（CubeMX 会覆盖）。
- 修改外设（引脚/时钟/定时器/ADC/OPAMP 等）请用 CubeMX 打开 `STM32G4_FOC_SpeedLoop.ioc` 修改后重新生成代码，然后删除 `build/` 重新配置构建并重启 clangd。

## 6. 构建验证记录（本机实测）

- Debug：43 个编译单元，**0 警告 0 错误**；RAM **3240 B（9.89%）**，FLASH **53100 B（40.51%）**；ELF 1,552,040 B，MAP 880,123 B
- Release：**0 警告 0 错误**；RAM **3240 B（9.89%）**，FLASH **29892 B（22.81%）**；ELF 77,460 B
- clangd 19.1.2 `--check Core/Src/main.c`：**0 errors**；`compile_commands.json` 42 条
- 详见手册第 10.9 节、图 7 与 `../../docs/images/` 下实际截图。
