# STM32CubeIDE for VS Code 开发与调试指南（含从零构建的完整 FOC 实例工程）

本目录是一套**离线可用**的 VS Code + STM32CubeIDE for Visual Studio Code 官方扩展开发资料，目标：让开发者把注意力放在 STM32 电机控制业务代码上，而不是反复折腾工具链。

## 目录内容

```text
stm32cube_vscode_guide/
├─ README.md                                  # 本文件：总览与快速入口
├─ docs/
│  ├─ STM32CubeIDE_VSCode_完全使用手册.md      # 主手册（Markdown + 图文，离线可读，含第 10 章从零构建实录）
│  ├─ STM32CubeIDE_VSCode_速查卡.md            # 一页纸速查卡
│  ├─ images/                                 # 23 张示意图 + 4 张实际截图 + 4 张 ST 导览图 + 原理图渲染
│  └─ reference/
│     └─ STM32G4开发板原理图.pdf               # 硬件原理图 V1.0
├─ example/
│  └─ STM32G4_FOC_SpeedLoop/                  # 完整实例工程（从零构建，直接作为 VS Code 文件夹打开）
│     ├─ STM32G4_FOC_SpeedLoop.ioc            # CubeMX 6.18.1 从空 MCU 工程新建的配置（FW_G4 V1.6.3）
│     ├─ .mxproject / CMakeLists.txt / CMakePresets.json / .clangd / .gitignore
│     ├─ startup_stm32g431xx.s / STM32G431xx_FLASH.ld  # GCC 启动文件与链接脚本
│     ├─ Core/Inc/                            # 外设句柄/初始化声明、HAL 配置、中断声明
│     ├─ Core/Src/                            # 外设初始化与中断入口；main.c USER CODE 区实现应用与 FOC 任务
│     ├─ User/Inc/                            # 从零编写的 9 个纯 C FOC 算法模块（header-only）
│     ├─ User/README.md                       # 算法模块作用、API 与依赖说明
│     ├─ Drivers/                             # ST 官方 CMSIS + STM32G4 HAL/LL 库（CubeMX 生成）
│     ├─ cmake/                               # GCC/STARM-clang 工具链文件 + CubeMX 源文件清单
│     ├─ .vscode/                             # settings / launch(ST-Link) / extensions / c_cpp_properties
│     ├─ .settings/                           # 工程元数据与 Bundle 版本锁定（离线复现）
│     └─ README.md                            # 工程说明、硬件对照、目录/文件清单与操作
└─ tools/
   ├─ generate_diagrams.py                    # 离线重绘全部示意图（HTML/CSS + Edge 无头，多线程）
   └─ verify_example.ps1                      # 一键验证配置 + Debug/Release 构建 + 符号 + clangd
```

## 快速开始

1. **读手册**：打开 [`docs/STM32CubeIDE_VSCode_完全使用手册.md`](docs/STM32CubeIDE_VSCode_完全使用手册.md)；
   时间紧先看 [`docs/STM32CubeIDE_VSCode_速查卡.md`](docs/STM32CubeIDE_VSCode_速查卡.md)。
2. **从零构建步骤**：手册 **第 10 章“从零构建实例工程：图文步骤实录”**（图 17–23）给出在 CubeMX + VS Code 中新建空 MCU 工程到上板调试的 9 步详细操作。
3. **打开实例工程**：VS Code → `文件 → 打开文件夹` → `example/STM32G4_FOC_SpeedLoop`。工程内每个目录/文件的作用见手册 **9.2 节** 与 [`example/STM32G4_FOC_SpeedLoop/README.md`](example/STM32G4_FOC_SpeedLoop/README.md) 第 2 章。
4. **选预设并构建**：`Ctrl+Shift+P` → `CMake: Select Configure Preset` → `Debug` → 点击 **生成**（或运行 `tools/verify_example.ps1`）。
5. **修改代码后的完整流程**：按主手册 **7.8 节“修改代码后的完整流程：编译 → 生成可执行文件 → 烧录 MCU → 验证”** 执行（也见工程 README 第 6 章与速查卡第 10 节）：编译得到 `build/<Preset>/STM32G4_FOC_SpeedLoop.elf` → 可选 `objcopy` 生成 `.hex/.bin` → F5 或 STM32CubeProgrammer 烧录 → Live Watch/上板验证。
6. **连接硬件后调试**：按手册第 7、9.7、10.10 节连接 ST-Link，`F5` 启动 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`，按安全上电顺序验证。**没有 ST-Link 时**可使用 DAPLink（CMSIS-DAP）+ OpenOCD（Windows 可行，需自行准备 OpenOCD 与配置），详见主手册 **7.9 节**、工程 README 6.6 节与速查卡第 11 节。

## 实例工程是从零构建的（非迁移）

- **新工程从空 MCU 工程生成**：由 STM32CubeMX 6.18.1 新建 `STM32G431CBUx / UFQFPN48` 空工程 → 逐项配置 RCC/SYS/Clock、TIM1、TIM4、ADC1/ADC2、OPAMP1-3、COMP1、DAC1/DAC3、USART3+DMA、FDCAN1、GPIO/NVIC → `Project Manager` 选择 CMake/GCC/FW_G4 V1.6.3 → `GENERATE CODE`。
- **新 `.ioc` 元数据**：`STM32G4_FOC_SpeedLoop.ioc`，`MxCube.Version=6.18.1`、`MxDb.Version=DB.6.0.181`、`FirmwarePackage=STM32Cube FW_G4 V1.6.3`。
- **VS Code 中从零编写**：`User/Inc/` 下 9 个 header-only FOC 模块、`main.c`/`stm32g4xx_it.c` 的 USER CODE 应用逻辑、`CMakeLists.txt` 用户配置、`.vscode/`、`.settings/`、`.clangd` 全部新建；未启用 `X-CUBE-ALGOBUILD`，无 `Middlewares/`。
- **旧工程角色**：`E:\stm32_src\STM32G4_FOC_SpeedLoop_2`（实际只有 CubeMX 外设骨架和空 `main`）仅作为硬件引脚/外设参数与旧 FOC 规格（PI、220°、2 对极等）的参考，**没有复制其 `.ioc`、`Core/`、`Drivers/`、`cmake/` 或应用文件**。

## 已验证与未验证范围

| 项目 | 状态 |
|---|---|
| 环境：VS Code 1.151.1 + STM32CubeIDE for VS Code 3.12.0 + CubeMX 6.18.1（FW_G4 V1.6.3）+ Bundles（CMake 4.0.1+st.3 / Ninja 1.13.1 / GCC 14.3.1 / clangd 19.1.2） | ✅ 本机确认 |
| CubeMX 6.18.1 从空 MCU 工程生成新工程骨架 | ✅ 完成（新 `.ioc`、`Core/`、`Drivers/`、`cmake/` 全部新生成） |
| 实例工程 CMake 配置、Debug/Release 编译链接（0 警告）、ELF/MAP 生成 | ✅ 通过（Debug：RAM 3240 B / 9.89%，FLASH 53100 B / 40.51%；Release：RAM 3240 B / 9.89%，FLASH 29892 B / 22.81%） |
| clangd 索引与 `--check`（0 errors，42 条编译命令）、VS Code 识别项目/CMake 预设/内联提示 | ✅ 通过 |
| ST-Link 在线调试、Live Watch 实际数据、电机上板旋转 | ⏳ **未验证**：当前环境未连接 ST-Link 与电机控制板；操作步骤见手册第 7、9.7、10.10 节 |
| DAPLink（CMSIS-DAP）+ OpenOCD 烧录/调试 | ⏳ **未验证（可选方案）**：当前环境未连接 DAPLink 探针；配置与命令见手册 **7.9 节**、工程 README 6.6 节、速查卡第 11 节 |

## 重新生成示意图（可选）

```powershell
python tools\generate_diagrams.py
```

需要本机安装 Microsoft Edge（使用无头模式渲染 HTML/CSS 到 PNG），无需联网；脚本用线程池并行生成 23 张图到 `docs/images/fig01.png … fig23.png`。

## 参考

- 主手册第 12.4 节列出了 ST 官方在线文档、UM3512、UM1718、CMake/Ninja/clangd/VS Code 文档链接（离线阅读本目录不需要访问）。
