# STM32G4_FOC_SpeedLoop（从零构建的 STM32CubeIDE for VS Code 实例工程）

本工程是配套手册
[`../../docs/STM32CubeIDE_VSCode_完全使用手册.md`](../../docs/STM32CubeIDE_VSCode_完全使用手册.md)
第 10 章“从零构建实例工程：图文步骤实录”的最终产物：

- **不是从旧工程迁移/复制**：工程骨架由 **STM32CubeMX 6.18.1** 从空 MCU 工程（`STM32G431CBUx / UFQFPN48`）新建、逐项配置外设后生成全新 CMake 工程；
- 新 `.ioc` 文件为 `STM32G4_FOC_SpeedLoop.ioc`（`MxCube.Version=6.18.1`、`MxDb.Version=DB.6.0.181`、`STM32Cube FW_G4 V1.6.3`）；
- 9 个纯 C FOC 算法模块、`main.c` / `stm32g4xx_it.c` 的 USER CODE 应用代码、VS Code 调试/索引配置均在 **VS Code + STM32Cube 官方扩展环境** 中从零编写；
- 旧工程 `E:\stm32_src\STM32G4_FOC_SpeedLoop_2` 仅作为硬件外设参数与 FOC 参数（PI、220° 相位补偿、2 对极等）的参考规格，未复制任何其工程文件；
- 未启用 `X-CUBE-ALGOBUILD`，因此没有 `Middlewares/`，FOC 数学函数仅依赖 GCC `libm`（根 `CMakeLists.txt` 链接 `m`）。
- **工程中每个目录/文件的作用见第 2 章**（主手册完整版见 9.2 节）。

## 1. 硬件对照（原理图 V1.0）

- **MCU**
  - MCU 引脚：STM32G431CBU6 (UFQFPN48)
  - 外设配置：HSE 24 MHz → PLL → SYSCLK 160 MHz
- **三相 PWM 上桥**
  - MCU 引脚：PA8/PA9/PA10
  - 外设配置：TIM1_CH1/2/3，中心对齐，10 kHz，互补输出
- **三相 PWM 下桥**
  - MCU 引脚：PB13/PB14/PB15
  - 外设配置：TIM1_CH1N/2N/3N，死区 120，BRK 来自 COMP1
- **A 相电流**
  - MCU 引脚：PA1/PA3 → OPAMP1 → PA2 → ADC1_IN3
  - 外设配置：注入组 rank1（JDR1）
- **B 相电流**
  - MCU 引脚：PA7/PA5 → OPAMP2 → PA6 → ADC2_IN3
  - 外设配置：注入组 rank1（JDR1）
- **C 相电流**
  - MCU 引脚：PB0/PB2 → OPAMP3 → PB1 → ADC1_IN12
  - 外设配置：注入组 rank2（JDR2）
- **母线电压**
  - MCU 引脚：PA0 → ADC2_IN1
  - 外设配置：规则组（软件触发），分压比 26
- **过流保护**
  - MCU 引脚：PB1 → COMP1_INP，DAC3 阈值
  - 外设配置：COMP1 输出至 TIM1 BRK
- **Hall 传感器**
  - MCU 引脚：PB8/PB7/PB6 → TIM4_CH1/2/3
  - 外设配置：Hall 接口（异或输入 + 边沿捕获），TIM4 3.2 MHz
- **启停按键**
  - MCU 引脚：PC13 (Button3)
  - 外设配置：EXTI13 上升沿中断
- **其他按键**
  - MCU 引脚：PC10/PC11 (Button1/2)
  - 外设配置：EXTI10/11
- **LED**
  - MCU 引脚：PC6 (LED1)、PC4 (LED2)
  - 外设配置：GPIO 输出（低电平点亮）
- **串口调试**
  - MCU 引脚：PB10/PB11 (USART3 TX/RX)
  - 外设配置：921600-8N1 + DMA1_Channel1 TX
- **CAN**
  - MCU 引脚：PA11/PA12
  - 外设配置：FDCAN1 500 kbps Classic（经 L9616 收发器），预留
- **调试口**
  - MCU 引脚：PA13/PA14
  - 外设配置：SWDIO/SWCLK

## 2. 工程目录与文件作用

> 完整图文说明见主手册 **9.2 节“工程目录与文件作用（当前工程）”**。工程构建产物 `build/` 自动生成且被 `.gitignore` 忽略。

### 2.1 目录总览

```text
STM32G4_FOC_SpeedLoop/
├─ STM32G4_FOC_SpeedLoop.ioc     # CubeMX 工程配置（外设/时钟/NVIC/工程管理）
├─ .mxproject                    # CubeMX 内部工程索引/缓存
├─ CMakeLists.txt                # 用户可维护的 CMake 顶层入口
├─ CMakePresets.json             # Debug/Release 预设（Ninja + GCC 工具链）
├─ startup_stm32g431xx.s         # GCC 启动文件与中断向量表
├─ STM32G431xx_FLASH.ld          # GCC 链接脚本（128 KB Flash / 32 KB RAM）
├─ .clangd                       # clangd 编译数据库路径配置
├─ .gitignore                    # 忽略 build/、mx.scratch/ 等本地产物
├─ README.md                     # 本文件
├─ Core/                         # CubeMX 生成的芯片初始化与外设胶水层
│  ├─ Inc/                       # 外设句柄/初始化声明、HAL 配置、中断声明
│  └─ Src/                       # 外设初始化、main.c 应用、中断服务、系统/系统调用
├─ User/                         # 用户维护区（CubeMX 不会覆盖）
│  ├─ Inc/                       # 9 个纯 C FOC 算法模块（header-only）
│  └─ README.md                  # 模块依赖与扩展说明
├─ Drivers/                      # ST 官方 CMSIS + STM32G4 HAL/LL 库
│  ├─ CMSIS/
│  └─ STM32G4xx_HAL_Driver/
├─ cmake/                        # 工具链文件与 CubeMX 生成的源文件清单
│  ├─ gcc-arm-none-eabi.cmake    # 当前实际使用的 GCC 工具链文件
│  ├─ starm-clang.cmake          # STARM clang 可选工具链文件
│  └─ stm32cubemx/
│     └─ CMakeLists.txt          # CubeMX 生成，每次重新生成会覆盖
├─ .vscode/                      # VS Code 共享工程配置（CMake/clangd/ST-Link 调试）
└─ .settings/                    # STM32Cube 扩展工程元数据与 Bundle 版本锁定
```

### 2.2 根目录文件

- **`STM32G4_FOC_SpeedLoop.ioc`**
  - 作用：CubeMX 6.18.1 工程配置：MCU、引脚、RCC/SYS/时钟、TIM/ADC/OPAMP/COMP/DAC/USART/FDCAN、NVIC、Project Manager（CMake/GCC/FW_G4 V1.6.3）
  - 维护方式：CubeMX 修改后重新生成；不要手改
- **`.mxproject`**
  - 作用：CubeMX 内部索引/缓存（生成文件列表、头文件路径、工具链/包信息）
  - 维护方式：CubeMX 自动维护
- **`CMakeLists.txt`**
  - 作用：顶层 CMake 入口：工程名、C11、ASM/C、`add_subdirectory(cmake/stm32cubemx)`、`User/Inc` 头文件路径、链接 `stm32cubemx` + `m`
  - 维护方式：用户可维护的 CMake 入口（新增 `User/Src/*.c` 在此加 `target_sources`）
- **`CMakePresets.json`**
  - 作用：配置/构建预设：隐藏 `default` 使用 Ninja、`build/${presetName}`、`cmake/gcc-arm-none-eabi.cmake`；提供 `Debug` / `Release`
  - 维护方式：一般不改；CMake Tools 与 `cube-cmake --preset` 读取
- **`startup_stm32g431xx.s`**
  - 作用：GCC 启动文件：`_estack`、向量表、`Reset_Handler`（`SystemInit` → `__libc_init_array` → `main`）与弱异常入口
  - 维护方式：CubeMX 生成；不要手改
- **`STM32G431xx_FLASH.ld`**
  - 作用：GCC 链接脚本：FLASH 128 KB @`0x08000000`、RAM 32 KB @`0x20000000`，`.isr_vector/.text/.rodata/.data/.bss`、堆 0x200、栈 0x400
  - 维护方式：CubeMX 生成；不要手改
- **`.clangd`**
  - 作用：`CompileFlags.CompilationDatabase: build/Debug`，clangd 从 Debug 的 `compile_commands.json` 读取编译参数
  - 维护方式：用户配置
- **`.gitignore`**
  - 作用：忽略 `build`、`mx.scratch`、`*.launch`，保留 `.settings`/`.vscode`
  - 维护方式：用户维护
- **`README.md`**
  - 作用：本工程说明：来源边界、硬件对照、目录与文件作用、控制架构、构建/调试、修改约定、验证记录
  - 维护方式：用户维护

### 2.3 `Core/Inc/`（外设声明与 HAL 配置）

- **`main.h`**：包含 `stm32g4xx_hal.h`；定义 `Button1/2/3_Pin`（PC10/PC11/PC13）、`LED1/2_Pin`（PC6/PC4）及端口/EXTI 宏；声明 `Error_Handler()`
- **`adc.h`**：声明 `hadc1`、`hadc2` 与 `MX_ADC1_Init()` / `MX_ADC2_Init()`
- **`comp.h`**：声明 `hcomp1` 与 `MX_COMP1_Init()`
- **`dac.h`**：声明 `hdac1`、`hdac3` 与 `MX_DAC1_Init()` / `MX_DAC3_Init()`
- **`dma.h`**：声明 `MX_DMA_Init()`（DMA/DMAMUX 时钟与中断）
- **`fdcan.h`**：声明 `hfdcan1` 与 `MX_FDCAN1_Init()`
- **`gpio.h`**：声明 `MX_GPIO_Init()`
- **`opamp.h`**：声明 `hopamp1/2/3` 与 `MX_OPAMP1/2/3_Init()`
- **`stm32g4xx_hal_conf.h`**：HAL 模块启用宏、`HSE_VALUE=24000000UL`、`TICK_INT_PRIORITY=15UL`、`USE_RTOS=0` 等配置
- **`stm32g4xx_it.h`**：Cortex-M 异常与外设 `*_IRQHandler()` 原型声明
- **`tim.h`**：声明 `htim1`、`htim4` 与 `MX_TIM1_Init()` / `MX_TIM4_Init()`
- **`usart.h`**：声明 `huart3` 与 `MX_USART3_UART_Init()`

### 2.4 `Core/Src/`（初始化、应用、中断与系统文件）

- **`main.c`**
  - 作用：`HAL_Init()`、`SystemClock_Config()`、14 个 `MX_*_Init()`；USER CODE 区实现 FOC 参数、模块实例、外设启动、`foc_high_freq_task()`、`medium_freq_task()`、ADC 注入完成/TIM4 捕获/EXTI 回调、`fputc()`；主循环为空闲 `while(1)`
  - 用户代码：**是**（应用核心）
- **`adc.c`**
  - 作用：ADC1 注入 rank1/rank2（PA2/IN3、PB1/IN12）与规则通道（PB12/IN11）、ADC2 注入（PA6/IN3）与规则通道（PA0/IN1）；MspInit 配置 ADC12 时钟源 SYSCLK、模拟 GPIO、`ADC1_2_IRQn` 优先级 0
  - 用户代码：否
- **`comp.c`**
  - 作用：COMP1：正输入 PB1/IO2、负输入 DAC3_CH1、上升沿中断；MspInit 配置 PB1 模拟与 `COMP1_2_3_IRQn` 优先级 0
  - 用户代码：否
- **`dac.c`**
  - 作用：DAC1（PA4 外部调试输出）与 DAC3（内部供 COMP1 阈值）初始化；MspInit 使能时钟与 PA4 模拟引脚
  - 用户代码：否
- **`dma.c`**
  - 作用：使能 DMAMUX1/DMA1 时钟，配置 `DMA1_Channel1_IRQn` 优先级 0
  - 用户代码：否
- **`fdcan.c`**
  - 作用：FDCAN1 Classic 500 kbps（Prescaler 20、Seg1 10、Seg2 5、SJW 1）、PA11/PA12 AF9、PCLK1 时钟源、`FDCAN1_IT0_IRQn` 优先级 2；当前只初始化
  - 用户代码：否
- **`gpio.c`**
  - 作用：GPIOC/A/B/F 时钟；PC4/PC6 推挽 LED（默认低）；PC13/PC10/PC11 上升沿 EXTI 无上下拉；`EXTI15_10_IRQn` 优先级 3
  - 用户代码：否
- **`opamp.c`**
  - 作用：OPAMP1/2/3 独立模式、正常速度、工厂修调，配置三相电流采样模拟引脚与时钟
  - 用户代码：否
- **`stm32g4xx_hal_msp.c`**
  - 作用：全局 `HAL_MspInit()`：使能 SYSCFG/PWR 时钟，关闭 UCPD 死电池引脚上拉
  - 用户代码：否
- **`stm32g4xx_it.c`**
  - 作用：异常入口与各外设 IRQHandler；`SysTick_Handler()` 调用 `HAL_IncTick()` + `medium_freq_task()`；包含 ADC1_2、TIM1/TIM4、EXTI15_10、COMP1_2_3 等处理器
  - 用户代码：**是**（仅在 USER CODE 增加 1 kHz 任务声明与调用）
- **`syscalls.c`**
  - 作用：newlib/Picolibc 最小系统调用桩（`_write/_read/_close/_fstat/_isatty/_lseek/...`），提供弱 `__io_putchar/__io_getchar`；`printf` 由 `main.c` 的 `fputc()` 输出到 USART3
  - 用户代码：否
- **`sysmem.c`**
  - 作用：`_sbrk()` 堆分配，范围 `_end` 到 `_estack - _Min_Stack_Size` 并检查溢出；当前未用动态分配
  - 用户代码：否
- **`system_stm32g4xx.c`**
  - 作用：CMSIS `SystemInit()`（向量表、开启 FPU CP10/11）、`SystemCoreClockUpdate()`、`SystemCoreClock=160 MHz`
  - 用户代码：否
- **`tim.c`**
  - 作用：TIM1：中心对齐、PSC=0、ARR=7999、重复计数 1、CH1-3 PWM1 互补、CH4 PWM2 CCR4=7998 经 OC4REF 触发 ADC、死区 120、BRK=COMP1、NVIC 优先级 0/1；TIM4：PSC=49（3.2 MHz）、ARR=65535、Hall 接口、IC1 滤波 15、PB6/7/8 AF2、`TIM4_IRQn` 优先级 1
  - 用户代码：否
- **`usart.c`**
  - 作用：USART3 921600-8N1、PB10/PB11 AF7、PCLK1 时钟源、DMA1_Channel1 TX（`hdma_usart3_tx`）、`USART3_IRQn` 优先级 2
  - 用户代码：否

### 2.5 `User/`（用户维护的 FOC 算法模块）

`User/` 不会被 CubeMX 重新生成覆盖。当前 `User/Inc/` 下 9 个 header-only 纯 C 模块（`static inline`，仅 `motor_driver.h` 依赖 HAL `tim.h`）；`User/Src/` 当前不存在，新增 `.c` 时创建并在根 `CMakeLists.txt` 的 `target_sources` 添加。

- **`User/Inc/math_utils.h`**
  - 作用 / 主要 API：数学工具：`wrap_2pi/wrap_pi/fsign/fclamp/saturate_with_deadzone/rising_edge_detect/lowpass_lpf` 与 `FOC_PI/FOC_2PI/FOC_RAD2DEG/FOC_DEG2RAD`
  - 依赖：`<math.h>`、`<stdint.h>`
- **`User/Inc/pi_controller.h`**
  - 作用 / 主要 API：通用离散 PI `pi_ctrl_t`：`pi_ctrl_init/reset/set_limit/step/step_ts`，条件积分抗饱和
  - 依赖：`math_utils.h`
- **`User/Inc/foc_transforms.h`**
  - 作用 / 主要 API：`clark_transform`、`park_transform`、`inv_park_transform(_ptr)` 及 `ab_vec_t/dq_vec_t/abc_vec_t`
  - 依赖：`<math.h>`
- **`User/Inc/svpwm.h`**
  - 作用 / 主要 API：共模注入 SVPWM：`svpwm_gen_t`、`svpwm_init`、`svpwm_generate`（`v_bus<1 V` 输出 50%，比较值限幅 0..8000）
  - 依赖：`math_utils.h`
- **`User/Inc/hall_sensor.h`**
  - 作用 / 主要 API：Hall 位置/速度估算：扇区表 `0x05/04/06/02/03/01` + 220° 补偿、测速 LPF α=0.3、`theta_add` 角度外推；`hall_sensor_init/update/interpolate` 等
  - 依赖：`math_utils.h`
- **`User/Inc/current_sense.h`**
  - 作用 / 主要 API：`current_sensor_t`、10 点辅助校准 `current_sensor_calibrate`（主流程未用）、`current_sensor_convert`、`vbus_convert`、`current_sensor_reset/is_calibrated`
  - 依赖：`<stdint.h>`
- **`User/Inc/motor_driver.h`**
  - 作用 / 主要 API：TIM1 PWM 封装：`motor_pwm_start/stop/lowside_on/set_duty/set_safe`
  - 依赖：`tim.h` / HAL
- **`User/Inc/speed_loop.h`**
  - 作用 / 主要 API：1 kHz 转速环 `speed_loop_t`：Kp=0.003389、Ki=0.00144、±3 A、Ts=1 ms；`speed_loop_init/run/run_ts/reset/get_iq_ref`
  - 依赖：`pi_controller.h`
- **`User/Inc/current_loop.h`**
  - 作用 / 主要 API：10 kHz 电流环 + 7 状态状态机：`current_loop_init/calib_sample/state_machine/run/get_pwm/get_calib/get_state/get_fault/state_name`；PI Kp=0.26、Ki=35.0、±12.47 V、Ts=0.1 ms，1600 点校准
  - 依赖：`foc_transforms.h`、`pi_controller.h`、`svpwm.h`、`math_utils.h`
- **`User/README.md`**
  - 作用 / 主要 API：模块目录说明、依赖图、新增 `.c` 与 CMake 修改约定
  - 依赖：—

### 2.6 `Drivers/`（ST 官方 CMSIS + HAL/LL 库）

全部由 CubeMX 从 STM32Cube FW_G4 V1.6.3 复制，**不要手改**；实际参与编译清单见 `cmake/stm32cubemx/CMakeLists.txt`。

- **`Drivers/CMSIS/Include/`**：ARM CMSIS 内核头：`core_cm4.h`、`cmsis_compiler.h`、`cmsis_gcc.h`、`cmsis_version.h`、`mpu_armv7.h`；其余 `core_cm0/1/3/7/23/33/35p`、`core_sc000/300`、`core_armv8*` 为随包附带的其他内核兼容头，当前工程只使用 Cortex-M4 相关头
- **`Drivers/CMSIS/Device/ST/STM32G4xx/Include/`**：`stm32g431xx.h`（寄存器/中断号/`__FPU_PRESENT=1`）、`stm32g4xx.h`、`system_stm32g4xx.h`；`LICENSE.txt` 许可文件
- **`Drivers/STM32G4xx_HAL_Driver/Inc/`**：HAL 公共头及启用模块头（下列省略公共前缀 `stm32g4xx_`，完整文件均带该前缀）：`hal.h`、`hal_def.h`、`hal_adc(_ex).h`、`hal_comp.h`、`hal_cortex.h`、`hal_dac(_ex).h`、`hal_dma(_ex).h`、`hal_exti.h`、`hal_fdcan.h`、`hal_flash(_ex).h`、`hal_flash_ramfunc.h`、`hal_gpio(_ex).h`、`hal_opamp(_ex).h`、`hal_pwr(_ex).h`、`hal_rcc(_ex).h`、`hal_tim(_ex).h`、`hal_uart(_ex).h`；`stm32g4xx_ll_*.h` 为随包附带 LL 低层头（当前仅 `ll_adc` 相关参与编译）；`Legacy/stm32_hal_legacy.h` 为旧宏兼容头
- **`Drivers/STM32G4xx_HAL_Driver/Src/`**：HAL/LL 实现（下列省略公共前缀 `stm32g4xx_`，实际文件名均带该前缀）：系统/时钟/电源（`hal.c`、`hal_cortex.c`、`hal_pwr(_ex).c`、`hal_flash(_ex).c`、`hal_flash_ramfunc.c`、`hal_rcc(_ex).c`）、GPIO/EXTI/DMA（`hal_gpio.c`、`hal_exti.c`、`hal_dma(_ex).c`）、定时器（`hal_tim(_ex).c`）、ADC（`hal_adc(_ex).c`、`ll_adc.c`）、OPAMP/COMP/DAC（`hal_opamp(_ex).c`、`hal_comp.c`、`hal_dac(_ex).c`）、串口/FDCAN（`hal_uart(_ex).c`、`hal_fdcan.c`）；`LICENSE.txt` 许可文件

### 2.7 `cmake/`、`.vscode/`、`.settings/` 与构建输出

- **`cmake/gcc-arm-none-eabi.cmake`**：当前 GCC 工具链文件：`arm-none-eabi-gcc/g++/objcopy/size`、`-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard`、Debug `-O0 -g3`、Release `-Os -g0`、链接脚本、`--specs=nano.specs`、`--gc-sections`、`-Map`、`--print-memory-usage`、链接 `m`
- **`cmake/starm-clang.cmake`**：CubeMX 生成的 STARM clang 可选工具链文件（默认 Picolibc、Debug `-Og`、Release `-Oz`、相同链接脚本）；当前预设未启用
- **`cmake/stm32cubemx/CMakeLists.txt`**：CubeMX 生成源文件清单：宏 `USE_HAL_DRIVER`/`STM32G431xx`（Debug 加 `DEBUG`）、`Core/Src` 应用源、启动文件、HAL 源文件、头文件路径、`stm32cubemx` 与 `STM32_Drivers` 目标、`m` 库；**重新生成会覆盖，禁止手改**
- **`.vscode/settings.json`**：CMake 使用 `cube-cmake`、Ninja；clangd 使用 `cube starm-clangd` 与 GCC `--query-driver` 路径
- **`.vscode/launch.json`**：ST-Link GDB 调试配置：预构建、停在 `main`、自动取 ELF、Live Watch 4 Hz
- **`.vscode/extensions.json`**：推荐扩展：ST 官方扩展、C/C++、CMake Tools、Serial Monitor、Memory Inspector
- **`.vscode/c_cpp_properties.json`**：C/C++ 扩展回退配置：`compileCommands` 指向 `build/Debug/compile_commands.json`
- **`.settings/ide.store.json`**：STM32Cube 扩展工程元数据：CubeMX 来源、`STM32G431CBU6`、Cortex-M4、GCC
- **`.settings/bundles.store.json`**：锁定 Bundles：`cmake 4.0.1+st.3`、`ninja 1.13.1+st.1`、`gnu-tools-for-stm32 14.3.1+st.2`、`st-arm-clangd 19.1.2+st.3`、`programmer 2.23.0`、`stlink-gdbserver 7.14.0+st.2`
- **`.settings/bundles-lock.store.json`**：Bundles Manager 生成的跨平台精确版本锁定文件，保证离线可复现
- **`build/`（自动生成，不入库）**：`build/Debug/`、`build/Release/`：`CMakeCache.txt`、`build.ninja`、`compile_commands.json`、对象文件 `.obj`、`.su`、`STM32G4_FOC_SpeedLoop.elf`、`.map`；可删除后重新配置构建
- **`mx.scratch/`（自动生成，不入库）**：CubeMX 重新生成时产生的临时工作目录，已忽略

### 2.8 维护归属速查

- **CubeMX 生成**
  - 范围：`.ioc`、`.mxproject`、`Core/`、`Drivers/`、`cmake/stm32cubemx/CMakeLists.txt`、启动/链接文件、`CMakePresets.json`、`cmake/*.cmake`
  - 规则：外设/引脚/时钟只在 CubeMX 改 `.ioc` 后重新生成；生成文件只在 USER CODE 区写代码
- **用户维护**
  - 范围：`User/`、`main.c`/`stm32g4xx_it.c` 的 USER CODE 区、根 `CMakeLists.txt` 用户新增项、`.vscode/`、`.settings/`、`.clangd`、`.gitignore`、`README.md`
  - 规则：可直接在 VS Code 修改并提交
- **构建产物**
  - 范围：`build/`、`mx.scratch/`
  - 规则：自动生成、可删除重建，`.gitignore` 已忽略

## 3. 控制架构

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

- **`math_utils.h`**：角度归一化、限幅、符号、超出量、一阶低通
- **`pi_controller.h`**：带抗积分饱和的通用 PI
- **`foc_transforms.h`**：Clarke / Park / 反 Park
- **`svpwm.h`**：共模注入 SVPWM，参数化 PWM 周期
- **`hall_sensor.h`**：Hall 扇区查表、测速 LPF、角度外推
- **`current_sense.h`**：电流零点辅助校准与换算、母线电压换算
- **`motor_driver.h`**：TIM1 三相互补 PWM 启停/占空比封装
- **`speed_loop.h`**：1 kHz 转速环 PI
- **`current_loop.h`**：10 kHz 电流环 + 启停/故障状态机

## 4. 在 VS Code 中打开与构建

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

## 5. 调试与串口

- 连接 ST-Link 到 SWD 接口（SWDIO/PA13、SWCLK/PA14、GND、3V3，建议接 NRST）。
- `F5` 选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`，扩展会先预构建再烧录并停在 `main`。
- 可在 Live Watch 监视 `g_dbg_v_bus`、`g_dbg_ia/ib/ic`、`g_dbg_theta`、`g_dbg_speed`、`g_dbg_iq_ref`、`g_dbg_id/iq`、`g_dbg_cl_state`、`g_curr_loop.state` 等。
- 串口：USART3，921600-8N1（扩展自带 Serial Monitor，或 ST-Link VCP / USB-TTL 对应 COM 口）。

> 当前环境未连接 ST-Link 与电机板：上板调试与电机旋转尚未执行；安全上电顺序见手册第 10.10 节。

## 6. 修改代码后的完整流程：编译 → 生成可执行文件 → 烧录 MCU → 验证

> 完整版见主手册 **7.8 节**。本节给出一页式工程内操作清单。

### 6.1 修改代码（开发）

- 算法/参数：`User/Inc/*.h`（`math_utils.h`、`pi_controller.h`、`foc_transforms.h`、`svpwm.h`、`hall_sensor.h`、`current_sense.h`、`motor_driver.h`、`speed_loop.h`、`current_loop.h`）。
- 应用/回调/任务：`Core/Src/main.c`、`Core/Src/stm32g4xx_it.c` 的 `USER CODE BEGIN/END` 区。
- 外设/引脚/时钟/NVIC：在 CubeMX 中修改 `STM32G4_FOC_SpeedLoop.ioc` 后 `GENERATE CODE`，检查 USER CODE 保留。
- 新增 `.c`：放 `User/Src/`，并在根 `CMakeLists.txt` 的 `target_sources()` 加入。
- 不要改：USER CODE 区外的生成代码、`cmake/stm32cubemx/CMakeLists.txt`、`Drivers/`、启动文件/链接脚本。

### 6.2 编译（得到 Debug/Release ELF）

**VS Code 图形界面：**

1. `Ctrl+Shift+P` → `CMake: Select Configure Preset` → **Debug**（调试/断点/Live Watch）或 **Release**（发布/脱机烧录）。
2. 点击底部 **生成**（或 `CMake: Build` / `F7`）。
3. 确认输出 `0 error(s), 0 warning(s)`；产物在 `build/Debug/` 或 `build/Release/`：
   - `STM32G4_FOC_SpeedLoop.elf`（可执行文件，含地址/符号）
   - `STM32G4_FOC_SpeedLoop.map`（映射，Build Analyzer 用）
   - `compile_commands.json`（Debug，clangd 用）
   - `*.obj`、`*.su`（目标文件与栈用量）
4. 修改了根 `CMakeLists.txt`、新增 `User/Src/*.c` 或重新用 CubeMX 生成后：执行 `CMake: Delete Cache and Reconfigure` 再构建；clangd 报红时执行 `STM32Cube clangd: Restart`。

**命令行编译（PowerShell，需先准备 PATH）：**

```powershell
$ext = "$env:USERPROFILE\.vscode\extensions"
$env:PATH = "$ext\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64;" +
            "$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64;" +
            $env:PATH
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop

cube-cmake --preset Debug
cube-cmake --build --preset Debug

cube-cmake --preset Release
cube-cmake --build --preset Release
```

**一键离线检查（不烧录）：**

```powershell
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide
powershell -ExecutionPolicy Bypass -File tools\verify_example.ps1
```

成功输出 `ALL CHECKS PASSED`（会自动构建 Debug/Release、查符号与 clangd；不依赖 ST-Link）。

| 预设 | 选项 | 用途 |
|---|---|---|
| Debug | `-O0 -g3` | 断点/Live Watch/单步调试；F5 默认构建烧录 |
| Release | `-Os -g0` | 发布/脱机烧录、体积更小；手动独立烧录时使用 |

### 6.3 生成可执行文件（ELF / HEX / BIN）

CMake 构建已生成可直接烧录/调试的 `.elf`。如需 HEX/BIN：

```powershell
$gcc = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin"
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop

# ELF -> Intel HEX（含地址）
& "$gcc\arm-none-eabi-objcopy.exe" -O ihex   build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.hex
# ELF -> BIN（无地址，烧录时必须指定 0x08000000）
& "$gcc\arm-none-eabi-objcopy.exe" -O binary build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.bin

& "$gcc\arm-none-eabi-size.exe" build\Release\STM32G4_FOC_SpeedLoop.elf
Get-ChildItem build\Release\STM32G4_FOC_SpeedLoop.* | Select-Object Name,Length
```

| 文件 | 用途 |
|---|---|
| `.elf` | 默认可执行文件，含地址/符号；F5 调试与 STM32CubeProgrammer 均可直接烧录 |
| `.hex` | Intel HEX，含地址；适合独立烧录器/CubeProgrammer |
| `.bin` | 纯二进制，不含地址；烧录必须指定 Flash 起始地址 `0x08000000` |
| `.map` | 链接映射，不是可执行文件；用于分析占用/符号 |

> `objcopy` 不会替换 ELF；每次重新编译后重新执行转换。`build/` 已被 `.gitignore` 忽略，发布固件请从 `build/Release/` 单独归档。

### 6.4 烧录到 MCU（ST-Link）

**接线与准备：** ST-Link `SWDIO→PA13`、`SWCLK→PA14`、`GND→GND`、`3V3→3V3`（按板卡供电方案）、`NRST→NRST`（建议）；先使用限流电源，首次上电可不接电机；完整安全步骤见主手册 9.7/10.10 节。

**方式 A：VS Code F5（自动编译 + 烧录 + 调试，推荐）**

1. 打开运行与调试视图（`Ctrl+Shift+D`），选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`。
2. 按 `F5`：扩展执行 `preBuild` 构建 → 启动 ST-LINK GDB Server → 烧录当前预设 ELF → 复位停在 `main`。
3. 按 `F5` 继续运行，`Shift+F5` 停止；调试控制台查看下载/校验进度。

**方式 B：STM32CubeProgrammer CLI（独立烧录 Release 推荐）**

```powershell
$prog = "$env:LOCALAPPDATA\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe"
# 若本机 Bundle 版本目录不同，按实际目录修改

& $prog -l
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst
# 或 HEX
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.hex -v -rst
# 或 BIN（必须指定地址）
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.bin 0x08000000 -v -rst
# 连接不稳时尝试 connect under reset / 降频
& $prog -c port=SWD mode=UR freq=1000 -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst
```

**方式 C：STM32CubeProgrammer GUI：** 选择 ST-LINK + SWD → Connect → Erasing & Programming → 选择 `build/Release/STM32G4_FOC_SpeedLoop.elf`（或 HEX；BIN 需填起始地址 `0x08000000`）→ 勾选 Verify/Run after programming → Start Programming。

**不同修改后的动作：**

| 修改内容 | 动作 |
|---|---|
| 只改 `User/Inc/*.h` 或 `main.c`/`it.c` 的 USER CODE | 重新构建 → F5 或 CubeProgrammer 烧录 |
| 新增 `User/Src/*.c` 或改根 `CMakeLists.txt` | `CMake: Delete Cache and Reconfigure` → 构建 → 烧录 |
| 改 `.ioc` 并 CubeMX 重新生成 | 检查 USER CODE 保留 → 删 `build/` → 重新配置构建 → 重启 clangd → 烧录 |
| 改 `.vscode/` / `.clangd` / `.settings/` | 重启 clangd 或 `Developer: Reload Window`；必要时重新构建 |

### 6.5 上板验证清单

| 阶段 | 观察/操作 | 期望结果 |
|---|---|---|
| 复位未启动 | Live Watch `g_dbg_cl_state`；示波器看三相 PWM | `0`（IDLE），PWM 关闭，无异常电流 |
| 采样/母线 | `g_dbg_v_bus`、`g_currsense.*_offset` | Vbus 与万用表一致；零点约 2048 附近 |
| Hall | 轻载/断电手转电机，看 `g_dbg_theta`、`g_dbg_speed` | 角度连续外推，速度随转速变化 |
| 按 Button3 启动 | 观察 `g_dbg_cl_state` | `0 → 1(约 160 ms) → 2(10 ms) → 3(RUN)` |
| RUN 运行 | `g_dbg_speed`、`g_dbg_iq_ref`、`g_dbg_id/iq` | 平稳起转并接近 `g_speed_ref`（默认 1000 rpm）；`iq_ref` 在 ±3 A 内 |
| 再按 Button3 | 观察状态 | 进入 `STOP`，PWM 关闭，约 400 ms 后回 `IDLE` |
| 异常 | 过流/不转/反转/抖动 | 立即按 Button3 或断电；按主手册 9.7 节排查 |

> 独立烧录（CubeProgrammer）后没有 Live Watch；可观察电机实际运行/电流或串口（USART3 921600-8N1）；需要 Live Watch 时按 F5 启动调试（注意 F5 默认会重新构建/烧录 Debug ELF）。当前环境未连接 ST-Link 与电机板，实际烧录与电机旋转待硬件验证。

### 6.6 可选方案：DAPLink（CMSIS-DAP）+ OpenOCD 烧录与调试

> 完整说明、DAPLink 开源属性、VS Code OpenOCD 调试配置与故障排查见主手册 **7.9 节**。当前工程默认使用 ST-Link；没有 ST-Link 时可使用 DAPLink，生成的 ELF/HEX/BIN 通用。

- **DAPLink 不是单一硬件**：它是 Arm 开源的调试/烧录固件（Apache-2.0），提供 CMSIS-DAP（v1 HID / v2 WinUSB）、部分固件支持 MSC 拖拽烧录和 CDC 虚拟串口；具体板卡原理图/PCB 是否开源取决于厂商。
- **可行性**：Windows + DAPLink（CMSIS-DAP）+ OpenOCD **可以**烧录/调试 STM32G431（SWD）：OpenOCD 用 `interface/cmsis-dap.cfg` + `target/stm32g4x.cfg`，Flash 算法由 OpenOCD 提供，不依赖 DAPLink 固件支持 STM32G4 拖拽烧录。需要 OpenOCD 0.12+，并注意探针电平（3.3 V）、驱动（v1 HID 通常免驱，v2 可能需 WinUSB/Zadig）与 ST 扩展 Live Watch 支持有限。
- **接线**：DAPLink `SWDIO→PA13`、`SWCLK→PA14`、`GND→GND`、`VTref/3V3→目标 3.3 V`、可选 `NRST→NRST`；目标板可使用限流电源自供电，禁止把 5 V 接到 MCU。
- **准备 OpenOCD**：安装 OpenOCD 0.12+（xPack Windows 包或复用本机 STM32CubeIDE 自带 OpenOCD，路径按实际版本），确认 `openocd --version` 可用；ST 官方扩展的 OpenOCD Debug Adapter 不自带 OpenOCD 二进制，需自行提供。
- **工程根目录创建 `stm32_st_board.cfg`**：

  ```tcl
  source [find interface/cmsis-dap.cfg]
  transport select swd
  source [find target/stm32g4x.cfg]
  adapter speed 1000
  # reset_config srst_only srst_nogate connect_assert_srst
  # adapter serial <多个探针时填序列号>
  ```

- **命令行烧录/校验**（先完成编译得到 `build/Release/`）：

  ```powershell
  cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
  openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.elf verify reset exit"
  # HEX / BIN 同理：
  # openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.hex verify reset exit"
  # openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.bin 0x08000000 verify reset exit"
  ```

- **GDB 调试**：终端 1 运行 `openocd -f stm32_st_board.cfg` 保持服务；终端 2 用 `arm-none-eabi-gdb.exe build\Debug\STM32G4_FOC_SpeedLoop.elf`，依次执行 `target extended-remote localhost:3333`、`monitor reset halt`、`load`、`monitor reset init`、`break main`、`continue`。
- **VS Code**：添加配置 `STM32Cube: STM32 Launch OpenOCD GDB Server`，`serverExe` 设为 PATH 中的 `openocd` 或绝对路径；因根目录已有 `stm32_st_board.cfg` 会直接使用 DAPLink 配置。Live Watch 可能受限，建议用断点/Variables/Watch、串口或 DAC/示波器验证。当前环境未连接 DAPLink，待硬件实测。

## 7. 修改代码时的约定（防止 CubeMX 重新生成覆盖）

- CubeMX 生成文件（`Core/Src/*.c`、`Core/Inc/*.h`）中，**只把自己的代码写在 `/* USER CODE BEGIN ... */` /
  `/* USER CODE END ... */` 之间**；全部应用逻辑已按此规则放在 `main.c` 和 `stm32g4xx_it.c`。
- 自己的算法模块统一放在 `User/Inc`（或新增 `User/Src` 并在根 `CMakeLists.txt` 的 `target_sources` 中添加）；
  **不要改** `cmake/stm32cubemx/CMakeLists.txt`（CubeMX 会覆盖）。
- 修改外设（引脚/时钟/定时器/ADC/OPAMP 等）请用 CubeMX 打开 `STM32G4_FOC_SpeedLoop.ioc` 修改后重新生成代码，然后删除 `build/` 重新配置构建并重启 clangd。

## 8. 构建验证记录（本机实测）

- Debug：43 个编译单元，**0 警告 0 错误**；RAM **3240 B（9.89%）**，FLASH **53100 B（40.51%）**；ELF 1,552,040 B，MAP 880,123 B
- Release：**0 警告 0 错误**；RAM **3240 B（9.89%）**，FLASH **29892 B（22.81%）**；ELF 77,460 B
- clangd 19.1.2 `--check Core/Src/main.c`：**0 errors**；`compile_commands.json` 42 条
- 详见手册第 10.9 节、图 7 与 `../../docs/images/` 下实际截图。
