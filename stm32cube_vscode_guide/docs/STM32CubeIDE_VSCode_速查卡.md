# STM32CubeIDE for VS Code 速查卡（离线一页纸）

> 配套主手册：[`STM32CubeIDE_VSCode_完全使用手册.md`](STM32CubeIDE_VSCode_完全使用手册.md) · 实例工程：`../example/STM32G4_FOC_SpeedLoop/`（**从零构建**，步骤实录见手册第 10 章）

## 1. 打开实例工程（5 步跑通）

1. 打开工程目录：`example/STM32G4_FOC_SpeedLoop`（不是仓库根目录）。
2. 确认左侧出现 **STM32Cube** 扩展侧栏；若提示配置 CMake 项目选“是”。
3. `Ctrl+Shift+P` → `CMake: Select Configure Preset` → **Debug**。
4. 点击底部 **生成**（或 `Ctrl+Shift+P` → `CMake: Build`）。
5. 成功标志：Debug 输出末尾 `RAM: 3240 B (9.89%) / FLASH: 53100 B (40.51%)`（Release `FLASH: 29892 B (22.81%)`）；状态栏 `clangd: idle`。

命令行等价构建（PowerShell）：

```powershell
$ext = "$env:USERPROFILE\.vscode\extensions"
$env:PATH = "$ext\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64;" +
            "$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64;" + $env:PATH
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
cube-cmake --preset Debug; cube-cmake --build --preset Debug
```

## 2. 日常操作速查

| 目的 | 操作 |
|---|---|
| 选配置预设 | `Ctrl+Shift+P` → `CMake: Select Configure Preset` → Debug/Release |
| 构建 | 底部 **生成** / `CMake: Build` / `F7` |
| 清理重建 | `CMake: Delete Cache and Reconfigure` 或删 `build/` |
| 打开输出面板 | `Ctrl+Shift+U`，通道选 `CMake/生成` |
| 打开终端 | `` Ctrl+` `` |
| 启动调试 | 连接 ST-Link 与目标板 → `F5`（选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`） |
| 断点/单步 | `F9` 断点 · `F10` 单步跳过 · `F11` 单步进入 · `Shift+F5` 停止 |
| 转到定义/引用 | `F12` / `Alt+F12` / `Shift+F12` |
| 看悬停文档 | 光标放符号上 `Ctrl+K Ctrl+I` |
| 重启 clangd | `Ctrl+Shift+P` → `STM32Cube clangd: Restart` |
| 打开 STM32Cube 侧栏 | 点击活动栏 STM32Cube（芯片/蝴蝶）图标 |
| 启动 CubeMX | 侧栏 → 启动 STM32CubeMX（经典版） |
| 重新识别工程 | `STM32Cube CMake: Setup projects` |
| 打开导览 | `STM32Cube: 打开导览` |

## 3. 关键路径（本机）

| 内容 | 路径 |
|---|---|
| VS Code | `D:\Program Files\Microsoft VS Code\Code.exe`（`code` 未在 PATH） |
| ST 扩展 | `%USERPROFILE%\.vscode\extensions\stmicroelectronics.stm32-vscode-extension-3.12.0` |
| `cube.exe` | `%USERPROFILE%\.vscode\extensions\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64\cube.exe` |
| `cube-cmake.exe` | `%USERPROFILE%\.vscode\extensions\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64\cube-cmake.exe` |
| 工具 Bundles | `%LOCALAPPDATA%\stm32cube\bundles` |
| DFP Packs | `%LOCALAPPDATA%\stm32cube\packs` |
| 固件仓库 | `%USERPROFILE%\STM32Cube\Repository\STM32Cube_FW_G4_V1.6.3` |
| CubeMX 6.18.1 | `D:\Program Files\STMicroelectronics\STM32Cube\STM32CubeMX\STM32CubeMX.exe` |
| 构建产物 | `example/STM32G4_FOC_SpeedLoop/build/Debug/STM32G4_FOC_SpeedLoop.elf` |
| 原理图 PNG/PDF | `docs/images/hardware_schematic.png` · `docs/reference/STM32G4开发板原理图.pdf` |

## 4. 离线设置与验证

用户 `settings.json`：

```json
{
  "stm32cube-ide-core.LocalOnly": true,
  "stm32cube-ide-core.synchronizePdscRepositoriesOnStartup": false,
  "stm32cube-ide-core.networkInterfaceAutoDetection": false
}
```

验证：`& $cube --list` 能列出 cmake / ninja / gnu-tools / st-arm-clangd / stlink-gdbserver / programmer；`tools/verify_example.ps1` 可一键验证。

## 5. 必须记住的代码安全规则

- **生成文件只改 `USER CODE BEGIN ... END` 内**（`Core/Src`、`Core/Inc`）。
- 自己的算法/模块放 **`User/Inc`**（header-only）或 `User/Src`（.c 加到根 `CMakeLists.txt`）。
- **不要手改** `cmake/stm32cubemx/CMakeLists.txt`（CubeMX 每次覆盖）；根 `CMakeLists.txt` 只首次生成，可自由改。
- 改完外设用 CubeMX 重新生成后：删 `build/` → 重新配置/构建 → 重启 clangd。
- 实例工程为从零新建（`STM32G4_FOC_SpeedLoop.ioc`，CubeMX 6.18.1 / FW_G4 V1.6.3，无 `Middlewares/`）；只有打开旧 `.ioc` 时才会遇到迁移弹窗：**Continue** 保持旧版兼容 / **Migrate** 升级 V1.6.3（二选一）。

## 6. 关键设置 / clangd

工程 `.vscode/settings.json` 核心：

```json
{
  "cmake.cmakePath": "cube-cmake",
  "cmake.preferredGenerators": ["Ninja"],
  "stm32cube-ide-clangd.path": "cube",
  "stm32cube-ide-clangd.arguments": [
    "starm-clangd",
    "--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-gcc*",
    "--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-g++*"
  ]
}
```

- `.clangd` → `CompilationDatabase: build/Debug`（切换到 Release 开发时需同步改）。
- 红色波浪线但 Build 通过：先确认 `build/Debug/compile_commands.json` 存在 → `CMake: Delete Cache and Reconfigure` → 构建 → 重启 clangd。

## 7. 实例工程关键参数

| 项目 | 值 |
|---|---|
| MCU / 时钟 | STM32G431CBU6 · HSE 24 MHz → SYSCLK 160 MHz（PLLM /3, PLLN ×40, PLLR /2）· Flash 4 WS |
| PWM / FOC | TIM1 中心对齐 ARR=7999 PSC=0 RCR=1 死区 120 → **10 kHz**；CCR4=7998 触发 ADC 注入 |
| 电流采样 | OPAMP1→PA2/ADC1_IN3（A，JDR1）、OPAMP2→PA6/ADC2_IN3（B，JDR1）、OPAMP3→PB1/ADC1_IN12（C，JDR2）；系数 `0.02197265625 A/LSB` |
| 母线电压 | PA0/ADC2_IN1；分压比 26；`Vbus = raw × 3.3/4096 × 26` |
| Hall | PB8/PB7/PB6 → TIM4 Hall 模式，3.2 MHz；220° 相位补偿；α=0.3 LPF；2 对极 |
| 电流环 PI | Kp=0.26，Ki=35.0，Ts=0.1 ms（10 kHz），限幅 ±12.47 V；Id*=0，Iq*=iq_ref |
| 速度环 PI | Kp=0.003389，Ki=0.00144，Ts=1 ms（1 kHz），限幅 ±3 A；`g_speed_ref=1000 rpm` |
| 状态机 | IDLE → OFFSET_CALIB（1600 点 @10 kHz ≈ 160 ms）→ CHARGE_BOOT（10 ms）→ RUN；STOP 400 ms → IDLE；故障立即封波 |
| 启动按键 | PC13（Button3）上升沿翻转 `g_motor_on_off` |
| 保护 | COMP1（PB1 与 DAC3≈2.4 V 比较）→ TIM1_BRK 硬件封波 |
| 串口 | USART3 PB10/PB11，921600-8N1，`fputc` 重定向 |
| CAN | FDCAN1 PA11/PA12，**500 kbps** Classic，预留 |
| 调试镜像变量 | `g_dbg_v_bus/ia/ib/ic/theta/speed/id/iq/iq_ref/cl_state`（`volatile` 全局，适合 Live Watch） |

## 8. 故障速查

| 现象 | 先做什么 |
|---|---|
| “无法获取生成目录” | 选预设：`CMake: Select Configure Preset` → Debug |
| 缺 Bundle / 离线报网络错 | 开 `LocalOnly=true`；检查 `%LOCALAPPDATA%\stm32cube\bundles`；`cube --list` |
| clangd 报红但能编译 | 重启 clangd；检查 `compile_commands.json` 与 `.clangd` 路径；检查 `--query-driver` |
| `sinf/cosf/fmodf` 未定义 | 根 `CMakeLists.txt` 把 `m` 放在 `stm32cubemx` 之后 |
| ST-Link 连不上目标 | 查 SWDIO/PA13、SWCLK/PA14、GND、3V3、NRST；降频；`connect-under-reset` |
| Flash 下载失败 | CubeProgrammer 查读保护/擦除；检查供电；降低 SWD 频率 |
| Live Watch 不更新 | 目标运行中、Debug 构建、变量加 `volatile`、采样率 |
| 调试停 HardFault | 展开 STM32Cube 故障状态寄存器；看 Call Stack/反汇编；检查栈 `.su` |
| 串口乱码 | 确认 921600-8N1、TX/RX 交叉、共地、端口未被占用 |
| CubeMX 弹固件版本迁移 | Continue 保持旧版兼容 / Migrate 升级 V1.6.3 |

## 9. 上电调试顺序（电机）

1. 限流电源 + 不接电机/空载 → 测 3.3 V、+12 V 驱动电源。
2. ST-Link 接 SWD → F5 → 打开 Live Watch。
3. 不按启动键：`g_dbg_cl_state=0`，PWM 关闭。
4. 按 Button3：状态 1→2→3；检查 `g_currsense.*_offset`（约 2048）、`g_dbg_v_bus`、Hall 角度手转变化。
5. 空载闭环：RUN 后观察 `g_dbg_speed ≈ 1000 rpm`、`g_dbg_iq_ref` 在 ±3 A 内；异常立即停止/断电。
6. 过流/不转/反转：查 COMP1 阈值、电流零点、相序、Hall 相位补偿 220°、按钮/中断。
7. 低速异常：TIM4 16 位溢出下限约 244 rpm（2 对极）；参考转速建议 ≥1000 rpm。

## 10. 修改代码后的完整流程（编译 → 可执行文件 → 烧录 → 验证）

> 详细版见主手册 **7.8 节**；工程内清单见 `example/STM32G4_FOC_SpeedLoop/README.md` 第 6 章。

1. **修改代码**：`User/Inc/*.h` 或 `main.c`/`stm32g4xx_it.c` 的 USER CODE 区；外设改动在 CubeMX 改 `.ioc` 后重新生成。
2. **编译**：VS Code 选 `Debug`/`Release` 预设 → 生成（`F7`）；或运行 `tools/verify_example.ps1` 离线检查，成功输出 `ALL CHECKS PASSED`，产物为 `build/<Preset>/STM32G4_FOC_SpeedLoop.elf`。
3. **生成 HEX/BIN（可选，脱机烧录用）**：
   ```powershell
   $gcc = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin"
   & "$gcc\arm-none-eabi-objcopy.exe" -O ihex   build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.hex
   & "$gcc\arm-none-eabi-objcopy.exe" -O binary build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.bin
   ```
   `.bin` 烧录必须指定起始地址 `0x08000000`；`.elf`/`.hex` 自带地址可直接烧录。
4. **烧录**：
   - **F5（推荐）**：ST-Link 接 SWD → 选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)` → `F5`，自动 `preBuild` 构建 → 烧录 ELF → 停在 `main` → 再按 `F5` 运行。
   - **CubeProgrammer CLI（Release）**：
     ```powershell
     $prog = "$env:LOCALAPPDATA\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe"
     & $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst
     ```
   - **GUI**：ST-LINK + SWD → Connect → 选择 ELF/HEX（BIN 填 `0x08000000`）→ Verify + Run after programming → Start Programming。
5. **验证**：先限流电源、空载/不接电机；Live Watch 看 `g_dbg_cl_state` 0→1→2→3、`g_currsense.*_offset≈2048`、`g_dbg_v_bus`、Hall 手转角度；按 Button3 启动后 `g_dbg_speed≈1000 rpm`、`g_dbg_iq_ref` 在 ±3 A 内；再按停止 400 ms 回 IDLE。异常立即停止/断电并查主手册 9.7 节。
6. **提交**：确认 `tools/verify_example.ps1` 通过，`git status` 不包含 `build/`，提交源码与配置；发布固件从 `build/Release/` 归档。

## 11. 可选方案：DAPLink（CMSIS-DAP）+ OpenOCD（Windows）

> 详细说明/配置/故障排查见主手册 **7.9 节**；工程内见 `example/STM32G4_FOC_SpeedLoop/README.md` 6.6 节。

- **DAPLink 是什么**：Arm 开源的调试/烧录固件项目（Apache-2.0，CMSIS-DAP v1 HID / v2 WinUSB + 部分固件支持 MSC 拖拽与 CDC 串口），不是单一硬件；板卡原理图/PCB 是否开源看具体厂商。
- **可行性**：Windows + DAPLink（CMSIS-DAP）+ OpenOCD **可行**（SWD 烧录/调试 STM32G431）；需 OpenOCD 0.12+，且本机 ST 扩展 OpenOCD Debug Adapter 不自带 `openocd` 二进制。
- **接线**：`SWDIO→PA13`、`SWCLK→PA14`、`GND→GND`、`VTref/3V3→目标 3.3 V`、`NRST→NRST`（可选）；勿接 5 V 到 MCU。
- **配置**（工程根目录 `stm32_st_board.cfg`）：

  ```tcl
  source [find interface/cmsis-dap.cfg]
  transport select swd
  source [find target/stm32g4x.cfg]
  adapter speed 1000
  # reset_config srst_only srst_nogate connect_assert_srst
  ```

- **烧录**：
  ```powershell
  openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.elf verify reset exit"
  # BIN 需地址：... .bin 0x08000000 verify reset exit
  ```
- **GDB 调试**：终端 1 `openocd -f stm32_st_board.cfg`；终端 2 `arm-none-eabi-gdb.exe build\Debug\STM32G4_FOC_SpeedLoop.elf` → `target extended-remote localhost:3333` → `monitor reset halt` → `load` → `monitor reset init` → `break main` → `continue`。
- **VS Code**：添加配置 `STM32Cube: STM32 Launch OpenOCD GDB Server`，`serverExe` 指向 PATH 中 `openocd` 或绝对路径；根目录已有 `stm32_st_board.cfg` 会直接使用。
- **限制**：Live Watch/ST 专属功能可能不可用（用断点/Watch/串口/DAC/示波器）；读保护/选项字节操作优先用 STM32CubeProgrammer；本机未连接 DAPLink 实测。
