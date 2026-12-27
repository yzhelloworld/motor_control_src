# STM32CubeIDE for Visual Studio Code 完全使用手册（离线实战版）

> **适用目标**：使用 **VS Code + ST 官方 STM32CubeIDE for Visual Studio Code 扩展包** 独立完成 STM32 电机控制项目的开发、构建、调试与维护。
> **配套实例**：`example/STM32G4_FOC_SpeedLoop/`（在 VS Code + STM32Cube 官方环境中，**从空 MCU 工程从零构建**的完整 FOC 速度环工程；旧工程仅作硬件参数与算法规格参考，详见第 10 章）。
> **文档版本**：v1.5 · 2026-12-27 · Markdown 离线版（所有图片位于 `docs/images/`，无需联网即可阅读；v1.2 新增 9.2 节“工程目录与文件作用”，v1.3 新增 7.8 节“修改代码后的完整流程：编译 → 生成可执行文件 → 烧录 MCU → 验证”，v1.4 新增 7.9 节“DAPLink（CMSIS-DAP）+ OpenOCD 烧录与调试（Windows 可选方案）”，v1.5 将大表格改为列表/分节以提升阅读观感）。

---

## 0. 开始之前

### 0.1 这份文档解决什么问题

本手册的目标是让你**把注意力放在电机控制业务代码上**，而不是反复折腾工具链。读完并照着实例工程操作后，你将能够：

- 不依赖 Keil MDK / Eclipse，只使用 VS Code + ST 官方扩展完成日常开发；
- 在**离线环境**下配置、构建、索引、调试 STM32CubeMX 生成的 CMake 工程；
- 安全地使用 STM32CubeMX 修改外设并在重新生成代码时不丢失应用代码；
- 用断点、Live Watch、外设寄存器视图、故障分析器、串口监视器定位问题；
- 把旧工程（CubeMX 骨架 / Keil / Eclipse STM32CubeIDE）迁移到当前环境；
- 直接运行或二次开发完整的 FOC 速度环实例工程。

### 0.2 已验证环境与验证边界

本手册及实例工程在以下**实际环境**中验证（版本号来自本机安装，供排查差异时对照）：

- **操作系统**
  - 本机版本 / 位置：Windows 11 x64
  - 说明：路径均按 Windows 示例，命令同样适用于 PowerShell
- **Visual Studio Code**
  - 本机版本 / 位置：1.151.1（`D:\Program Files\Microsoft VS Code\Code.exe`）
  - 说明：安装了中文语言包；`code` 命令未自动加入 PATH
- **STM32CubeIDE for Visual Studio Code**
  - 本机版本 / 位置：**3.12.0**（扩展包）
  - 说明：ST 官方扩展包，含 13 个 ST 子扩展
- **STM32CubeMX**
  - 本机版本 / 位置：**6.18.1**（经典桌面版，安装目录 `D:\Program Files\STMicroelectronics\STM32Cube\STM32CubeMX`）
  - 说明：旧 `.ioc` 打开时会提示固件包版本迁移
- **STM32Cube FW_G4**
  - 本机版本 / 位置：**V1.6.3**（`%USERPROFILE%\STM32Cube\Repository`）
  - 说明：芯片支持包 DFP `STM32G4xx_DFP 1.2.0`
- **离线工具 Bundles**
  - 本机版本 / 位置：CMake **4.0.1+st.3**、Ninja **1.13.1+st.1**、GCC **14.3.1+st.2**、clangd **19.1.2+st.3**、ST-LINK GDB Server **7.14.0+st.2**、STM32CubeProgrammer **2.24.0+st.1**
  - 说明：位于 `%LOCALAPPDATA%\stm32cube\bundles`
- **依赖扩展**
  - 本机版本 / 位置：CMake Tools 1.25.10、C/C++ 1.36.0、Memory Inspector 1.3.1、Serial Monitor 2.0.0
  - 说明：扩展包依赖或同装
- **目标硬件**
  - 本机版本 / 位置：STM32G431CBU6 电机控制板 V1.0（原理图 `docs/reference/STM32G4开发板原理图.pdf`）
  - 说明：代码按 160 MHz、10 kHz FOC、Hall 有感设计
- **实例工程来源**
  - 本机版本 / 位置：**从零新建**：CubeMX 6.18.1 新建空 MCU 工程 → 配置外设 → 生成 CMake 骨架；VS Code 中新建 `User/Inc` 与应用代码
  - 说明：新 `.ioc`：`STM32G4_FOC_SpeedLoop.ioc`，`MxCube.Version=6.18.1`，`STM32Cube FW_G4 V1.6.3`；**不复制旧工程文件**

> **验证边界（重要）**：当前环境**没有连接 ST-Link 调试器，也没有连接电机控制板**。因此本手册与实例工程已完成并验证的是：
> ✅ CubeMX 6.18.1 从零生成工程（FW_G4 V1.6.3，非旧工程迁移）、CMake 配置（Debug / Release 预设）、编译链接（零警告）、ELF/MAP 生成、clangd 索引与内联提示、调试启动配置书写；
> ⏳ **未执行**：实际 ST-Link 在线调试、Live Watch 真实运行数据、电机上电旋转；7.9 节的 **DAPLink（CMSIS-DAP）+ OpenOCD** 方案同样未连接 DAPLink 硬件实测（配置与命令按 OpenOCD 0.12+ 通用语法整理）。
> 第 7 章、第 9.7 节与第 10.10 节给出连接硬件后的完整操作步骤与预期现象，拿到硬件后按步骤执行即可。

### 0.3 配套文件导航

| 文件 / 目录 | 用途 |
|---|---|
| [`example/STM32G4_FOC_SpeedLoop/`](../example/STM32G4_FOC_SpeedLoop/) | 完整实例工程，直接作为 VS Code 文件夹打开 |
| [`docs/STM32CubeIDE_VSCode_速查卡.md`](STM32CubeIDE_VSCode_速查卡.md) | 一页纸速查：命令、快捷键、路径、变量、故障速查 |
| [`docs/images/`](images/) | 全部离线图片（23 张自制示意图、4 张实际截图、4 张 ST 扩展导览截图、原理图渲染图） |
| [`docs/reference/STM32G4开发板原理图.pdf`](reference/STM32G4开发板原理图.pdf) | 原始硬件原理图 V1.0（复制自 `E:\Euler_G4\`） |
| [`tools/generate_diagrams.py`](../tools/generate_diagrams.py) | 离线重新生成全部示意图（HTML/CSS → Edge 无头截图，多线程） |
| [`tools/verify_example.ps1`](../tools/verify_example.ps1) | 一键验证实例工程配置 + Debug/Release 构建 + clangd 检查 |

### 0.4 三条阅读路径

- **完全新手**：按第 1 → 2 → 3 → 4 → 5 → 6 → 7 → 9 章顺序阅读，大约 60–90 分钟可跑通实例工程；**想亲手从零复现实例工程，按第 10 章的 9 个图文步骤操作**。
- **已有旧工程**：重点阅读 [第 3.4 节](#34-旧工程如何迁移) 与 [第 9.1 节](#91-工程来源与从零构建结果)，再按第 4、5 章改造成本环境工程。
- **日常开发**：只看 [速查卡](STM32CubeIDE_VSCode_速查卡.md)，遇到问题查第 11 章 FAQ；**改完代码后如何完整走完“编译 → 生成可执行文件 → 烧录 MCU → 上板验证”见 [7.8 节](#78-修改代码后的完整流程编译--生成可执行文件--烧录-mcu--验证)**；没有 ST-Link 时可看 **7.9 节 DAPLink + OpenOCD 方案**。

### 0.5 让开发环境“简单易上手”的 7 条铁律

1. **一个工程只用一个工具链**：全部走 CubeMX（CMake）+ VS Code 扩展，不在同一目录混用 Keil / Eclipse / PlatformIO 工程文件。
2. **生成代码只写 `USER CODE` 区**：`Core/Src`、`Core/Inc` 中除 `/* USER CODE BEGIN ... */` 到 `/* USER CODE END ... */` 之外的区域一律不改。
3. **自己的算法模块放 `User/`**：例如本工程的 `User/Inc/*.h`，CubeMX 重新生成永远不会碰它。
4. **构建配置只改根 `CMakeLists.txt`**：`cmake/stm32cubemx/CMakeLists.txt` 由 CubeMX 每次重写，不改。
5. **离线工具版本锁定在 `.settings/`**：`bundles.store.json` 锁定工具版本，换电脑/重装后行为一致。
6. **先选 CMake 预设，再点构建**：打开工程后第一件事是 `CMake: Select Configure Preset → Debug`。
7. **先构建，再看 clangd**：clangd 依赖 `compile_commands.json`；构建成功但编辑器报红，99% 是索引问题而非代码错误。

![图 1 工具链全景](images/fig01.png)

*图 1：VS Code + STM32Cube 官方扩展工具链全景（CubeMX 管外设，VS Code 管编辑/构建/调试，Bundles 与 DFP 离线缓存全部工具和芯片数据）。*

![图 2 8 步标准工作流](images/fig02.png)

*图 2：从零到在板运行的 8 步标准工作流与日常迭代闭环。*

---

## 1. 环境安装、确认与离线部署

### 1.1 安装顺序（新电脑 / 重装时照做）

1. **安装 VS Code**（Windows x64），可安装中文语言包 `MS-CEINTL.vscode-language-pack-zh-hans`。
2. **安装 ST 官方扩展包**：扩展视图（`Ctrl+Shift+X`）搜索 `STM32CubeIDE for Visual Studio Code`，发布者 **STMicroelectronics**，安装（本机版本 3.12.0）。依赖扩展会随之安装：
   - ST 子扩展：Core、Project Manager、Build CMake、Bundles Manager、clangd、Debug Core、ST-Link/J-Link/OpenOCD/Generic GDB Server、Registers、Build Analyzer、RTOS；
   - 第三方：Microsoft **CMake Tools**、**Memory Inspector**（Eclipse CDT）、**Serial Monitor**（Eclipse CDT）。
3. **安装 STM32CubeMX**（经典桌面版 6.x，本机 6.18.1）并同意固件包许可。
4. **安装 MCU 固件包**：CubeMX → `Help → Manage embedded software packages` → 安装 `STM32G4` 系列 `V1.6.3`（或打开旧工程时按提示使用已有版本）。本实例从零构建时**未启用** `X-CUBE-ALGOBUILD/CMSIS-DSP`（纯 C FOC 模块只用 `math.h` + GCC `libm`）；需要 FFT/滤波等 DSP 功能时，可在 CubeMX 的 Software Packs 中再勾选 `X-CUBE-ALGOBUILD 1.3.0`。
5. **安装调试探针驱动**：打开 STM32Cube 侧栏（活动栏蝴蝶图标），在 **STM32Cube 资源 → 安装 ST-Link USB 驱动程序** 中安装（需要管理员权限）。J-Link 用户到 SEGGER 官网安装驱动。
6. **首次打开扩展，让 Bundles 下载完成**：VS Code 会通过 Bundles Manager 自动下载缺失的 `cmake`、`ninja`、`gnu-tools-for-stm32`、`st-arm-clangd`、`stlink-gdbserver`、`programmer` 等工具。可在侧栏 **STM32Cube Bundles 管理器 → 系统** 查看状态；离线环境直接拷贝现成 Bundles（见 1.3）。
7. **建议使用专用 VS Code Profile**：ST 官方安装指南（UM3512）建议为 STM32 开发建立独立 Profile，避免与 PlatformIO、Keil Assistant 等扩展冲突。`文件 → 首选项 → 配置文件 → 新建配置文件`，只启用 ST 扩展包及其依赖即可。

### 1.2 快速确认安装是否完整

在 PowerShell 中执行（可使用扩展自带 `cube` 包装器）：

```powershell
$ext = "$env:USERPROFILE\.vscode\extensions"
$cube = "$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64\cube.exe"

# 1) 查看已安装的离线 Bundles
& $cube --list

# 2) 查看版本与关键路径（离线模式相关）
& $cube --version
& $cube --show-settings
```

正常情况下 `cube --list` 至少能看到：

```text
cmake            cmake@4.0.1+st.3
ninja            ninja@1.13.1+st.1
arm-none-eabi-gdb  gnu-gdb-for-stm32@14.3.1+st.2
starm-clangd     st-arm-clangd@19.1.2+st.3
stlink-gdbserver stlink-gdbserver@7.14.0+st.2
programmer       programmer@2.24.0+st.1
...（实际输出以本机为准）
```

同时确认：

- 扩展目录 `%USERPROFILE%\.vscode\extensions` 中存在 `stmicroelectronics.stm32-vscode-extension-3.12.0` 及 `stmicroelectronics.stm32cube-ide-*` 子扩展；
- 离线工具目录 `%LOCALAPPDATA%\stm32cube\bundles` 下存在 `cmake`、`ninja`、`gnu-tools-for-stm32`、`st-arm-clangd` 等子目录；
- 固件包目录 `%USERPROFILE%\STM32Cube\Repository\STM32Cube_FW_G4_V1.6.3` 存在；
- CubeMX 可执行文件 `D:\Program Files\STMicroelectronics\STM32Cube\STM32CubeMX\STM32CubeMX.exe` 存在（版本以日志/关于对话框为准，本机为 6.18.1；Windows“程序和功能”里的 6.1.2 是旧版注册残留信息）。

> **`code` 命令找不到？** 本机 VS Code 安装在 `D:\Program Files\Microsoft VS Code\Code.exe`，未加入 PATH。可直接用完整路径：
> `& 'D:\Program Files\Microsoft VS Code\Code.exe' 'D:\...\example\STM32G4_FOC_SpeedLoop'`
> 或执行命令面板 `Shell Command: Install 'code' command in PATH`。

### 1.3 离线环境部署（断网也能用）

STM32CubeIDE for VS Code 3.x 把工具链拆成了 **Bundles（工具）** 与 **DFP Packs（芯片数据）**，全部落在本地目录，天然适合离线部署。离线机器需要准备：

| 类别 | 源机器位置（本机） | 离线机器放置位置 | 备注 |
|---|---|---|---|
| VS Code 扩展 | `%USERPROFILE%\.vscode\extensions\stmicroelectronics.*` 及依赖扩展 | 同路径，或用 VSIX 离线安装 | 版本必须匹配，尤其 `stm32cube-ide-*` |
| 工具 Bundles | `%LOCALAPPDATA%\stm32cube\bundles` | 同路径（或设置环境变量 `CUBE_BUNDLE_PATH` 指向它） | 含 cmake/ninja/gcc/clangd/gdb/stlink-server/programmer 等 |
| DFP Packs | `%LOCALAPPDATA%\stm32cube\packs` | 同路径（或 `CMSIS_PACK_ROOT`） | 含 `STM32G4xx_DFP` 与 SVD 文件 |
| CubeMX 固件仓库 | `%USERPROFILE%\STM32Cube\Repository\STM32Cube_FW_G4_V1.6.3` | 同路径 | CubeMX 生成代码要用 |
| STM32CubeMX | 安装目录（D 盘或 C 盘任意） | 任意路径，设置 `productSTM32CubeMX.executablePath` | 6.18.1 安装包约 300 MB |
| STM32CubeProgrammer（可选） | `D:\Program Files\STMicroelectronics\STM32Cube\STM32CubeProgrammer` | 可用 Bundle 里的 `programmer 2.24.0` 替代 | 调试烧录已由扩展自动调用 |
| 工程模板 | 本项目 `example/STM32G4_FOC_SpeedLoop`（含 `.settings/` `.vscode/` `.clangd`） | 直接拷贝整个工程 | `.settings/bundles.store.json` 锁定版本 |

**离线模式设置（用户设置 `settings.json`）**：

```json
{
  "stm32cube-ide-core.LocalOnly": true,
  "stm32cube-ide-core.synchronizePdscRepositoriesOnStartup": false,
  "stm32cube-ide-core.networkInterfaceAutoDetection": false,
  "stm32cube-ide-build-cmake.ignoreCubeProjectDiscovery": false
}
```

- `LocalOnly=true`：绕过网络请求，禁用 Bundle/Pack 在线更新（功能不受影响，只要本地已有工具与 Pack）。
- 离线拷贝后先在终端运行 `cube --list` 确认 Bundles 能被识别；打开工程若提示缺 Bundle，进入 **STM32Cube Bundles 管理器 → 工程** 检查并选择本地已安装版本。
- 若使用 `code --install-extension` 离线安装 VSIX：先在联网机器用 `code --list-extensions --show-versions` 记录版本，再在扩展市场下载 VSIX（或打包 `vsix`），离线机器执行 `code --install-extension xxx.vsix`。

![ST 官方导览截图：Bundles 管理器](images/st_official_bundles_manager.png)

*ST 扩展官方导览截图：系统/工程 Bundles 管理器界面（示意）。可按 Name/Version/Status 过滤，查看 Up to date / Update available / Not installed / Installed，并 Install/Update/Remove/Refresh。离线环境请确认状态为 Installed 后再打开工程。*

### 1.4 让扩展找到 STM32CubeMX

正常安装后扩展会自动找到 CubeMX；若点击侧栏 **启动 STM32CubeMX** 无反应或报错，在用户 `settings.json` 中显式指定（本机 1.6.0 扩展的实际键名如下，注意键名里包含 `configuration.`）：

```json
{
  "stm32cube-ide-core.configuration.productSTM32CubeMX.executablePath": "D:\\Program Files\\STMicroelectronics\\STM32Cube\\STM32CubeMX\\STM32CubeMX.exe",
  "stm32cube-ide-core.configuration.productFinder.executablePath": "D:\\Program Files\\STMicroelectronics\\STM32Cube\\STM32CubeMX\\STM32CubeMX.exe"
}
```

> 第二个键 `productFinder` 在旧版本中用于 STMCUFinder，6.18 已内置于 CubeMX，可省略。

---

## 2. 界面导览与扩展核心概念

### 2.1 首次打开一个 STM32Cube 工程

1. `文件 → 打开文件夹`，选择工程根目录（实例工程是 `example/STM32G4_FOC_SpeedLoop`，不要打开仓库根目录）。
2. 若提示“是否信任此文件夹作者”，选择信任（或用命令行 `--disable-workspace-trust` 启动）。
3. 等待右下角扩展初始化（首次可能需要几秒到十几秒加载 Bundles/Pack）。若弹出“发现 STM32Cube CMake 项目，是否配置？”选择 **是**；若没有弹出，在命令面板执行 `STM32Cube CMake: Setup projects`（中文界面可能显示“STM32Cube：设置 STM32Cube 项目”）。
4. 打开左侧活动栏的 **STM32Cube** 图标（蝴蝶/芯片图标），可以看到三个区块（见下图）：
   - **STM32Cube 关键操作**：启动 STM32CubeMX、启动 STM32CubeMX2、创建空项目、导入 STM32Cube 示例、转换 Eclipse STM32CubeIDE 项目、设置 STM32Cube 项目；
   - **STM32Cube 资源**：开始使用（导览）、用户指南、STM32 固件/示例库、ST Community、安装 ST-Link USB 驱动程序等；
   - **STM32Cube Bundles 管理器**：`系统`（系统级工具）与当前工程（项目级 Bundle 列表）。

![实际截图：STM32Cube 侧栏](images/screenshot_stm32cube_sidebar.png)

*实际截图：在 VS Code 中打开实例工程后的 STM32Cube 侧栏（关键操作 / 资源 / Bundles 管理器）。*

> 关于 **“启动 STM32CubeMX” 与 “启动 STM32CubeMX2”**：这是扩展为不同版本 CubeMX 提供的入口。本手册的经典 CMake 工作流使用 **STM32CubeMX 6.18.1**，请点击 **启动 STM32CubeMX**；如果你的安装只显示一个入口，点击对应项即可。

### 2.2 内置导览（Walkthrough）

命令面板执行 `STM32Cube: 打开导览`（或首次安装时自动弹出的欢迎页）可打开 “了解 STM32CubeIDE for Visual Studio Code”，包含 6 步：

1. **探索 STM32CubeIDE for Visual Studio Code**：产品与生态概览；
2. **开始使用 STM32Cube 项目**：创建空项目、启动 CubeMX、转换 Eclipse 项目、导入示例；
3. **在 STM32Cube 项目中使用高级编辑器**：clangd 补全/跳转/重构；
4. **构建 STM32Cube 项目**：CMake Tools 集成、构建分析；
5. **调试 STM32Cube 项目**：ST-Link / J-Link 一键调试；
6. **掌握 STM32Cube 开发环境**：Bundles 管理器。

导览每一步都有可点击的按钮（例如直接打开 CMake Tools、打开 Bundles 管理器），适合离线快速复习。

### 2.3 常用命令面板命令（`Ctrl+Shift+P`）

VS Code 界面语言为中文，但扩展/CMake Tools 的命令标题可能是中英文混合；直接搜索英文关键词也能找到：

- **`CMake: Select Configure Preset` / `CMake: 选择配置预设`**：选择 `Debug` 或 `Release` 配置预设（**打开工程后必须做**）
- **`CMake: Select Build Preset` / `CMake: 选择生成预设`**：选择构建预设（通常随配置预设自动选择）
- **`CMake: Build` / `CMake: 生成`**：配置（如需要）并构建当前目标（对应底部“生成”按钮）
- **`CMake: Clean` / `CMake: 清理`**：清理当前预设的构建产物
- **`CMake: Configure`**：只执行 CMake 配置，不编译
- **`CMake: Delete Cache and Reconfigure`**：删除 CMake 缓存并重新配置（解决大部分缓存/路径问题）
- **`STM32Cube CMake: Setup projects`**：重新识别并设置工作区内的 STM32Cube CMake 项目
- **`STM32Cube clangd: Restart`**：重启 clangd（修改 CMake/include 后索引不更新时用）
- **`STM32Cube clangd: Show AST`**：查看当前文件 AST（高级排查）
- **`打开构建分析` / Build Analyzer**：打开 Build Analyzer 视图
- **`workbench.view.debug`（F5 调试视图）**：打开运行与调试视图

### 2.4 关键设置项（`settings.json`）说明

打开 `文件 → 首选项 → 设置（JSON）` 或工程 `.vscode/settings.json`。与 STM32 开发最相关的设置：

- **`cmake.cmakePath`** = `"cube-cmake"`：让 CMake Tools 通过 ST 的 `cube-cmake` 包装器调用 Bundles 中的 CMake。
- **`cmake.configureArgs`** = `["-DCMAKE_COMMAND=cube-cmake"]`：旧工程模板保留项；新版会提示 “CMAKE_COMMAND 未使用”的无害警告，可删除。
- **`cmake.preferredGenerators`** = `["Ninja"]`：优先使用 Ninja 生成器。
- **`stm32cube-ide-clangd.path`** = `"cube"`：通过 `cube` 包装器启动 clangd。
- **`stm32cube-ide-clangd.arguments`** = `["starm-clangd", "--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-gcc*", ...]`：指定 clangd 并允许其探测 GCC 内置头文件路径。
- **`stm32cube-ide-clangd.enableFormatting`** = `false`（默认）：clangd 格式化默认关闭；需要时可在设置中开启，或使用 C/C++ 扩展的 clang-format。
- **`stm32cube-ide-clangd.enableLinting`** = `false`（默认）：clangd 诊断/静态检查默认关闭，可按需开启。
- **`stm32cube-ide-clangd.fallbackFlags`** = `[]`：索引异常时的兜底编译参数（不推荐长期用）。
- **`C_Cpp.intelliSenseEngine`** = `"disabled"`：关闭 Microsoft IntelliSense，避免与 clangd 冲突（当前用户全局设置已如此）。
- **`stm32cube-ide-build-cmake.intellisense.enableAutomaticConfiguration`** = `true`（默认）：自动生成并管理 IntelliSense 配置（clangd / `c_cpp_properties.json`）。
- **`stm32cube-ide-core.LocalOnly`** = `false`（默认），离线设 `true`：仅本地模式，绕过网络更新请求。
- **`stm32cube-ide-build-analyzer.triggerForWarningPercentage`** = `75`（默认）：Build Analyzer 警告阈值（RAM/FLASH 使用率）。
- **`stm32cube-ide-build-analyzer.triggerForAlertPercentage`** = `90`（默认）：Build Analyzer 警报阈值。
- **`memory-inspector.debugTypes`** = `["stgdbtarget","stlinkgdbtarget","jlinkgdbtarget"]`：让 Memory Inspector 支持 ST 调试类型（当前用户全局设置已配置）。

### 2.5 常用快捷键

- **`Ctrl+Shift+P`**：命令面板
- **`Ctrl+P`**：快速打开文件（输入文件名）
- **`Ctrl+Shift+X`**：扩展视图
- **`Ctrl+Shift+U`**：打开“输出”面板
- **`Ctrl+` `**：切换终端面板
- **`Ctrl+Shift+G`**：源代码管理（Git）
- **`F7`（或命令面板 `CMake: Build`）**：构建当前预设
- **`F5`**：启动调试（使用 launch.json 配置）
- **`Shift+F5`**：停止调试
- **`F9`**：切换断点
- **`F10` / `F11`**：单步跳过 / 单步进入
- **`F12` / `Alt+F12` / `Shift+F12`**：转到定义 / 预览定义 / 查找所有引用
- **`Ctrl+K Ctrl+I`**：显示光标处符号的悬停信息（clangd）
- **`Ctrl+G`**：跳转到指定行（支持 `行:列`，如 `310:5`）

> 说明：部分快捷键会被用户自定义键位或扩展覆盖，以实际“键盘快捷方式”设置为准；本手册用命令面板名称保证可复现。

---

## 3. 工程创建与迁移：4 条路线

![图 3 工程创建路线](images/fig03.png)

*图 3：工程来源决策树与统一后的工程结构。*

### 3.1 路线 A（推荐）：STM32CubeMX 生成 CMake 工程

#### 步骤 A1：新建或打开配置

- 侧栏点击 **启动 STM32CubeMX**（或直接运行 CubeMX）。
- 新建工程：`File → New Project`，在 MCU Selector 中搜索 `STM32G431CBUx`（UFQFPN48）→ 双击选中；或 `File → Load Project` 打开已有 `.ioc`。

#### 步骤 A2：配置外设与时钟

在 CubeMX 中完成 Pinout & Configuration、Clock Configuration、Project Manager 三部分（实例工程的完整外设参数见 3.2 节）。配置时可随时按 `Ctrl+S` 保存 `.ioc`。

#### 步骤 A3：Project Manager 关键设置

进入 **Project Manager** 选项卡：

- **Project Name**
  - 建议值：英文/数字/下划线，如 `STM32G4_FOC_SpeedLoop`
  - 原因：生成文件名与 CMake 目标相关
- **Project Location**
  - 建议值：纯英文路径，避免中文和空格
  - 原因：减少 CMake/GDB/工具链的路径问题
- **Toolchain / IDE**
  - 建议值：**CMake**
  - 原因：STM32CubeIDE for VS Code 官方构建系统
- **Compiler / Linker**
  - 建议值：**GCC**
  - 原因：对应 Bundles 中 `gnu-tools-for-stm32`
- **Firmware Package**
  - 建议值：STM32Cube FW_G4 **V1.6.3**（或工程已有版本）
  - 原因：与 CubeMX 版本兼容
- **Application Structure**
  - 建议值：**Advanced**（生成 `Core/Inc` 与 `Core/Src` 分离）
  - 原因：实例工程使用该结构
- **Code Generator 选项**
  - 建议值：✅ Keep User Code when re-generating；✅ Generate peripheral initialization as a pair of .c/.h files per peripheral；✅ Delete previously generated files when not re-generated（谨慎，先提交 Git）
  - 原因：保证用户代码安全、源文件列表自动维护
- **Generate Under Root**
  - 建议值：保持默认（生成在工程目录内）
  - 原因：与 VS Code 打开目录一致

> 不同 CubeMX 小版本的选项措辞可能略有差异，核心是：**Toolchain=CMake、Compiler=GCC、保留 USER CODE**。

#### 步骤 A4：Generate Code 与检查输出

点击 `GENERATE CODE`。生成后的目录应包含：

```text
<Project>/
├─ *.ioc
├─ CMakeLists.txt             # 根构建脚本（仅首次生成，后续可自由改）
├─ CMakePresets.json          # Debug / Release 预设
├─ cmake/
│  ├─ gcc-arm-none-eabi.cmake
│  ├─ starm-clang.cmake
│  └─ stm32cubemx/CMakeLists.txt   # CubeMX 每次覆盖
├─ Core/Inc, Core/Src         # 外设初始化与 main.c（含 USER CODE 区）
├─ Drivers/                   # STM32G4 HAL + CMSIS
├─ Middlewares/               # 可选（如 CMSIS-DSP）
├─ startup_stm32g431xx.s
├─ STM32G431xx_FLASH.ld
└─ .mxproject
```

#### 步骤 A5：在 VS Code 中打开并配置

1. VS Code 打开**工程目录**。
2. 扩展自动发现 STM32Cube CMake 项目 → 选择 `Debug` 配置预设（命令面板 `CMake: Select Configure Preset`；首次可点击状态栏的预设/生成按钮）。
3. 执行 `CMake: Build`。首次会自动配置并生成 `build/Debug/compile_commands.json` 与 ELF。
4. 此时状态栏出现 `clangd: idle`、底部 `STM32` 状态；可以开始写代码。

### 3.2 实例工程的外设配置清单（可在 CubeMX 中逐项复现）

以下参数是实例工程 `STM32G4_FOC_SpeedLoop.ioc` 的配置规格（在 CubeMX 6.18.1 中从空 MCU 工程逐项配置；旧工程同款硬件参数可作对照校验）。可按本表在 CubeMX 中从零复现出同款外设配置。

#### 3.2.1 RCC 与时钟（Clock Configuration）

- **HSE**：外部晶振 24 MHz（PF0/OSC_IN、PF1/OSC_OUT）
- **PLL Source**：HSE；PLLM = `/3` → 8 MHz；PLLN = `×40` → 320 MHz VCO；PLLP = `/2`、PLLQ = `/2`、PLLR = `/2` → **SYSCLK 160 MHz**
- **AHB / APB1 / APB2**：均 `/1` → HCLK 160 MHz、PCLK1/2 160 MHz、APB 定时器时钟 160 MHz
- **电源**：Voltage Scale 1 + Boost；Flash Latency **4 WS**
- **ADC12 时钟源**：SYSCLK 160 MHz（ADC 内部再异步 `/4` = 40 MHz）
- **USART3 / FDCAN 时钟源**：PCLK1 = 160 MHz
- **SysTick**：1 ms（HAL 默认，优先级 15）

> **CubeMX 6.18.1 代码差异提示**：新版生成器把 ADC12/USART3/FDCAN 的外设时钟源选择与配置写入各自的 `HAL_*_MspInit()`（`adc.c`、`usart.c`、`fdcan.c`），`SystemClock_Config()` 只配置 HSE/PLL/AHB/APB；功能与旧版集中写在 `main.c` 等价。生成后可搜索 `RCC_ADC12CLKSOURCE_SYSCLK`、`RCC_USART3CLKSOURCE_PCLK1`、`RCC_FDCANCLKSOURCE_PCLK1` 核对。

![图 4 时钟树](images/fig04.png)

*图 4：实例工程时钟树与关键外设频率计算。*

#### 3.2.2 引脚与外设功能

- **TIM1**
  - 引脚：PA8/PA9/PA10（CH1/2/3）、PB13/PB14/PB15（CH1N/2N/3N）
  - 模式与关键参数：中心对齐模式 1；PSC=`1-1`，ARR=`7999`，RCR=`1`；CH1-3 PWM1；CH4 PWM2 no output，Pulse=`7998`；DeadTime=`120`；Break 来自 COMP1，BRK filter=`2`；TRGO=`OC4REF`；ClockDivision=`DIV2`
  - 用途：10 kHz 三相互补 PWM + ADC 触发源
- **TIM4**
  - 引脚：PB6/PB7/PB8（CH1/2/3）
  - 模式与关键参数：Hall Sensor Interface（XOR 输入）；PSC=`50-1`，ARR=`65535`，IC1Filter=`15`，Commutation Delay=`0`；TRGO=`OC2REF`
  - 用途：Hall 位置捕获与测速，3.2 MHz 计数
- **ADC1**
  - 引脚：注入：PA2（CH3，rank1）、PB1（CH12，rank2）；规则：PB12（CH11）
  - 模式与关键参数：时钟异步 `/4`；12-bit；注入触发=`TIM1_CC4` 上升沿；注入采样 `6.5 cycles`；规则采样 `2.5 cycles`；`EnableInjectedConversion`
  - 用途：注入组采 A 相（OPAMP1）与 C 相（OPAMP3）；规则 PB12 旧预留
- **ADC2**
  - 引脚：注入：PA6（CH3，rank1）；规则：PA0（CH1）
  - 模式与关键参数：同上；注入触发=`TIM1_CC4`；规则通道 1 为母线电压
  - 用途：注入组采 B 相（OPAMP2）；规则组采 Vbus
- **OPAMP1**
  - 引脚：输入 PA1（VINP）/ PA3（VINM），输出 PA2（VOUT）
  - 模式与关键参数：Standalone，NormalSpeed，内部输出关闭（输出到引脚）
  - 用途：A 相电流差分放大
- **OPAMP2**
  - 引脚：输入 PA7（VINP）/ PA5（VINM），输出 PA6
  - 模式与关键参数：同上
  - 用途：B 相电流差分放大
- **OPAMP3**
  - 引脚：输入 PB0（VINP）/ PB2（VINM），输出 PB1
  - 模式与关键参数：同上
  - 用途：C 相电流差分放大
- **COMP1 + DAC3**
  - 引脚：COMP1 正输入 PB1（IO2），负输入内部 DAC3_CH1
  - 模式与关键参数：输出非反相，触发模式 `IT_RISING`；DAC3 CH1 内部连接、无缓冲、Trigger None
  - 用途：COMP1 输出用于 TIM1 BRK 硬件过流保护；DAC3 设 3000（约 2.4 V）作阈值
- **DAC1**
  - 引脚：PA4（OUT1）
  - 模式与关键参数：缓冲使能，触发 None
  - 用途：调试模拟输出
- **USART3**
  - 引脚：PB10 TX / PB11 RX（AF7）
  - 模式与关键参数：异步 921600-8N1；DMA1_Channel1 TX（Normal，字节对齐，低优先级）；USART3 中断优先级 2
  - 用途：调试串口 / printf（fputc 重定向到 USART3）
- **FDCAN1**
  - 引脚：PA11 RX / PA12 TX（AF9）
  - 模式与关键参数：Classic 模式，Normal 模式；Nominal/Data Prescaler=`20`，Seg1=`10`，Seg2=`5`，SJW=`1` → **500 kbps**；StdFilters=1，ExtFilters=1；TX FIFO；中断优先级 2
  - 用途：500 kbps CAN（经 L9616 收发器，当前代码预留）
- **GPIO 按键**
  - 引脚：PC13（Button3）、PC10（Button1）、PC11（Button2）
  - 模式与关键参数：EXTI 上升沿中断，无上下拉（板上有外部上拉/RC）
  - 用途：Button3 启停电机
- **GPIO LED**
  - 引脚：PC6（LED1）、PC4（LED2）
  - 模式与关键参数：GPIO 输出推挽，初始低电平（低电平点亮）
  - 用途：状态指示（当前未使用）
- **SWD**
  - 引脚：PA13 SWDIO / PA14 SWCLK
  - 模式与关键参数：SYS Serial Wire
  - 用途：ST-Link 下载调试
- **SYS**
  - 引脚：SysTick；不使能 Dead Battery Signals；NVIC 优先级分组 4
  - 模式与关键参数：—
  - 用途：HAL 时基
- **第三方软件**
  - 引脚：本实例**未启用**（未勾选 `X-CUBE-ALGOBUILD`）
  - 模式与关键参数：因此生成目录中没有 `Middlewares/`
  - 用途：纯 C FOC 模块只用 `math.h` 与 GCC `libm`（根 CMakeLists 链接 `m`）；需要 DSP 时可在 CubeMX Software Packs 中再添加

#### 3.2.3 NVIC 优先级（实例工程）

- **`ADC1_2_IRQn`**
  - 抢占优先级：0
  - 说明：10 kHz 电流环触发回调（最高）
- **`TIM1_CC_IRQn`**
  - 抢占优先级：0
  - 说明：TIM1 捕获/比较
- **`COMP1_2_3_IRQn`**
  - 抢占优先级：0
  - 说明：硬件过流比较器
- **`TIM1_BRK_TIM15_IRQn`、`TIM1_UP_TIM16_IRQn`**
  - 抢占优先级：1
  - 说明：TIM1 刹车/更新
- **`TIM4_IRQn`**
  - 抢占优先级：1
  - 说明：Hall 捕获
- **`DMA1_Channel1_IRQn`、`USART3_IRQn`、`FDCAN1_IT0_IRQn`**
  - 抢占优先级：2（DMA 实际默认 0，可在 CubeMX 中调整）
  - 说明：通信
- **`EXTI15_10_IRQn`**
  - 抢占优先级：3
  - 说明：按键
- **`SysTick_IRQn`**
  - 抢占优先级：15
  - 说明：1 kHz 中频任务（最低）

更详细的时序关系见 [图 13](#93-软件架构与任务模型) 与 `docs/images/fig13.png`。

### 3.3 路线 B：旧 CubeMX 工程（如 `STM32G4_FOC_SpeedLoop_2`）重新生成

1. **先备份**：复制整个旧工程目录（或确保已提交 Git）。
2. 用 VS Code 打开复制的工程目录，确保根目录有 `.ioc` 与 `CMakeLists.txt`。
3. 用 **STM32CubeMX 6.18.1** 打开 `.ioc`。旧工程为 CubeMX 6.3.0 + FW_G4 V1.4.0 配置时，会弹出：

   > **New STM32Cube firmware version available**
   > This project was setup with STM32CubeMX V6.3.0 using STM32Cube FW_G4 V1.4.0.
   > STM32CubeMX V6.18.1 can work with STM32Cube FW_G4 V1.6.3.
   > Options: **Continue** / **Migrate** / **Cancel**

   - 选 **Continue**：保持 `.ioc` 中旧版本标记与旧配置兼容，仅用新版 CubeMX 生成代码（推荐首次验证先用 Continue，确认编译通过后再考虑 Migrate）。
   - 选 **Migrate**：把 `.ioc` 升级为 FW_G4 V1.6.3（推荐长期维护，但生成后要重新构建验证）。
   - 选 **Cancel**：中止打开。
4. 在 `Project Manager` 确认 `Toolchain / IDE = CMake`、`Compiler = GCC`，点击 `GENERATE CODE`。
5. 回到 VS Code，删除 `build/`（或执行 `CMake: Delete Cache and Reconfigure`），重新选择 Debug 预设并构建。若 CubeMX 更新了 `cmake/stm32cubemx/CMakeLists.txt` 的源文件列表，删除旧 build 可避免 CMake 缓存不一致。
6. 检查 USER CODE 区与 `User/Inc` 是否还在（详见第 4 章）。

> 本实例工程**没有**使用旧 `.ioc` 迁移：它走的是路线 A（CubeMX 6.18.1 新建空 MCU 工程 → 从零配置外设 → 生成新的 `STM32G4_FOC_SpeedLoop.ioc`，`FirmwarePackage=STM32Cube FW_G4 V1.6.3`），完整图文步骤见第 10 章。B 路线仅用于你以后需要处理其它旧 CubeMX 工程的场景。

### 3.4 旧工程如何迁移

- **CubeMX 工程（有 `.ioc`，Keil/Eclipse/CMake 输出均可）**
  - 推荐路线：B / A
  - 操作要点：复制工程 → CubeMX 打开 `.ioc` → Toolchain 改为 `CMake`、Compiler `GCC` → Generate Code → VS Code 打开；用户源码搬到 `User/`，只在 USER CODE 区补调用
- **纯 Keil MDK 工程（无 `.ioc`，如老版本 FOC 工程）**
  - 推荐路线：A 重建外设
  - 操作要点：在 CubeMX 中按原理图和旧 `main.c` 重建引脚/外设 → 生成 CMake 工程 → 把算法数学模块（不依赖 HAL 的）放到 `User/Inc` → 在 USER CODE 区接 HAL 初始化与回调；不要直接把旧 `Drivers/` 拷贝覆盖新 HAL
- **Eclipse STM32CubeIDE 工程（含 `.project` / `.cproject`）**
  - 推荐路线：C
  - 操作要点：STM32Cube 侧栏 → **转换 Eclipse STM32CubeIDE 项目** → 选择工程根目录 → 扩展调用转换器生成 `CMakeLists.txt`、`cmake/`、`.settings/` 等；转换完成后按提示打开新工程。转换前备份，转换后检查用户源文件是否都在 CMake `target_sources` 中
- **已有 CMake 的 STM32Cube 工程（本项目）**
  - 推荐路线：F
  - 操作要点：直接 `打开文件夹` → 自动发现 → 选择预设 → 构建；若未自动发现，执行 `STM32Cube CMake: Setup projects`
- **只想快速验证环境**
  - 推荐路线：D
  - 操作要点：侧栏 **导入 STM32Cube 示例** → 选择 MCU/Board/示例（如 GPIO_IOToggle）→ 扩展从本地/在线示例库导入；导入后先构建、再按 F5 调试，验证工具链与探针

#### 3.4.1 Eclipse STM32CubeIDE 工程转换步骤（C 路线）

1. 关闭 Eclipse/STM32CubeIDE，备份工程目录。
2. VS Code 中 `文件 → 打开文件夹` 打开工程目录；打开 STM32Cube 侧栏，点击 **转换 Eclipse STM32CubeIDE 项目**。
3. 在命令面板选择要转换的工程（单工程工作区通常直接确认）。
4. 转换器解析 `.cproject`/`.project`，输出 CMake 工程与 `.settings/ide.store.json`（`sourceType` 会记录为转换来源）。
5. 检查生成的根 `CMakeLists.txt` 的源文件/头文件路径、宏定义、链接脚本（转换器可能生成 `cmake/target.cmake`、`flags.cmake`、`files.cmake` 等托管文件；托管文件顶部有 `DO NOT EDIT THIS FILE` 标记，修改应放在根 `CMakeLists.txt` 中，或在转换前调整工程）。
6. 选择 Debug 预设并构建；若遇到缺失器件或源文件，安装对应 DFP Pack 并检查路径。

#### 3.4.2 创建空项目（E 路线，官方流程）

适用于想从零手写外设初始化、不用 CubeMX 的场景：

1. STM32Cube 侧栏 → **创建空项目**；
2. 输入工程名；
3. 选择目标类型：Device（芯片）或 Board（开发板）；
4. 选择具体型号（如 `STM32G431CBU6`）或板卡；
5. 选择工程存放目录；
6. 选择工具链（默认 GCC），点击 **Create project**；
7. 选择打开方式：当前窗口 / 新窗口 / 加入当前工作区；
8. 选择 CMake 预设（Debug/Release）即可构建。

空项目只提供最小工程骨架与启动/链接配置，不包含 CubeMX 外设初始化；对电机控制项目仍建议使用路线 A。

#### 3.4.3 导入官方示例（D 路线）

1. STM32Cube 侧栏 → **导入 STM32Cube 示例**；
2. 选择 MCU 系列 / 开发板 / 示例（如 `NUCLEO-G431RB` 的 `GPIO_IOToggle`）；
3. 扩展可能从 GitHub 拉取示例（离线环境需本地缓存或使用本地已下载示例；可改用“打开文件夹”导入本地示例）；
4. 导入后先 `CMake: Select Configure Preset → Debug` 再构建，验证环境是否完整。

---

## 4. STM32CubeMX 与代码生成安全规则

### 4.1 重新生成时到底改哪些文件？

![图 5 重新生成安全规则](images/fig05.png)

*图 5：CubeMX 重新生成时的覆盖范围与 main.c 的安全边界。*

| 文件 / 目录 | 重新生成行为 | 你应该怎么做 |
|---|---|---|
| `Core/Src/*.c`、`Core/Inc/*.h` 中 **USER CODE 外** | 被覆盖/重写 | 不在此写业务代码 |
| `Core/Src/*.c`、`Core/Inc/*.h` 中 **USE CODE BEGIN/END 内** | 保留 | 所有应用代码写在这里（`main.c`、`stm32g4xx_it.c` 等） |
| `cmake/stm32cubemx/CMakeLists.txt`、`Drivers/`（以及已启用的 `Middlewares/`） | 按配置重新生成/更新 | 不手改生成清单；不在 Drivers 里放自己的代码 |
| 根 `CMakeLists.txt`、`CMakePresets.json`、启动文件、链接脚本 | 仅首次生成，后续不覆盖 | 用户构建配置只改根 `CMakeLists.txt` |
| `User/`、`.vscode/`、`.settings/`、README、自定义目录 | 不触碰 | 算法模块与个人配置放这里 |

**操作建议**：

- CubeMX 生成前先 `git commit`（或至少备份），生成后用 `git diff` 检查改动；
- 确认 `.ioc` 中 `ProjectManager.KeepUserCode=true`；
- 生成后删除 `build/` 重新配置构建（CubeMX 可能增删生成源文件）；
- 重启 clangd（命令面板 `STM32Cube clangd: Restart`），使 `compile_commands.json` 更新。

### 4.2 如何为工程安全地添加自己的代码

本实例工程的模式可以直接作为模板：

1. **算法/数学模块（不依赖 HAL）**：放进 `User/Inc`（header-only）或 `User/Src`（.c），例如本工程的 9 个模块。
2. **根 `CMakeLists.txt` 添加包含路径与源文件**：

```cmake
# 已存在：User/Inc 头文件
target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/User/Inc
)

# 以后新增 .c 时：
target_sources(${CMAKE_PROJECT_NAME} PRIVATE
    User/Src/my_module.c
)

# 链接库（m 放在 stm32cubemx 后，确保 sinf/cosf/fmodf 能解析）
target_link_libraries(${CMAKE_PROJECT_NAME}
    stm32cubemx
    m
)
```

3. **在 `main.c` / `stm32g4xx_it.c` 的 USER CODE 区调用**：
   - `USER CODE BEGIN Includes`：`#include "my_module.h"`；
   - `USER CODE BEGIN 2`：初始化；
   - `USER CODE BEGIN 4`：回调、任务函数；
   - `stm32g4xx_it.c` 的 `USER CODE BEGIN Includes`：声明外部任务函数；
   - `SysTick_Handler` 的 `USER CODE BEGIN SysTick_IRQn 1`：调用 1 kHz 中频任务（实例工程即如此）。
4. **如果改了外设**：回到 CubeMX 修改 `.ioc` → 生成 → VS Code 重新配置构建；若新增了中断，确认 `stm32g4xx_it.c` 中的入口和 NVIC 已生成。
5. **编译选项/宏**：统一写在根 `CMakeLists.txt`：

```cmake
target_compile_definitions(${CMAKE_PROJECT_NAME} PRIVATE
    MY_FEATURE_ENABLE=1
)
```

> **常见坑**：把代码写到 `/* USER CODE END ... */` 后面一行，重新生成后会被删掉；把新 `.c` 放进 `Core/Src` 并手动加进 `cmake/stm32cubemx/CMakeLists.txt`，CubeMX 下次生成会把清单改回去。请使用 `User/` + 根 `CMakeLists.txt`。

### 4.3 旧 `.ioc` 版本迁移提示详解

使用旧工程 `.ioc` 时，CubeMX 可能提示固件包版本不一致（本机实测：项目用 CubeMX 6.3.0 / FW_G4 V1.4.0 创建，当前 CubeMX 6.18.1 / FW_G4 V1.6.3）：

- **Continue**：保持旧版本设置生成代码。适合“先让工程在新环境跑起来”，生成后的 `Core/` 代码与旧工程一致。
- **Migrate**：把 `.ioc` 迁移到新固件包（V1.6.3）后再生成。适合长期维护；迁移后注意检查 HAL 版本差异导致的行为变化（例如外设初始化顺序/新增字段），重新构建并上板验证。
- 如果弹窗挡住窗口且无响应（例如命令行批处理模式），说明 CubeMX 正在等待这个选择；回到 GUI 点击对应按钮即可。

本实例工程选择保留原始 `.ioc` 并在文档中记录该提示；你首次用 CubeMX 打开实例工程 `.ioc` 修改外设时，按上述说明选择即可。

---

## 5. 构建系统：CMake + Ninja + Bundles

### 5.1 构建流程与关键文件

![图 6 构建系统](images/fig06.png)

*图 6：从 CMakeLists/Presets 到 ELF/MAP 的构建流水线，以及 clangd 如何复用 compile_commands.json。*

- **`CMakeLists.txt`**
  - 作用：定义目标 `STM32G4_FOC_SpeedLoop`、引入 `cmake/stm32cubemx`、用户 include/源文件/链接库
  - 是否可改：✅ 用户维护
- **`CMakePresets.json`**
  - 作用：定义 `Debug` / `Release` 配置与构建预设；`binaryDir=${sourceDir}/build/${presetName}`
  - 是否可改：✅ 可按需增改
- **`cmake/gcc-arm-none-eabi.cmake`**
  - 作用：工具链文件：Cortex-M4F 硬浮点、`-O0 -g3`（Debug）/`-Os`（Release）、链接脚本、`--print-memory-usage`
  - 是否可改：一般不改
- **`cmake/starm-clang.cmake`**
  - 作用：备用 ST Arm Clang 工具链文件
  - 是否可改：一般不改
- **`cmake/stm32cubemx/CMakeLists.txt`**
  - 作用：CubeMX 生成的源文件/驱动/include/宏与 CMSIS-DSP 库清单
  - 是否可改：❌ 不手改
- **`.clangd`**
  - 作用：告诉 clangd 到 `build/Debug` 找 `compile_commands.json`
  - 是否可改：✅ 与预设保持一致
- **`.settings/bundles.store.json`**
  - 作用：项目使用的 Bundle 版本（cmake/ninja/gcc/clangd/programmer/stlink-gdbserver）
  - 是否可改：升级工具时更新
- **`build/Debug/...`**
  - 作用：Ninja 构建产物、`.elf`、`.map`、`.su`、`compile_commands.json`
  - 是否可改：可删除重建

### 5.2 在 VS Code 中构建（推荐日常方式）

1. 打开工程文件夹后，`Ctrl+Shift+P` → `CMake: Select Configure Preset` → 选择 **Debug**。
   - 这一步只需每个预设做一次；之后状态栏会显示当前预设/构建目标。
   - 若提示 “无法获取生成目录”，说明还未选择配置预设，或 CMake Tools 尚未识别到工程，按此步骤处理。
2. 点击底部状态栏 **生成**（Build），或 `Ctrl+Shift+P` → `CMake: Build`。CMake Tools 会在需要时自动重新配置。
3. 打开输出面板（`Ctrl+Shift+U`），在右侧下拉选择 **CMake/生成** 查看配置与编译日志。
   - 首次配置会自动生成 `build/Debug/compile_commands.json`；
   - 本机配置时会出现一条 `Manually-specified variables were not used by the project: CMAKE_COMMAND` 警告，这是旧工程 `.vscode/settings.json` 中 `-DCMAKE_COMMAND=cube-cmake` 导致的**无害提示**，可忽略或删除 `cmake.configureArgs` 中该项。
CMake Tools 扩展还会在侧栏 CMake 视图中提供 **PROJECT STATUS**（Folder / Configure / Build / Launch）与 **PROJECT OUTLINE**（目标、源文件、库）树形入口，可点击 Build 图标直接构建；ST 官方导览截图如下：

![ST 官方导览截图：CMake 构建视图](images/st_official_cmake_build.png)

*ST 扩展官方导览截图：CMake 视图中的项目状态（配置预设 Debug、构建目标）与项目大纲（CMakeLists.txt、启动文件、源文件组）。*

4. 成功构建的输出末尾会显示内存占用：

```text
[43/43] Linking C executable STM32G4_FOC_SpeedLoop.elf
Memory region         Used Size  Region Size  %age Used
             RAM:        3240 B        32 KB       9.89%
           FLASH:       53100 B       128 KB      40.51%
```

![实际截图：CMake 配置输出](images/screenshot_cmake_configure.png)

*实际截图：在 VS Code 中选择 Debug 预设后，CMake Tools 调用 cube-cmake 配置工程（输出面板显示完整命令与 Build type: Debug）。*

产物位于 `build/Debug/`：

- `STM32G4_FOC_SpeedLoop.elf`（调试/烧录用，含符号；Debug 约 1.5 MB）
- `STM32G4_FOC_SpeedLoop.map`（Build Analyzer 与链接分析用）
- `compile_commands.json`（clangd 索引数据库）
- `.su` 文件（`-fstack-usage` 生成的函数栈用量，可用于栈溢出排查）

### 5.3 离线命令行构建（不打开 VS Code 也能编译）

`cube-cmake`、编译器都在 Bundles 中，不需要系统级安装 CMake/Ninja/GCC。PowerShell 中先准备 PATH，然后使用预设：

```powershell
$ext = "$env:USERPROFILE\.vscode\extensions"
$env:PATH = "$ext\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64;" +
            "$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64;" +
            $env:PATH

cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop

# 配置并构建 Debug
cube-cmake --preset Debug
cube-cmake --build --preset Debug

# 配置并构建 Release
cube-cmake --preset Release
cube-cmake --build --preset Release

# 清理（删除对应 build 目录即可，或使用 CMake 内置清理）
cube-cmake --build --preset Debug --target clean
```

> `tools/verify_example.ps1` 已封装上述步骤（含 clangd 检查与内存统计），等价于一键验证。构建完成后可重新打开 VS Code，CMake Tools 会直接复用 `build/Debug`。

其他常用命令（使用 Bundles 中的 arm-none-eabi 工具）：

```powershell
$gcc = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin"

# 查看段大小 / 符号
& "$gcc\arm-none-eabi-size.exe" build\Debug\STM32G4_FOC_SpeedLoop.elf
& "$gcc\arm-none-eabi-nm.exe" build\Debug\STM32G4_FOC_SpeedLoop.elf | Select-String foc_high_freq_task

# Release ELF 转 HEX / BIN（发布或脱机烧录用）
& "$gcc\arm-none-eabi-objcopy.exe" -O ihex   build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.hex
& "$gcc\arm-none-eabi-objcopy.exe" -O binary build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.bin
```

### 5.4 常见构建问题与修复

- **`无法获取生成目录` / Build 按钮无效**
  - 原因：未选择 CMake 配置预设；或 CMake Tools 未发现项目
  - 解决：`CMake: Select Configure Preset` 选 Debug；仍不行执行 `STM32Cube CMake: Setup projects`
- **`cmake: command not found` 或找不到 Ninja**
  - 原因：PATH 未包含 Bundles/包装器
  - 解决：在 VS Code 中由扩展自动设置；命令行按 5.3 设置 PATH；检查 `cube --list`
- **`arm-none-eabi-gcc: not found`**
  - 原因：CMake 未通过 cube-cmake 启动，或 Bundle 缺失
  - 解决：使用 `cmake.cmakePath = cube-cmake`；在 Bundles Manager 重新安装 `gnu-tools-for-stm32`
- **`CMAKE_COMMAND was not used` 警告**
  - 原因：`.vscode/settings.json` 中的旧 `-DCMAKE_COMMAND=cube-cmake`
  - 解决：无害；可删除 `cmake.configureArgs` 项
- **`undefined reference to sinf/cosf/fmodf`**
  - 原因：数学库 `-lm` 链接顺序在目标文件之前
  - 解决：根 `CMakeLists.txt` 的 `target_link_libraries(${CMAKE_PROJECT_NAME} stm32cubemx m)` 把 `m` 放后面
- **`region 'FLASH' overflowed` / RAM 不足**
  - 原因：代码/常量超过 128 KB Flash 或 32 KB RAM
  - 解决：切 Release（`-Os`）、减少日志字符串/大数组、检查是否误把调试信息数组放 RAM；Build Analyzer 看占用
- **修改头文件/CMake 后报错不消失**
  - 原因：CMake 缓存或 clangd 索引陈旧
  - 解决：`CMake: Delete Cache and Reconfigure`；删除 `build/Debug`；重启 clangd
- **CubeMX 重新生成后新增源文件未编译**
  - 原因：CMake 未重新配置
  - 解决：删除 `build/` 或 `CMake: Configure`，确认 `cmake/stm32cubemx/CMakeLists.txt` 更新
- **中文路径/空格导致奇怪错误**
  - 原因：某些工具对非 ASCII 路径敏感
  - 解决：工程放在纯英文无空格路径（如 `D:\projects\...`）
- **路径过长（Windows 260 字符限制）**
  - 原因：工程嵌套过深
  - 解决：缩短路径或启用 Windows 长路径支持

### 5.5 Build Analyzer（构建分析器）

Build Analyzer 读取 `.map` 文件与 ELF，展示 Flash/RAM 区域使用率、各段/函数/对象占用，适合回答“固件为什么这么大 / RAM 被谁占了”。

**打开方式**：

- 侧栏 CMake 视图中的 **STM32Cube Build Analyzer**（`构建分析器`）面板；或命令面板 `打开构建分析` / `Build Analyzer`；
- 也可以在构建完成后的提示/状态栏入口打开。

**界面说明**（ST 官方导览截图，示意界面布局）：

![ST 官方导览截图：Build Analyzer](images/st_official_build_analyzer.png)

*ST 扩展官方导览截图：Memory regions 区域显示 RAM/FLASH 起始地址、已用/空闲/最大大小与百分比；下方可按 Tree / Array / Graph 展示段、文件、函数与库占用。*

- 默认超过 **75%** 显示警告（`triggerForWarningPercentage`），超过 **90%** 显示警报（`triggerForAlertPercentage`）。
- 可切换到 `Tree` 查看 `FLASH → .text → main.c.obj → foc_high_freq_task` 等符号；用 `Columns` 选择列。
- 结合 `.su` 文件（`-fstack-usage`）检查每个函数栈帧大小，RAM 较小的 G431（32 KB）尤其有用。
- 本实例工程（从零构建版）Debug：RAM 3240 B（9.89%）、FLASH 53100 B（40.51%）；Release：RAM 3240 B（9.89%）、FLASH 29892 B（22.81%），余量充足。

---

## 6. 代码编辑与 clangd 智能索引

### 6.1 为什么用 clangd 而不是传统 IntelliSense？

STM32CubeIDE for VS Code 3.x 默认使用 ST 定制的 **st-arm-clangd**（本机 19.1.2+st.3）做 C/C++ 代码索引，并关闭 Microsoft C/C++ IntelliSense（用户全局设置 `C_Cpp.intelliSenseEngine: "disabled"`）。原因是 clangd 直接使用 CMake 生成的 `compile_commands.json`，能准确还原 STM32 工程的宏、头文件路径、编译器内置头（`--query-driver`），并且支持内联参数提示、类型层次、AST 查看等。

![图 8 clangd 工作流](images/fig08.png)

*图 8：clangd 的输入（编译数据库 + 启动配置）与在编辑器中的能力、排查顺序。*

### 6.2 实例工程的 clangd 配置

实例工程已包含：

`.clangd`（工程根目录）：

```yaml
CompileFlags:
  CompilationDatabase: build/Debug
```

`.vscode/settings.json`：

```json
{
    "cmake.cmakePath": "cube-cmake",
    "cmake.configureArgs": ["-DCMAKE_COMMAND=cube-cmake"],
    "cmake.preferredGenerators": ["Ninja"],
    "stm32cube-ide-clangd.path": "cube",
    "stm32cube-ide-clangd.arguments": [
        "starm-clangd",
        "--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-gcc*",
        "--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-g++*"
    ]
}
```

要点：

- `stm32cube-ide-clangd.path = "cube"` + arguments 第一个参数 `"starm-clangd"`：通过 `cube` 包装器启动 Bundle 里的 `starm-clangd.exe`（无需把 clangd 加到系统 PATH）。
- `--query-driver` 中的 GCC 版本目录必须与本机 Bundle 一致（本机 `14.3.1+st.2`）；升级 GCC 后同步修改。
- 若你从旧工程复制 `.vscode/settings.json`，请检查其中 GCC 版本路径是否仍存在。

### 6.3 实际编辑体验（实例工程截图）

![实际截图：clangd 内联提示](images/screenshot_clangd_foc_code.png)

*实际截图：打开实例工程 `Core/Src/main.c` 的 `foc_high_freq_task()`，clangd 显示参数名内联提示（`hall: &g_hall`、`cs:`、`raw_ia:` 等），底部状态栏显示 `clangd: idle`。*

常用操作：

- **补全**：输入 `hall_sensor_` 等前缀按 `Ctrl+Space`（若被输入法占用，可先切换英文输入法）；
- **转到定义**：光标放在函数/变量上按 `F12`，`Alt+F12` 预览；
- **查找引用**：`Shift+F12`；
- **悬停信息**：`Ctrl+K Ctrl+I`（或鼠标悬停）查看函数原型、注释、结构体字段；
- **重命名**：`F2`（clangd 基于索引的符号重命名）；
- **类型层次/AST**：命令面板 `STM32Cube clangd: Type Hierarchy` / `Show AST`；
- **重启/关闭 clangd**：命令面板 `STM32Cube clangd: Restart` / `Shutdown`；
- **格式化**：扩展默认关闭 clangd 格式化（`stm32cube-ide-clangd.enableFormatting=false`）；本机用户设置已有 C/C++ 扩展的 clang-format 风格配置，可 `Shift+Alt+F` 调用格式化，或在设置中启用 clangd 格式化。

### 6.4 索引失效时的排查步骤

如果代码能构建但编辑器出现红色波浪线：

1. 确认 `build/Debug/compile_commands.json` 存在且时间戳是最近一次配置后生成的（`CMake` 配置阶段才生成它，单纯编译不会更新）。
2. 确认 `.clangd` 的 `CompilationDatabase` 指向当前预设的构建目录（本工程是 `build/Debug`；如果切换到 Release 做开发，需要同步修改 `.clangd`）。
3. 打开 `Output` 面板，下拉选择 `clangd` 查看是否报 `Failed to find compilation database`、`stdint.h not found` 等错误。
4. 检查 `--query-driver` 路径是否存在：`Test-Path "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin\arm-none-eabi-gcc.exe"`。
5. 执行 `CMake: Delete Cache and Reconfigure` → 构建一次 → `STM32Cube clangd: Restart`。
6. 确认没有同时启用 Microsoft IntelliSense（`C_Cpp.intelliSenseEngine = "disabled"`）；也不要同时打开多个冲突的 C/C++ 扩展（如旧版 STM32 插件）。
7. 临时兜底：在 `stm32cube-ide-clangd.fallbackFlags` 中加入 `-I...`、`-DSTM32G431xx`、`-DUSE_HAL_DRIVER` 等，但应优先修复 `compile_commands.json`。

---

## 7. 调试：ST-Link、断点、寄存器与 Live Watch

> **提醒**：当前环境没有连接 ST-Link 与目标板，本章为连接硬件后的完整操作指南；实例工程的 `launch.json` 与调试配置已准备就绪并完成静态检查。

### 7.1 调试架构与硬件连接

![图 9 调试链路](images/fig09.png)

*图 9：VS Code DAP → ST DAP 适配器 → GDB + ST-LINK GDB Server → ST-Link → SWD → STM32G431 的调用链，以及寄存器/Live Watch/串口等辅助观测通道。*

**硬件接线（SWD）**：

- **SWDIO**
  - 开发板 / MCU 引脚：PA13
  - 说明：必需
- **SWCLK**
  - 开发板 / MCU 引脚：PA14
  - 说明：必需
- **GND**
  - 开发板 / MCU 引脚：GND
  - 说明：必需，共地
- **3V3 / VTref**
  - 开发板 / MCU 引脚：3.3 V
  - 说明：参考电压（部分 ST-Link 需要检测目标电压）
- **NRST**
  - 开发板 / MCU 引脚：NRST（PG10）
  - 说明：建议连接：用于 connect under reset / 复位控制；若板子未引出也至少连接 SWDIO/SWCLK/GND/3V3
- **—**
  - 开发板 / MCU 引脚：目标板供电
  - 说明：电机控制板需独立供电（逻辑 3.3 V 来自板载 AMS1117）；调试逻辑时可先不接高压母线，只给控制板 3.3 V/5 V 逻辑电源（视板子电源设计而定，务必确认不反灌）

> **电机调试安全**：首次上电务必使用**限流直流电源**，先不接电机或只接低压空载；确认 3.3 V、驱动 +12 V、PWM 波形、电流零点与 Hall 信号后再逐步升压/接电机。电流环/速度环参数基于旧工程标定，不要直接带额定负载盲跑。

**ST-Link 连接检查**：

1. 插上 ST-Link USB，打开设备管理器确认出现 STLink 相关设备（无黄色感叹号）；若未识别，在 STM32Cube 侧栏点击 **安装 ST-Link USB 驱动程序**。
2. 在 VS Code 中打开运行与调试视图（`Ctrl+Shift+D`），找到 **STM32Cube 设备与开发板** 视图：
   - 若提示未连接，点击“连接”启动 ST-Link Server；
   - 可看到 ST-Link 序列号、固件版本与已连接目标芯片（本机未接硬件时显示未检测到设备，属正常）；
   - 如固件过旧，执行命令面板 `升级 ST-Link 固件`（只连接一个探针时）。
3. 若识别不到目标：检查 SWD 线序、目标供电、NRST、BOOT0 是否为低电平（PB8-BOOT0 是 TIM4_CH3 复用脚，正常启动时为低）；必要时在 launch.json 使用 `connect under reset` 复位策略或降低 SWD 频率（例如 1000 kHz）。

### 7.2 launch.json 配置详解

实例工程 `.vscode/launch.json` 内容：

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "type": "stlinkgdbtarget",
            "request": "launch",
            "name": "STM32Cube: ST-Link 调试 (FOC_SpeedLoop)",
            "origin": "snippet",
            "cwd": "${workspaceFolder}",
            "preBuild": "${command:st-stm32-ide-debug-launch.build}",
            "runEntry": "main",
            "imagesAndSymbols": [
                {
                    "imageFileName": "${command:st-stm32-ide-debug-launch.get-projects-binary-from-context1}"
                }
            ],
            "liveWatch": {
                "enabled": true,
                "samplesPerSecond": "4"
            }
        }
    ]
}
```

在 VS Code 中也可以在 `launch.json` 编辑器里点击 `添加配置`，选择 **STM32Cube: STM32 Launch ST-Link GDB Server**，扩展会自动生成同样的模板。关键字段说明：

- **`type`**：固定为 `stlinkgdbtarget`（ST-Link）；J-Link 为 `jlinkgdbtarget`；OpenOCD 为 `openocdgdbtarget`；通用 GDB 为 `stgdbtarget`
- **`request`**：`launch`（启动并下载）或 `attach`（附加到已运行目标）
- **`preBuild`**：调试前自动构建（默认命令 `${command:st-stm32-ide-debug-launch.build}`）
- **`runEntry`**：`main`：下载后运行到 `main()` 入口处停下（不会一上来乱跑）；可删除或改为其他函数
- **`imagesAndSymbols`**：要烧录/加载符号的 ELF/HEX/BIN 路径；模板用扩展命令 `get-projects-binary-from-context1` 自动从当前激活的 CMake 工程获取，无需写死文件名
- **`liveWatch`**：实时监视开关与采样率（默认 `enabled: true`，`samplesPerSecond: "4"`，可设 1/2/4/10 等）
- **`deviceName`**：芯片型号，如 `STM32G431CBU6`；通常由工程上下文自动填充，也可显式指定
- **`interface`**：`swd`（默认）或 `jtag`
- **`interfaceFrequency`**：SWD 时钟频率（kHz），默认约 4000；不稳定时降到 1000 或更低
- **`reset`**：复位策略：`connect-under-reset`、`software-reset`、`hardware-reset`、`core-reset`、`none-reset`；连不上目标时优先试 connect under reset
- **`serverSerialNumber`**：多探针时指定 ST-Link 序列号
- **`verify` / `incrementalFlashing`**：下载校验 / 增量烧录
- **`svdPath`**：外设寄存器 SVD 文件路径（默认由 DFP 自动解析，通常无需指定）
- **`initCommands`**：连接后、下载前发送的 GDB 命令列表（高级）

> 注意：**先用 `CMake: Select Configure Preset` 选择 Debug**，否则 `get-projects-binary-from-context1` 可能解析不到活动工程/二进制。

### 7.3 启动调试会话（F5）完整步骤

1. 按第 5 章构建 Debug 确认无错误；连接好 ST-Link 与目标板。
2. 在 `Core/Src/main.c` 中设置断点（例如 `medium_freq_task()` 或 `HAL_ADCEx_InjectedConvCpltCallback()` 内，按 `F9`）。
3. 打开运行与调试视图（`Ctrl+Shift+D`），顶部选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`，点击绿色运行按钮或按 `F5`。
4. 扩展自动执行：
   - 运行 `preBuild` 构建最新 ELF；
   - 启动 ST-LINK GDB Server，连接 ST-Link 与目标芯片；
   - 用 STM32CubeProgrammer 算法烧录 ELF（调试控制台会显示下载进度与地址）；
   - 复位并运行到 `main`（`runEntry` 设置）停下。
5. 此时可以：
   - **单步/继续**：F10 单步跳过、F11 单步进入、F5 继续、Shift+F5 停止；
   - **查看变量**：左侧 Variables（局部变量）与 Watch（手动表达式，可添加 `g_curr_loop.state`、`g_dbg_iq` 等）；
   - **调用栈**：Call Stack 查看中断/函数嵌套（中断里命中断点时尤其有用）；
   - **断点管理**：Breakpoints 区域启用/禁用、条件断点、日志点（Logpoint，不暂停只打印）；
   - **寄存器**：展开 **STM32Cube 寄存器树** 查看/修改外设寄存器（如 `TIM1`、`ADC1`、`GPIOB`）；
   - **内存**：右键变量/地址或打开 Memory Inspector 查看 Flash/RAM；支持 `stlinkgdbtarget` 等调试类型（本机用户设置已配置）；
   - **反汇编**：右键编辑器 → 打开反汇编视图；
   - **实时监视**：打开侧栏 **STM32Cube 实时监视**（见 7.4）；
   - **故障状态**：若发生 HardFault，展开 **STM32Cube 故障状态寄存器** 视图。
6. 调试结束后 Shift+F5 停止；确认目标已脱离调试器（ST-Link GDB Server 退出），再进行下载/重新上电。

### 7.4 Live Watch 实时监视

**作用**：在不暂停 CPU 的情况下，按设定频率通过 SWD 轮询读取全局变量（比刷新变量视图更接近“实时示波器”的体验）。

**使用步骤**：

1. 启动调试会话（7.3），确保 `launch.json` 中 `liveWatch.enabled` 为 `true`（实例已开启）。
2. 打开侧栏 **STM32Cube 实时监视** 视图；点击 `+` 或命令面板 `将表达式添加到 Live Watch 窗口`，输入变量名（支持结构体成员，如 `g_curr_loop.state`、`g_speed_loop.iq_ref`、`g_hall.theta`）。
3. 点击继续运行（F5），Live Watch 会按 `samplesPerSecond`（默认 4 次/秒）刷新数值；可在视图设置中更改采样率。
4. 注意：
   - 变量必须是 **全局 / static** 变量，且最好声明为 `volatile`（防止编译器优化掉或缓存到寄存器）；局部变量在函数返回后不存在，无法监视；
   - 目标未运行（暂停）时数值不变或刷新停止；目标运行中读取有轻微总线延迟，适合观察毫秒级变化趋势，不适合抓取微秒级瞬态（高频波形用 DAC/示波器或串口高速采样）；
   - 若显示不可用/找不到符号：确认当前 ELF 是最新 Debug 构建、变量名拼写正确且未被优化（Release 下部分变量可能被优化）。

**实例工程专用调试镜像变量（位于 `Core/Src/main.c` USER CODE PV 区）**：

- **`g_dbg_v_bus`**
  - 含义：母线电压 (V)
  - 更新位置：10 kHz 电流环任务
- **`g_dbg_ia` / `g_dbg_ib` / `g_dbg_ic`**
  - 含义：三相电流 (A)
  - 更新位置：10 kHz 电流环任务
- **`g_dbg_theta`**
  - 含义：电角度 (rad)
  - 更新位置：10 kHz 电流环任务
- **`g_dbg_id` / `g_dbg_iq`**
  - 含义：电流环 Id / Iq 反馈 (A)
  - 更新位置：10 kHz 电流环任务
- **`g_dbg_speed`**
  - 含义：机械转速 (rpm)
  - 更新位置：1 kHz 中频任务
- **`g_dbg_iq_ref`**
  - 含义：电流环 Iq 给定 (A)
  - 更新位置：1 kHz 中频任务
- **`g_dbg_cl_state`**
  - 含义：状态机状态码（0=IDLE,1=OFFSET_CALIB,2=CHARGE_BOOT,3=RUN,4=STOP,5=FAULT_NOW,6=FAULT_OVER）
  - 更新位置：1 kHz 中频任务
- **`g_motor_on_off` / `g_speed_ref`**
  - 含义：启停请求 / 转速给定
  - 更新位置：按键回调 / 主初始化
- **`g_curr_loop.fault_code`**
  - 含义：故障码位掩码
  - 更新位置：状态机
- **`g_hall.theta` / `g_hall.speed` / `g_hall.speed_raw`**
  - 含义：Hall 角度/电转速/原始电转速
  - 更新位置：TIM4 捕获回调

其他常用可监视量：`g_currsense.ia_offset/ib_offset/ic_offset`（校准后的电流零点 ADC 码，理论约 2048 附近）、`g_curr_loop.calib_done`、`g_curr_loop.state`、`g_curr_loop.tick`、`g_curr_loop.vd_ref/vq_ref`。

### 7.5 调试界面导览

![图 10 调试界面导览](images/fig10.png)

*图 10：ST 扩展官方导览截图（另一示例工程）与中文标注：变量/监视、调用栈、断点、故障状态寄存器、调试控制台、外设寄存器树。*

常用调试技巧：

- **在中断里命中断点**：GDB 会暂停整个 CPU，此时 Live Watch 停更、PWM 可能保持当前占空比或由硬件刹车决定；调试电机控制时避免长时间停在 PWM 运行状态，必要时先断开电机电源或使用条件断点/日志点。
- **条件断点**：右键断点 → 编辑条件，如 `g_curr_loop.state == CL_STATE_RUN` 或 `g_motor_on_off > 0.5f`，只在关键时刻停下。
- **日志点**：不暂停，输出变量值到调试控制台（适合观察状态切换顺序，但注意不要刷屏影响实时性）。
- **硬故障定位**：若程序跑飞停在 `HardFault_Handler`，先在 HardFault 处打断点，查看 **STM32Cube 故障状态寄存器** 的 CFSR/HFSR/DFSR/MMFAR/BFAR，再结合 Call Stack、反汇编定位出错指令；常见原因：栈溢出（查 `.su` 栈用量与 `STM32G431xx_FLASH.ld` 的 `_Min_Stack_Size = 0x400`）、空指针/未对齐访问、数组越界、浮点异常、中断优先级配置错误。
- **外设寄存器视图**：展开 `TIM1 → CCR1/CCR2/CCR3` 实时确认 PWM 比较值；`ADC1 → JDR1/JDR2` 查看注入采样原始值；`GPIOB → IDR` 查看 Hall 电平；部分寄存器在运行时只读快照，必要时暂停刷新或手动刷新视图（工具栏刷新按钮）。

### 7.6 下载/烧录与 STM32CubeProgrammer

- 调试启动时扩展自动下载 ELF，无需单独烧录；如需**脱离调试器烧录**或整片擦除，可使用 STM32CubeProgrammer（GUI 或 CLI）。Bundle 中提供 `STM32_Programmer_CLI.exe`（2.24.0）：

```powershell
$prog = "$env:LOCALAPPDATA\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe"

# 查看已连接探针与目标（示例）
& $prog -l

# 通过 SWD 下载 ELF 并复位运行
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst

# 整片擦除（确认不需要保留芯片内其他数据时使用）
& $prog -c port=SWD -e all
```

> 不同版本 CLI 参数可能略有差异，执行 `& $prog --help` 查看本机帮助；`-c port=SWD` 后还可加 `mode=UR`（connect under reset）、`freq=1000` 等。也可以通过扩展命令面板中的 “整片芯片擦除” 等调试命令完成。

### 7.7 常见调试问题速查

- **`No ST-LINK detected` / 设备视图未检测到设备**
  - 可能原因：USB 驱动未装、线坏、探针未插好
  - 解决：安装 ST-Link USB 驱动（侧栏资源），换 USB 口/线，设备管理器确认无感叹号
- **能识别 ST-Link 但连不上目标（`No target connected` / `Cannot connect`）**
  - 可能原因：目标未供电、SWD 线序错、NRST 悬空、BOOT0 高、SWD 引脚被复用
  - 解决：检查供电与 SWDIO/SWCLK/GND/3V3；降低 `interfaceFrequency`；在 launch.json 使用 connect under reset；确认用户代码未把 PA13/PA14 配成普通 GPIO
- **`Error: Flash download failed` / 校验失败**
  - 可能原因：读保护、Flash 写保护、目标处于低功耗、供电不足
  - 解决：用 CubeProgrammer 查看选项字节/读保护；全片擦除；提高/降低 SWD 频率；检查供电
- **调试能进但停在 `HardFault_Handler`**
  - 可能原因：栈溢出、非法指针、数组越界、浮点/时钟配置错误
  - 解决：打开故障状态寄存器视图；检查 `.map`/`.su`；确认 `SystemClock_Config` 与 HSE 实际频率（24 MHz）一致；检查启动文件与链接脚本
- **F5 后没停在 `main`**
  - 可能原因：`runEntry` 被删/改；或入口未命中断点
  - 解决：保留 `"runEntry": "main"`；在 main 第一行设断点
- **Live Watch 不更新**
  - 可能原因：未运行、变量被优化、未加 `volatile`、采样率过低
  - 解决：让 CPU 运行（F5）；用 Debug 构建；把调试变量设为 `volatile`；提高 `samplesPerSecond`
- **寄存器视图为空/没有外设**
  - 可能原因：DFP Pack 或 SVD 未安装/未加载
  - 解决：Bundles Manager/Pack Manager 安装 `STM32G4xx_DFP`；确认工程设备为 `STM32G431CBU6`；重启调试会话
- **调试适配器启动失败/找不到 GDB Server**
  - 可能原因：Bundles 缺少 `stlink-gdbserver` 或版本不匹配
  - 解决：在 Bundles Manager 安装 `stlink-gdbserver`（本机锁定 `7.14.0+st.2`）；检查 `.settings/`
- **串口监视器打不开/乱码**
  - 可能原因：波特率不匹配、端口被占用、TX/RX 接反、未共地
  - 解决：设 921600-8N1；关闭占用串口的软件；检查 PB10→RX、PB11→TX、共地
- **连接探针后电机异常/过流**
  - 可能原因：功率侧强电干扰、地环路、调试暂停导致 PWM 持续输出
  - 解决：使用隔离电源/限流；调试时先不接电机高压；先暂停或断电再改接线

### 7.8 修改代码后的完整流程：编译 → 生成可执行文件 → 烧录 MCU → 验证

> 本节把“修改代码之后要做的每一步”串成一条完整闭环，照做即可从源码走到 MCU 上运行：
>
> **修改代码 → Debug/Release 编译 → 生成可执行文件（ELF，必要时转 HEX/BIN）→ 通过 ST-Link 烧录 → 上板/Live Watch 验证 → 提交记录**
>
> 说明：编译、ELF/HEX/BIN 生成、调试配置与离线检查已在本机验证；**ST-Link 实际烧录、Live Watch 实时数据与电机旋转需连接硬件后执行**（当前本机未连接 ST-Link 与电机板），硬件安全与现象判读见 9.7 节与 10.10 节。

#### 步骤 0：先明确改了什么（不同修改对应不同动作）

- **FOC 算法、PI 参数、状态机逻辑**
  - 修改位置：`User/Inc/*.h`（`math_utils.h`、`pi_controller.h`、`foc_transforms.h`、`svpwm.h`、`hall_sensor.h`、`current_sense.h`、`motor_driver.h`、`speed_loop.h`、`current_loop.h`）
  - 需要执行的额外动作：直接重新编译 → 烧录；单元逻辑可先做主机端/离线检查
- **应用任务、回调、调试变量、启动顺序**
  - 修改位置：`Core/Src/main.c` 的 `USER CODE BEGIN/END` 区
  - 需要执行的额外动作：直接重新编译 → 烧录；不要改 USER CODE 区外
- **中断入口（如 SysTick 调中频任务）**
  - 修改位置：`Core/Src/stm32g4xx_it.c` 的 USER CODE 区
  - 需要执行的额外动作：直接重新编译 → 烧录
- **新增 `.c` 用户源文件/头文件**
  - 修改位置：新建 `User/Src/*.c`；头文件放 `User/Inc/`
  - 需要执行的额外动作：在根 `CMakeLists.txt` 的 `target_sources()` 加入新 `.c`，再重新配置构建
- **引脚、时钟、定时器、ADC、OPAMP、COMP、DAC、USART、FDCAN、NVIC**
  - 修改位置：`STM32G4_FOC_SpeedLoop.ioc`（CubeMX 中修改）
  - 需要执行的额外动作：`GENERATE CODE` → 检查 USER CODE 保留 → 删除 `build/` → 重新配置构建 → 重启 clangd → 烧录
- **编译器选项、链接库、工程名**
  - 修改位置：根 `CMakeLists.txt`、`cmake/gcc-arm-none-eabi.cmake`、`CMakePresets.json`
  - 需要执行的额外动作：执行 `CMake: Delete Cache and Reconfigure` 后重新构建（注意 CubeMX 重新生成可能覆盖 `cmake/*.cmake`）
- **VS Code 索引/调试/扩展配置**
  - 修改位置：`.vscode/`、`.clangd`、`.settings/`
  - 需要执行的额外动作：一般无需重新生成代码；重启 clangd 或 `Developer: Reload Window`

> 禁止手改 `cmake/stm32cubemx/CMakeLists.txt`、`Drivers/`、启动文件/链接脚本（CubeMX 重新生成会覆盖），也不要在 `Core/` 生成代码的 USER CODE 区外写业务逻辑。

#### 步骤 1：修改代码（开发）

1. 用 VS Code 打开工程目录（不是仓库根目录）：

   ```text
   D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
   ```

2. 在 `User/Inc/` 或 `Core/Src/main.c` / `stm32g4xx_it.c` 的 `USER CODE` 区修改代码。
3. 保存文件，确认底部状态栏 clangd 为 `idle`（若新加头文件/改动 CMake 后报红，先完成构建再执行 `STM32Cube clangd: Restart`）。
4. 如果本次修改涉及上电安全（电机参数、限流、相序、Hall 相位等），先复查 9.7 节安全步骤，准备好限流电源与 ST-Link。

#### 步骤 2：编译（Debug / Release）

**方式 A：VS Code 图形界面（日常开发推荐）**

1. `Ctrl+Shift+P` → `CMake: Select Configure Preset` → 选择 **Debug**（调试/断点/Live Watch 用）或 **Release**（发布/脱机烧录用）。
2. 点击底部状态栏 **生成**（或 `Ctrl+Shift+P` → `CMake: Build`，快捷键 `F7`）。
3. 打开输出面板 `Ctrl+Shift+U`，查看 `CMake/生成` 通道；成功条件：
   - `0 error(s), 0 warning(s)`（本项目编译配置为 `-Wall`）
   - 输出 `RAM: 3240 B (9.89%) / FLASH: 53100 B (40.51%)`（Debug 实测参考；Release 为 `RAM 3240 B / FLASH 29892 B / 22.81%`，随代码变化）
4. 确认生成物存在于 `build/<Preset>/`：

| 文件 | 说明 |
|---|---|
| `STM32G4_FOC_SpeedLoop.elf` | 默认构建产物，含机器码、地址与符号；F5 调试、CubeProgrammer、GDB 都可直接使用 |
| `STM32G4_FOC_SpeedLoop.map` | 链接映射，Build Analyzer 与符号/内存分析用 |
| `compile_commands.json` | clangd 的编译数据库（Debug） |
| `*.obj` / `*.su` | 目标文件与 `-fstack-usage` 栈用量文件 |

**方式 B：PowerShell 命令行（不打开 VS Code 也能编译）**

```powershell
# 首次打开终端时把扩展自带 cube-cmake 加入 PATH
$ext = "$env:USERPROFILE\.vscode\extensions"
$env:PATH = "$ext\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64;" +
            "$ext\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64;" +
            $env:PATH

cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop

# Debug
cube-cmake --preset Debug
cube-cmake --build --preset Debug

# Release（发布/脱机烧录用，体积更小）
cube-cmake --preset Release
cube-cmake --build --preset Release

# 清理某预设（可选；也可直接删除 build\Debug 或 build\Release）
cube-cmake --build --preset Debug --target clean
```

**方式 C：一键离线验收（编译 Debug/Release + 符号 + clangd，不烧录）**

```powershell
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide
powershell -ExecutionPolicy Bypass -File tools\verify_example.ps1
```

看到 `ALL CHECKS PASSED` 即编译/链接/索引通过（该脚本不需要 ST-Link，也不会烧录/驱动电机）。

**Debug 与 Release 怎么选：**

| 预设 | 编译选项 | 典型用途 | 产物 |
|---|---|---|---|
| `Debug` | `-O0 -g3`（未优化、完整调试信息） | 断点/Live Watch/单步排查；F5 默认烧录它 | `build/Debug/STM32G4_FOC_SpeedLoop.elf` |
| `Release` | `-Os -g0`（优化体积、无调试信息） | 最终烧录、脱机运行、分享固件；体积更小 | `build/Release/STM32G4_FOC_SpeedLoop.elf` |

> 注意：F5 的 `preBuild` 会按选中的 CMake 预设重新构建并烧录；即使手动烧过 Release，按 F5 默认仍会构建/烧录当前预设（通常为 Debug）。Live Watch 建议在 Debug 下进行；`g_dbg_*` 变量已声明为 `volatile`，便于观察。

#### 步骤 3：生成可执行文件（ELF / HEX / BIN）

CMake 构建完成后默认已经生成**可执行文件 `.elf`**（包含完整地址与符号，可直接给 STM32CubeProgrammer 和 F5 调试使用）。若需要给脱机烧录器/量产工具/其他工具使用，可再从 ELF 转换：

```powershell
# 需先按步骤 2 完成 Release 构建
$gcc = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin"
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop

# ELF -> Intel HEX（含地址，可直接用 CubeProgrammer 烧录）
& "$gcc\arm-none-eabi-objcopy.exe" -O ihex   build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.hex

# ELF -> 原始二进制 BIN（不含地址，烧录时必须指定 Flash 起始地址 0x08000000）
& "$gcc\arm-none-eabi-objcopy.exe" -O binary build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.bin

# 查看大小 / 检查产物
& "$gcc\arm-none-eabi-size.exe" build\Release\STM32G4_FOC_SpeedLoop.elf
Get-ChildItem build\Release\STM32G4_FOC_SpeedLoop.* | Select-Object Name,Length
```

| 产物 | 是否含地址/符号 | 用途与烧录注意 |
|---|---|---|
| `.elf` | 含地址、符号、调试信息（Debug） | **推荐直接烧录/调试**；F5 与 CubeProgrammer 均支持 |
| `.hex` | 含地址（Intel HEX） | 适合 CubeProgrammer/GUI、通用烧录器；Flash 地址已包含在文件中 |
| `.bin` | 仅纯数据，不含地址 | 体积最小，适合量产/专用烧录；烧录时必须指定地址 `0x08000000`，否则无法运行 |
| `.map` | 链接映射信息 | 不是可执行文件；用于分析 Flash/RAM 与符号地址 |

> `objcopy` 不会替代 ELF，只是新增 HEX/BIN；每次重新编译后需要重新执行转换，或把转换命令写入自己的发布脚本。本工程默认不把 `build/` 纳入 Git，发布固件请从 `build/Release/` 单独归档/上传。

#### 步骤 4：烧录到 MCU（ST-Link）

**4.1 烧录前检查**

1. **接线（SWD）**：

   | ST-Link 引脚 | 目标板连接 | 说明 |
   |---|---|---|
   | SWDIO | PA13（SWDIO） | 必需，勿被配置为普通 GPIO |
   | SWCLK | PA14（SWCLK） | 必需 |
   | GND | GND | 必需；ST-Link 与目标板必须共地 |
   | 3V3 | 3V3（或按板卡供电方案） | 仅在目标板不自带供电时由 ST-Link 供电；避免与外部电源冲突 |
   | NRST | NRST | 建议连接，便于 connect under reset 与可靠复位 |

2. **供电与安全**：先使用限流直流电源（建议 0.5–1 A 起步），确认 3.3 V/驱动 12 V 无短路；首次上电可以先不接电机或保持空载。电机控制上电完整顺序与接线风险见 9.7 节。
3. **连接确认**：Windows 设备管理器/STM32Cube 侧栏应识别 ST-Link；若报 `No ST-LINK detected` 或 `No target connected`，先查 7.7 节（驱动、线序、供电、SWD 被复用、connect under reset、降低 SWD 频率）。
4. **烧录前先完成步骤 2 的构建**（或让 F5 的 `preBuild` 自动构建）。

**4.2 方式 A：VS Code F5 一键编译 + 烧录 + 调试（推荐日常使用）**

1. 打开运行与调试视图（`Ctrl+Shift+D`），顶部选择配置 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`。
2. 按 `F5`（或点击绿色按钮）。扩展按 `.vscode/launch.json` 自动执行：
   - 运行 `preBuild` 构建最新 ELF；
   - 启动 ST-LINK GDB Server 连接 ST-Link 与 MCU；
   - 用 STM32CubeProgrammer 算法下载 ELF；
   - 复位并停在 `main`（`runEntry` 配置），可在断点/单步/寄存器视图观察。
3. 按 `F5` 继续运行；按 `Shift+F5` 停止调试。调试控制台会显示下载与校验进度。
4. 说明：F5 烧录的是当前构建预设对应的 ELF（通常为 Debug，含调试符号），适合验证代码逻辑；需要验证最终 Release 固件时使用 4.3 的独立烧录。

**4.3 方式 B：STM32CubeProgrammer 命令行独立烧录（Release/脱机推荐）**

```powershell
$prog = "$env:LOCALAPPDATA\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe"
# 若本机 Bundle 版本目录不同，按 %LOCALAPPDATA%\stm32cube\bundles\programmer\ 下实际版本调整

# 查看已连接探针/目标
& $prog -l

# 烧录 ELF 并校验 + 复位运行（推荐）
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst

# 或烧录 HEX（地址已包含在 HEX 内）
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.hex -v -rst

# 或烧录 BIN（必须紧跟在文件名后指定 Flash 起始地址 0x08000000）
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.bin 0x08000000 -v -rst

# 连接不稳定时可尝试 connect under reset + 降频（二选一先试 mode=UR）
& $prog -c port=SWD mode=UR freq=1000 -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst

# 只有确认不需要保留芯片内其他数据时才整片擦除
& $prog -c port=SWD -e all
```

- `-w`：写入文件；`-v`：校验；`-rst`：下载完成后复位运行；`-l`：列出探针/目标。
- 不同版本 CLI 参数可能略有差异，执行 `& $prog --help` 查看本机帮助。
- 如果烧录失败：先确认目标供电/BOOT0/SWD 线序，再检查读保护、Flash 写保护、试 `-e all` 全片擦除或降低 SWD 频率（见 7.7）。

**4.4 方式 C：STM32CubeProgrammer 图形界面（可选）**

1. 打开 STM32CubeProgrammer，选择 `ST-LINK`、接口 `SWD`、端口/频率默认 → **Connect**；连接失败可勾选 `Connect under reset` 或降低频率。
2. 进入 **Erasing & Programming**（擦除与编程）页面，选择 `build\Release\STM32G4_FOC_SpeedLoop.elf`（或 `.hex`；选 `.bin` 时起始地址填 `0x08000000`）。
3. 勾选 **Verify programming** 与 **Run after programming**，点击 **Start Programming**，等待进度条完成并显示校验成功。
4. 断开前可执行复位；若需要看运行数据，再按 4.2 启动 F5 调试会话（注意 F5 会重新编译/烧录当前预设 ELF）。

#### 步骤 5：上板验证（连接电机板后）

按 9.7 节与 10.10 节的安全顺序操作；推荐先空载、限流电源、电机可先不接：

| 阶段 | 观察/操作 | 期望结果 |
|---|---|---|
| 上电复位、未启动 | Live Watch 看 `g_dbg_cl_state`；示波器看 PA8/PA9/PA10、PB13/PB14/PB15 | `g_dbg_cl_state=0`（IDLE），PWM 关闭，无异常电流 |
| 检查电源/采样 | 读 `g_dbg_v_bus`；看 `g_currsense.*_offset` | Vbus 与万用表一致；零点约 2048（随运放偏置略有差异） |
| 检查 Hall | 断电或轻载下手动缓慢转电机，观察 `g_dbg_theta`、`g_dbg_speed` | 角度连续（6 扇区 + 外推），速度随转速变化，方向/顺序正确 |
| 按 Button3 启动 | 按 PC13 一次，观察 `g_dbg_cl_state` | `0 → 1(OFFSET_CALIB，约 160 ms) → 2(CHARGE_BOOT，10 ms) → 3(RUN)`；无故障/过流 |
| 空载闭环运行 | 观察 `g_dbg_speed`、`g_dbg_iq_ref`、`g_dbg_id/iq` | 电机平稳起转并接近 `g_speed_ref`（默认 1000 rpm）；`iq_ref` 在 ±3 A 内；无异常发热/异响 |
| 停止 | 再按 Button3 一次 | 状态进入 `STOP`，PWM 关闭；约 400 ms 后回 `IDLE` |
| 异常处理 | 过流/不转/反转/抖动 | 立即按 Button3 或断电；按 9.7 节排查 COMP1 阈值、电流零点、相序、Hall 220° 相位、启动转速 ≥1000 rpm |

- 仅用独立烧录（4.3/4.4）验证时，没有 Live Watch：可通过电机实际启停/转速表/电流表、示波器 PWM 与相电流、或串口输出（USART3 921600-8N1，需在代码中加打印）验证；需要 Live Watch 时再用 4.2 的 F5 调试（Debug ELF）。
- 上传/烧录前确认 ST-Link 与功率地/探头接法安全，避免带电插拔电机线或探头短路。

#### 步骤 6：记录、回滚与提交

```powershell
cd D:\yzhelloworld_github\motor_control_src
git status --short
git diff -- stm32cube_vscode_guide/example/STM32G4_FOC_SpeedLoop
# 确认没有把 build/、.hex/.bin 等生成物纳入跟踪（.gitignore 已忽略 build/）
git add <修改的源码/文档>
git commit -m "描述本次修改与验证结果"
git push origin main
```

- 每次改动后建议保留：`tools/verify_example.ps1` 通过记录、Debug/Release 内存占用、实际测试条件（限流值、母线电压、电机参数）。
- 若要回滚到上一版固件：`git checkout <commit> -- ...` 后重新构建烧录；或直接用之前归档的 `.elf/.hex` 烧录回退。
- 发布固件归档：从 `build/Release/` 取出 `.elf/.hex/.bin` 单独保存（不要依赖 `build/` 长期存在，它可能被清理）。

#### 7.8.1 最短命令清单（PowerShell 速用）

```powershell
# 1) 一键离线编译/索引检查（不烧录）
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide
powershell -ExecutionPolicy Bypass -File tools\verify_example.ps1

# 2) Release 生成 HEX / BIN（先确保 build\Release 已构建）
$gcc = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin"
cd example\STM32G4_FOC_SpeedLoop
& "$gcc\arm-none-eabi-objcopy.exe" -O ihex   build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.hex
& "$gcc\arm-none-eabi-objcopy.exe" -O binary build\Release\STM32G4_FOC_SpeedLoop.elf build\Release\STM32G4_FOC_SpeedLoop.bin

# 3) STM32CubeProgrammer 独立烧录 Release ELF 并复位运行
$prog = "$env:LOCALAPPDATA\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe"
& $prog -c port=SWD -w build\Release\STM32G4_FOC_SpeedLoop.elf -v -rst
```

> 日常开发只要记住：**改代码 → 构建（Debug/Release）→ F5 自动烧录调试（或 CubeProgrammer 烧录 Release）→ Live Watch/上板验证**。构建配置细节见第 5 章，ST-Link/Live Watch 细节见 7.2–7.6 节，电机上板安全与现象判读见 9.7 节与 10.10 节。

### 7.9 DAPLink（CMSIS-DAP）+ OpenOCD 烧录与调试（Windows 可选方案）

> 本手册默认方案是 **ST-Link + STM32Cube 官方扩展**；本节说明另一种常见方案：**DAPLink/CMSIS-DAP 调试器 + OpenOCD**，用于没有 ST-Link、需要低成本/开源探针或希望用 OpenOCD 生态的场景。本工程生成的 `.elf/.hex/.bin` 在两种方案下完全通用。

#### 7.9.1 DAPLink 是开源硬件烧录方案吗？

- **准确说：DAPLink 是 Arm 开源的调试试烧录固件/软件项目（Apache-2.0 许可）**，不是单一型号的硬件产品。它运行在调试器里的“接口 MCU”上，把 USB 转成目标 MCU 的 SWD/JTAG 调试访问，并提供：
  - **CMSIS-DAP** 调试通道（CMSIS-DAPv1 HID / CMSIS-DAPv2 WinUSB 批量传输），可被 OpenOCD、pyOCD、Keil、IAR 等识别；
  - **MSC 拖拽烧录**（部分固件/目标支持：把 `.hex/.bin` 拖进 U 盘）；
  - **CDC 虚拟串口**（调试器兼作 USB-UART）。
- **硬件是否开源取决于具体调试器板卡**：DAPLink 官方与社区有很多参考/衍生硬件，有的原理图/PCB 开源，有的商业 DAPLink 兼容探针只开源/公开固件或完全闭源。若要求“开源硬件”，需要同时确认板卡的原理图/PCB 许可和固件（DAPLink/CMSIS-DAP）来源，不能只看“支持 DAPLink”字样。
- **兼容性**：任何符合 CMSIS-DAP 的 DAPLink 探针都可以用 SWD 连接 STM32G431；OpenOCD 自己负责 STM32G4 的 Flash 编程算法，因此**不要求 DAPLink 固件内置 STM32G4 的拖拽烧录算法**（但用了拖拽烧录功能时才需要固件支持对应目标）。

#### 7.9.2 在 Windows 上用 DAPLink + OpenOCD 烧录/调试 STM32 是否可行？

**可行，但需要自行准备 OpenOCD 配置。** 结论与前提：

- ✅ DAPLink 一般枚举为 **CMSIS-DAP**，OpenOCD 提供 `interface/cmsis-dap.cfg` 驱动（支持 HID 与 USB bulk，取决于固件与 OpenOCD 构建）；
- ✅ OpenOCD 0.12.0 及以上通常包含 `target/stm32g4x.cfg`，支持 STM32G431 的 SWD 调试、Flash 擦写与下载（建议使用较新的 OpenOCD；旧版可能没有 G4 支持）；
- ✅ Windows 上可直接运行 OpenOCD（xPack OpenOCD、官方构建，或复用本机 STM32CubeIDE 自带的 OpenOCD 可执行文件与 scripts），用 CLI 烧录/启 GDB Server，或通过 GDB/VS Code 调试；
- ⚠️ 需要额外配置：OpenOCD 的 `stm32_st_board.cfg`/接口配置、驱动（CMSIS-DAP HID 通常免驱，WinUSB bulk 可能需要 WinUSB 驱动）、以及 VS Code 调试配置（ST 官方扩展虽带 OpenOCD 调试适配器，但本机未捆绑 OpenOCD 二进制，需要自行提供 `openocd`）；
- ⚠️ ST 扩展的 **Live Watch、部分 ST 专属调试/烧录功能** 主要面向 ST-Link；DAPLink + OpenOCD 下建议用 GDB 断点/Watch、串口、DAC/示波器替代，Live Watch 是否可用取决于扩展版本；
- ⚠️ 读保护/选项字节/全片擦除等芯片级操作，优先用 STM32CubeProgrammer；OpenOCD 以 Flash 下载/调试为主；
- ⚠️ 本节方案在当前环境**未连接 DAPLink 硬件实测**（与 ST-Link 上板一样待硬件验证），命令与配置按 OpenOCD 0.12+ 通用语法编写，遇到版本差异按实际 OpenOCD 帮助/配置调整。

#### 7.9.3 硬件接线与 Windows 驱动准备

**SWD 接线（与 ST-Link 相同）：**

| DAPLink 引脚 | 目标板 | 说明 |
|---|---|---|
| SWDIO / DIO | PA13（SWDIO） | 必需；STM32G4 的 SWD 调试引脚，不能被用户代码复用为普通 GPIO |
| SWCLK / CLK | PA14（SWCLK） | 必需 |
| GND | GND | 必需；调试器与目标板共地 |
| VTref / 3V3（电压检测/参考） | 目标 3.3 V | 多数 DAPLink 需要检测目标电压做电平匹配；接目标 3.3 V 逻辑电源，**不要把 5 V 接到 MCU 引脚** |
| NRST（可选） | NRST | 建议连接，便于复位、连接不稳定的目标、低功耗唤醒/connect under reset |
| 3V3 输出（若探针带） | 目标 3.3 V（仅目标不自带供电时） | 避免与外部电源/板载电源互相倒灌；详见具体探针说明 |

- 目标板可以自供电（推荐使用限流电源），DAPLink 只接 SWDIO/SWCLK/GND/VTref/可选 NRST；不要用调试器 3.3 V 给电机功率级供电。
- 上电前确认 3.3 V 逻辑电压正常、SWD 线序正确；电机板首次上电安全步骤见 9.7 节。

**Windows 驱动：**

- **CMSIS-DAPv1（HID）**：通常使用 Windows 内置 HID 驱动，无需额外安装；插上后设备管理器应出现 `USB 输入设备`/HID 复合设备与 DAPLink 的 USB 大容量存储/串口（如果固件开启）。
- **CMSIS-DAPv2（WinUSB bulk）**：固件带 WCID 描述符时 Windows 10/11 可免驱识别；若设备管理器显示未知设备/感叹号，可用 **Zadig** 为该接口安装 WinUSB 驱动（只对调试接口操作，不要乱改其他 USB 设备）。若你的 DAPLink 固件同时提供 v1 HID，优先使用 v1 即可。
- **虚拟串口（CDC）**：仅用于串口日志时需要在设备管理器确认 COM 口（可能需要 mbed/Windows usbser 驱动）；不影响 CMSIS-DAP 调试。
- 插入 DAPLink 后，用 OpenOCD 启动日志确认能否识别 CMSIS-DAP 与目标芯片（见 7.9.5）。

#### 7.9.4 准备 OpenOCD（Windows）

1. 获取 **OpenOCD 0.12.0 或更新的 Windows 构建**（例如 xPack OpenOCD Windows 包），解压后包含：
   - `bin\openocd.exe`
   - `share\openocd\scripts\interface\cmsis-dap.cfg`
   - `share\openocd\scripts\target\stm32g4x.cfg`
2. 将 `bin` 目录加入 PATH（或后续命令中使用 `openocd.exe` 完整路径），验证：

   ```powershell
   openocd --version
   # 预期显示 Open On-Chip Debugger 0.12.0 或更高
   ```

3. **离线备选（若已安装 STM32CubeIDE）**：本机 STM32CubeIDE 安装目录的 `plugins` 下也带有 OpenOCD，例如：
   - 可执行文件：`...\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.externaltools.openocd.win32_*\tools\bin\openocd.exe`
   - scripts：`...\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.debug.openocd_*\resources\openocd\st_scripts\`
   - 若直接使用它，需要在命令行加 `-s "<openocd的scripts目录>"` 让 `source [find ...]` 找到 `.cfg` 文件；它属于旧版 ST 定制 OpenOCD，使用前用 `openocd --version` 确认支持 STM32G4。
4. **VS Code ST 扩展自带的 OpenOCD Debug Adapter（0.18.0）**：当前扩展包已包含 `STM32Cube Debug OpenOCD GDB Server`，但它只是调试适配器，**没有自带 OpenOCD 二进制文件**；必须在 PATH 中提供 `openocd` 或在调试配置中把 `serverExe` 指向 OpenOCD 完整路径。

#### 7.9.5 DAPLink 的 OpenOCD 配置文件

在工程根目录（`example/STM32G4_FOC_SpeedLoop/`）新建 `stm32_st_board.cfg`（ST 官方扩展的 OpenOCD 配置也默认查找/使用该文件名）：

```tcl
# stm32_st_board.cfg —— DAPLink / CMSIS-DAP + STM32G431
source [find interface/cmsis-dap.cfg]
transport select swd

# 目标芯片配置（OpenOCD 0.12+ 自带 stm32g4x.cfg）
source [find target/stm32g4x.cfg]

# 调试时钟（kHz）：不稳时降到 500 或 100
adapter speed 1000

# 若接了 NRST 且需要 connect under reset，可取消下一行注释试：
# reset_config srst_only srst_nogate connect_assert_srst
# 多个 CMSIS-DAP 探针时按 OpenOCD 版本指定序列号（见 interface/cmsis-dap.cfg 注释）：
# adapter serial <你的探针序列号>
```

- 该文件保存后在命令行中直接运行 OpenOCD；`stm32_st_board.cfg` 建议**不要提交到通用仓库**（探针序列号/速度因人而异），或提交模板并忽略本地副本（可在工程 `.gitignore` 加 `stm32_st_board.cfg`）。注意：若工程根目录没有此文件，ST 扩展的 OpenOCD 配置命令会自动生成一个面向 ST-Link 的默认文件，因此使用 DAPLink 时请先放好本文件。
- 只用 CLI 也可给文件取其他名字（如 `openocd_daplink_stm32g4.cfg`），下面的命令替换文件名即可。

#### 7.9.6 命令行测试、烧录与校验（OpenOCD）

**1. 连接测试 / 启动 GDB Server：**

```powershell
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
openocd -f stm32_st_board.cfg
```

观察输出：

- 应出现 `CMSIS-DAP` 设备打开成功信息；
- 应识别 `STM32G4` / `Cortex-M4` / SWD IDCODE，并监听 `3333`（GDB）与 `4444`（Telnet）端口；
- `Ctrl+C` 停止服务；若报找不到 `interface/cmsis-dap.cfg`，给 OpenOCD 加 `-s <scripts目录>`。

**2. 一条命令烧录（下载后校验并复位运行）：**

```powershell
# ELF（推荐：本工程首先生成 build/Debug 或 build/Release）
openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.elf verify reset exit"

# HEX（地址在 HEX 内，无需 offset）
openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.hex verify reset exit"

# BIN（必须指定 Flash 起始地址 0x08000000）
openocd -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.bin 0x08000000 verify reset exit"
```

- `program` 会按 ELF/HEX/BIN 自动执行擦除-写入-校验；`verify` 回读校验；`reset` 复位目标；`exit` 执行完退出。
- 使用 Debug 固件调试时换成 `build/Debug/STM32G4_FOC_SpeedLoop.elf`。
- 若命令窗口不是工程根目录，`-f` 用配置文件绝对路径，`build\...` 也改成绝对路径。
- 使用 STM32CubeIDE 自带 OpenOCD 时示例：

```powershell
$oc = "D:\ST\STM32CubeIDE_2.0.0\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.externaltools.openocd.win32_2.4.300.202509300731\tools\bin\openocd.exe"
$scripts = "D:\ST\STM32CubeIDE_2.0.0\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.debug.openocd_2.3.200.202510310951\resources\openocd\st_scripts"
& $oc -s $scripts -f stm32_st_board.cfg -c "program build/Release/STM32G4_FOC_SpeedLoop.elf verify reset exit"
```

> 路径中的版本号按本机实际 `plugins` 目录调整；优先推荐独立 OpenOCD，避免路径版本依赖。

**3. 擦除/选项字节：** 一般不需要手动擦除（`program` 自动处理）。整片擦除/读保护解除等建议用 STM32CubeProgrammer（`-e all` 或 GUI）或参考所用 OpenOCD 的 `stm32l4x`/`flash` 命令；执行前确认不会破坏芯片内其他数据。

#### 7.9.7 GDB 调试（命令行）

终端 1 启动 OpenOCD 服务并保持运行：

```powershell
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
openocd -f stm32_st_board.cfg
```

终端 2 启动本机 GCC 工具包中的 `arm-none-eabi-gdb.exe` 连接并加载 Debug ELF：

```powershell
$gdb = "$env:LOCALAPPDATA\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin\arm-none-eabi-gdb.exe"
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide\example\STM32G4_FOC_SpeedLoop
& $gdb build\Debug\STM32G4_FOC_SpeedLoop.elf
```

进入 `(gdb)` 交互提示符后执行：

```text
target extended-remote localhost:3333
monitor reset halt
load
monitor reset init
break main
continue
```

常用 GDB 命令：

```text
Ctrl+C                     # 暂停 CPU（在中断/循环中停下来）
info registers             # 查看寄存器
print g_dbg_cl_state       # 查看全局变量（Debug 符号）
print g_dbg_speed
print g_dbg_iq_ref
monitor reset halt         # 复位并暂停
monitor reset run          # 复位后运行
detach                     # 脱离目标
quit                       # 退出 GDB
```

> GDB 调试时可观察 `g_dbg_*`、`g_curr_loop.state`、`g_hall.theta` 等全局变量；若需可视化 IDE 调试，用下一节 VS Code 方案。若 3333 端口被占用，先关闭已有 OpenOCD，或在 OpenOCD 命令加 `-c "gdb_port 3334"` 后在 GDB 中连接 `localhost:3334`。

#### 7.9.8 在 VS Code 中使用 OpenOCD 调试（ST 官方扩展）

1. 确认 `openocd` 已在 PATH（见 7.9.4）；若不想改 PATH，在下一步生成的 `launch.json` 中把 `"serverExe": "openocd"` 改为 OpenOCD 的完整路径（JSON 中反斜杠写成 `\\`）。
2. 确认工程根目录已有 7.9.5 的 `stm32_st_board.cfg`（DAPLink 配置，避免扩展自动生成 ST-Link 配置）。
3. 打开运行与调试视图（`Ctrl+Shift+D`）→ 点击齿轮/“添加配置” → 选择 **`STM32Cube: STM32 Launch OpenOCD GDB Server`**。扩展会生成一份 `launch.json` 配置，包含：
   - `type: "stgdbtarget"`（ST 扩展 OpenOCD 调试适配器）；
   - `preBuild`（每次 F5 先构建最新 ELF）；
   - `serverExe: "openocd"`；
   - `serverParameters` 使用 `-f stm32_st_board.cfg`（通过扩展命令解析）与 GDB 端口 `3333`、`runEntry: "main"`；
   - `imagesAndSymbols` 指向当前项目 ELF。
4. 按 `F5` 启动：构建 → 启动 OpenOCD → 连接目标 → 停在 `main`；随后可单步、断点、变量/Watch、调用栈、寄存器视图（与 ST-Link 调试界面一致程度取决于扩展版本）。
5. 若扩展报 OpenOCD 脚本路径/bundle 缺失（本机扩展未安装 `openocd-script` bundle 时可能发生），可将该配置的 `serverParameters` 简化为：

   ```json
   "serverExe": "C:\\tools\\openocd\\bin\\openocd.exe",
   "serverParameters": ["-f", "stm32_st_board.cfg"]
   ```

   或直接使用 7.9.6/7.9.7 的 OpenOCD + GDB 命令行流程。
6. **Live Watch 提示**：ST 扩展的 Live Watch 主要针对 ST-Link 优化，OpenOCD 下可能不可用/刷新受限；请优先使用断点、Variables/Watch、串口（USART3 921600-8N1）或 DAC1/示波器观察；`g_dbg_*` 变量在 Debug 构建下仍可被 GDB 读取。
7. 可选：也可使用社区 **Cortex-Debug** 扩展（`marus25.cortex-debug`）的 `openocd` servertype 调试；本工程默认扩展清单未包含它，按需自行安装配置。

#### 7.9.9 ST-Link 与 DAPLink + OpenOCD 对比

- **许可/开放性**
  - ST-Link + ST 官方扩展（本手册默认）：ST 探针硬件闭源、驱动/工具免费
  - DAPLink + OpenOCD（可选）：DAPLink 固件 Apache-2.0 开源；硬件是否开源看具体板卡；OpenOCD GPLv2+ 开源
- **成本/获取**
  - ST-Link + ST 官方扩展（本手册默认）：板载或官方 ST-Link
  - DAPLink + OpenOCD（可选）：低价 DAPLink/CMSIS-DAP 探针选择多，注意质量与电平
- **Windows 驱动**
  - ST-Link + ST 官方扩展（本手册默认）：安装 ST-Link USB 驱动（或板载 ST-Link 免驱方案）
  - DAPLink + OpenOCD（可选）：CMSIS-DAP v1 HID 通常免驱；v2 可能需 WinUSB/Zadig
- **与当前工程集成**
  - ST-Link + ST 官方扩展（本手册默认）：F5 一键构建+烧录+停止在 main，Live Watch、调试配置开箱即用
  - DAPLink + OpenOCD（可选）：需准备 OpenOCD + `stm32_st_board.cfg`；ST 扩展 OpenOCD 适配器或 GDB/Cortex-Debug；Live Watch 可能受限
- **烧录方式**
  - ST-Link + ST 官方扩展（本手册默认）：F5 或 STM32CubeProgrammer（ELF/HEX/BIN）
  - DAPLink + OpenOCD（可选）：OpenOCD `program ... verify reset exit`（ELF/HEX/BIN 均可）
- **拖拽烧录**
  - ST-Link + ST 官方扩展（本手册默认）：ST-Link 无 MSC 拖拽（用 CubeProgrammer）
  - DAPLink + OpenOCD（可选）：DAPLink 若固件支持目标则可拖拽 `.hex/.bin`；OpenOCD 不依赖此功能
- **调试能力**
  - ST-Link + ST 官方扩展（本手册默认）：断点、Live Watch、寄存器、SWO/故障分析等 ST 官方集成最完整
  - DAPLink + OpenOCD（可选）：SWD 断点、GDB 变量/寄存器、OpenOCD 日志；高级 ST 专属功能支持视扩展/工具
- **推荐场景**
  - ST-Link + ST 官方扩展（本手册默认）：日常开发、按本手册照做、需要 Live Watch/一键调试
  - DAPLink + OpenOCD（可选）：无 ST-Link、追求开源/低成本探针、熟悉 OpenOCD/GDB、量产/多探针环境

#### 7.9.10 DAPLink + OpenOCD 常见问题

- **OpenOCD 报找不到 `interface/cmsis-dap.cfg` / `target/stm32g4x.cfg`**
  - 可能原因：OpenOCD scripts 未安装完整或未指定 `-s`
  - 解决：使用含 `share/openocd/scripts` 的完整发行包；或加 `-s "<scripts目录>"`
- **找不到 CMSIS-DAP 设备**
  - 可能原因：HID/WinUSB 驱动异常、USB 线只充电、探针固件不是 CMSIS-DAP
  - 解决：换数据线/USB 口；设备管理器检查；v2 用 Zadig 装 WinUSB 或切 v1 HID 固件；确认探针固件为 DAPLink/CMSIS-DAP
- **识别探针但连不上目标（`init mode failed` / `Cannot connect`）**
  - 可能原因：目标未供电、SWDIO/SWCLK 接反、GND 未共地、VTref 未接、PA13/14 被复用、BOOT0 异常
  - 解决：检查供电与接线；接 VTref/NRST；降速 `adapter speed 500`；接 NRST 后试 `reset_config srst_only srst_nogate connect_assert_srst`
- **多个 DAPLink 时连错探针**
  - 可能原因：OpenOCD 选到第一个 CMSIS-DAP
  - 解决：只插一个探针，或在 `stm32_st_board.cfg` 指定序列号（按 OpenOCD 版本语法 `adapter serial` / `cmsis_dap_serial`）
- **Flash 下载/校验失败**
  - 可能原因：读保护/写保护、供电不足、SWD 时钟过快、Option Bytes 异常
  - 解决：用 STM32CubeProgrammer 检查读保护/全片擦除；降低 `adapter speed`；确认 3.3 V 与驱动电源稳定
- **OpenOCD 版本过旧没有 `stm32g4x.cfg`**
  - 可能原因：系统默认 OpenOCD 太老
  - 解决：升级到 0.12.0+，或复用 STM32CubeIDE 自带 OpenOCD 并指定 `-s` scripts 路径
- **`openocd` 无法启动/端口占用**
  - 可能原因：已有 OpenOCD/ST-Link GDB Server 占用 `3333`/`4444`/`6666`
  - 解决：关闭冲突进程；或给 OpenOCD 加 `-c "gdb_port 3334"`（同时改 GDB 连接端口）
- **VS Code OpenOCD 配置报脚本/bundle 路径错误**
  - 可能原因：ST 扩展 OpenOCD 适配器需要 OpenOCD 二进制与脚本路径
  - 解决：确认 PATH 中 `openocd` 可用；把 `launch.json` 的 `serverExe` 改为绝对路径、`serverParameters` 简化为 `["-f","stm32_st_board.cfg"]`；或先用命令行 GDB 方案
- **DAPLink 拖拽烧录不识别目标**
  - 可能原因：DAPLink 固件未包含 STM32G4 拖拽算法或仅提供 CMSIS-DAP 接口
  - 解决：改用 OpenOCD 烧录（不需要 DAPLink 拖拽算法）；确认固件版本/目标支持
- **调试能暂停但 Live Watch 不更新**
  - 可能原因：该功能依赖 ST-Link 专属轮询，OpenOCD 下支持有限
  - 解决：用断点/GDB Watch、串口日志、DAC/示波器观测；需要完整 Live Watch 时换回 ST-Link

---

## 8. 串口、日志与其他观测手段

### 8.1 Serial Monitor 串口监视器

扩展依赖 **Web and Desktop Serial Monitor**（本机 2.0.0），在 VS Code 内即可收发串口，不必再开第三方串口助手。

**实例工程串口参数**：

- 外设：USART3（PB10 TX / PB11 RX），921600-8N1，无硬件流控；
- 物理连接：使用板载 USB-TTL 或 ST-Link 的虚拟串口（具体 COM 口以设备管理器为准）；
- `printf` 重定向：`main.c` 中 `fputc()` 直接写 `USART3->TDR`（阻塞等待 TXE），可配合 `printf()` 输出调试信息；注意不要在 10 kHz 中断中调用 `printf`（阻塞且慢），中断里只置标志位或写环形缓冲，主循环/低频任务打印；
- 需要打印浮点数时，在根 `CMakeLists.txt` 链接选项加 `-u _printf_float`（newlib-nano 默认不带浮点 printf，会增加 Flash 占用）；当前实例工程未使用 printf 浮点，故未加。

**打开步骤**：

1. 命令面板执行 `Serial Monitor: Focus on Serial Monitor View`（或点击底部/侧栏的 Serial Monitor 图标）；
2. 选择端口（COMx）、波特率 921600、数据位 8、校验 None、停止位 1、无流控 → Connect；
3. 打开时间戳/换行符显示，发送区可选择文本/HEX；
4. 若端口列表为空：检查驱动、USB 线、目标板供电；ST-Link VCP 需要 ST-Link 支持虚拟串口型号并安装驱动。

### 8.2 用 DAC / 示波器观测内部变量

- 实例工程启动时已把 `DAC1_CH1`（PA4）启动，可在代码中把需要观察的变量（如 `g_dbg_iq`、`g_dbg_theta`）换算成 12-bit 值写入：

```c
HAL_DAC_SetValue(&hdac1, DAC_CHANNEL_1, DAC_ALIGN_12B_R, (uint32_t)value);
```

用示波器观察 PA4 即可近似看到控制环波形（受 DAC 更新速率与 12-bit 限制，适合低频/趋势观察）。注意旧代码 `DAC3` 被 COMP1 用作内部阈值（约 3000 ≈ 2.4 V），不要占用。
- 关键硬件测试点：
  - 三相 PWM：PA8/PA9/PA10（上桥）、PB13/PB14/PB15（下桥）与 FD6288T 输出 GHS/GLS；
  - 电流采样：PA2（OPAMP1 输出 A 相）、PA6（OPAMP2 输出 B 相）、PB1（OPAMP3 输出 C 相 / COMP1 输入）；
  - 母线电压分压：PA0（ADC2_IN1）；
  - Hall：PB8/PB7/PB6（上拉后的 Hall 信号）；
  - SWD：PA13/PA14；串口：PB10/PB11。
- 使用示波器时注意探头接地夹位置与强电隔离，避免短路功率地。

### 8.3 日志与版本管理建议

- 关键事件（状态切换、故障码、校准偏移）用轻量日志/串口输出；在高速中断中只更新变量，用 Live Watch 或主循环打印。
- 用 Git 管理工程：提交 `.ioc`、`User/`、`Core/`、`Drivers/`（若启用 Middleware 也一并提交）、`cmake/`、`CMakeLists.txt`、`CMakePresets.json`、`.vscode/`、`.settings/`、启动/链接文件；忽略 `build/`（示例 `.gitignore` 已配置）。
- 修改外设或参数后记录提交信息（如 “修改 TIM1 死区为 200”），便于回退与对比。

---

## 9. 实例工程详解：从零实现的 FOC 速度环

### 9.1 工程来源与从零构建结果

**来源边界（重要）**：

- 旧工程 `E:\stm32_src\STM32G4_FOC_SpeedLoop_2` 只是 CubeMX 生成的 CMake 外设骨架（`main.c` 初始化外设后为空循环，没有 FOC 应用代码）。它在本项目中**仅作为硬件外设参数与 FOC 规格参考**（引脚、时钟频率、TIM/ADC/OPAMP/COMP 配置、PI 参数、220° 相位补偿、2 对极等），**没有复制其 `.ioc`、`Core/`、`Drivers/`、`cmake/` 或 CMakeLists 文件**。
- 实例工程 `example/STM32G4_FOC_SpeedLoop` 是**在当前 VS Code + STM32Cube 官方环境中从零构建**出来的：
  1. **CubeMX 6.18.1 新建空 MCU 工程**：`File → New Project → STM32G431CBUx / UFQFPN48`，生成全新的 `STM32G4_FOC_SpeedLoop.ioc`（`MxCube.Version=6.18.1`、`MxDb.Version=DB.6.0.181`、`FirmwarePackage=STM32Cube FW_G4 V1.6.3`）；
  2. **从零配置外设**：按第 10.3–10.4 节逐项配置 RCC/SYS/Clock、TIM1、TIM4、ADC1/ADC2、OPAMP1-3、COMP1、DAC1/DAC3、USART3+DMA、FDCAN1、GPIO/EXTI、NVIC；
  3. **CubeMX 生成 CMake 工程**：Project Manager 设置 `Toolchain=CMake`、`Compiler=GCC`、`Keep User Code`、Advanced 结构 → `GENERATE CODE`，重新生成全部 `Core/`、`Drivers/`、`cmake/`、`CMakeLists.txt`、`CMakePresets.json`、启动文件与链接脚本（新文件尺寸/内容与旧工程不同，例如新生成器把外设时钟配置放在各 `HAL_*_MspInit()` 中）；
  4. **VS Code 中从零编写算法模块**：在 `User/Inc/` 新建 9 个 header-only 纯 C 模块（`math_utils.h`、`pi_controller.h`、`foc_transforms.h`、`svpwm.h`、`hall_sensor.h`、`current_sense.h`、`motor_driver.h`、`speed_loop.h`、`current_loop.h`），代码与注释均为本次按算法公式重新编写，去除了旧注释里的 16 kHz/20 kHz 等过时描述；
  5. **在 USER CODE 安全区实现应用**：`Core/Src/main.c` 的 `USER CODE` 区实现初始化、`foc_high_freq_task()`、`medium_freq_task()` 与各 HAL 回调；`Core/Src/stm32g4xx_it.c` 的 `SysTick_Handler` 调用中频任务；
  6. **VS Code / 扩展配置与验证**：新建 `.vscode/settings.json`、`launch.json`、`extensions.json`、`.clangd`、`.settings/` Bundle 锁定与 `.gitignore`；完成 Debug/Release 构建、Build Analyzer、clangd 检查与一键复验脚本；
  7. **未启用 X-CUBE-ALGOBUILD**：因此新工程没有 `Middlewares/` 目录，FOC 代码的 `sinf/cosf/fmodf` 仅依赖 GCC `libm`（根 `CMakeLists.txt` 链接 `m`）。需要 DSP 库时可在 CubeMX 中再添加。

> 全流程的详细图文步骤（每一步在哪个界面点什么、填什么、如何验证）见 **[第 10 章：从零构建实例工程图文实录](#10-从零构建实例工程图文步骤实录)**。删除整个 `example/STM32G4_FOC_SpeedLoop` 后，按第 10 章可重新得到同款工程。

- **`.ioc` 文件**
  - 旧工程 `_2`（仅作参考规格）：`STM32G4_GPIO.ioc`（CubeMX 6.3.0 标记 / FW_G4 V1.4.0）
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：**新文件** `STM32G4_FOC_SpeedLoop.ioc`（CubeMX 6.18.1 / FW_G4 V1.6.3，从空 MCU 工程配置）
- **生成代码来源**
  - 旧工程 `_2`（仅作参考规格）：旧工程历史生成
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：**CubeMX 6.18.1 从空工程首次生成**（`Core/`、`Drivers/`、`cmake/`、启动/链接文件全部重新生成）
- **CMSIS-DSP / Middlewares**
  - 旧工程 `_2`（仅作参考规格）：含 `Middlewares/ST/ARM/DSP`（X-CUBE-ALGOBUILD 1.3.0）
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：**不含 Middlewares**（未启用 X-CUBE-ALGOBUILD；数学库用 `m`）
- **外设配置**
  - 旧工程 `_2`（仅作参考规格）：TIM1/TIM4/ADC1-2/OPAMP1-3/COMP1/DAC1&DAC3/USART3+DMA/FDCAN1/GPIO/NVIC
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：功能等价；按第 10 章在 CubeMX 中逐项配置（生成器将外设时钟配置放在 `HAL_*_MspInit()`）
- **应用代码**
  - 旧工程 `_2`（仅作参考规格）：无（`main.c` 空 `while(1)`）
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：从零实现完整 FOC 速度环（10 kHz 电流环 + 1 kHz 速度环 + Hall + 状态机）
- **算法模块**
  - 旧工程 `_2`（仅作参考规格）：无
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：`User/Inc/` 下 9 个从零编写的 header-only 模块（无旧注释残留）
- **构建系统**
  - 旧工程 `_2`（仅作参考规格）：原 CMake 骨架
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：CubeMX 6.18.1 新生成 CMake 骨架 + 根 `CMakeLists.txt` 加 `User/Inc` 与 `m`
- **调试/离线配置**
  - 旧工程 `_2`（仅作参考规格）：无 launch.json
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：`.vscode/launch.json`（ST-Link + Live Watch）、`.vscode/settings.json`、`.settings/` 6 个 Bundle 锁定
- **构建结果（本机）**
  - 旧工程 `_2`（仅作参考规格）：—
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：Debug：RAM 3240 B（9.89%），FLASH 53100 B（40.51%）；Release：RAM 3240 B（9.89%），FLASH 29892 B（22.81%），0 警告
- **文档**
  - 旧工程 `_2`（仅作参考规格）：无
  - 实例工程 `example/STM32G4_FOC_SpeedLoop`（从零构建）：README + 本手册（含第 10 章从零实录）+ 速查卡 + 示意图

![图 16 实例工程结构](images/fig16.png)

*图 16：从零构建后的实例工程目录导航（CubeMX 生成文件 / 用户维护模块 / VS Code 配置 / 构建输出的边界）。*

### 9.2 工程目录与文件作用（当前工程）

> 工程根目录：`example/STM32G4_FOC_SpeedLoop/`。本节说明**当前从零构建实例工程**中每个目录、每个文件的作用与维护归属；目录导航示意图见 9.1 节图 16。

#### 9.2.1 目录总览

```text
STM32G4_FOC_SpeedLoop/
├─ STM32G4_FOC_SpeedLoop.ioc     # CubeMX 工程配置（外设/时钟/NVIC/工程管理）
├─ .mxproject                    # CubeMX 内部工程索引/缓存
├─ CMakeLists.txt                # 用户可维护的 CMake 顶层入口
├─ CMakePresets.json             # Debug/Release 预设（Ninja + 工具链文件）
├─ startup_stm32g431xx.s         # GCC 启动文件与中断向量表
├─ STM32G431xx_FLASH.ld          # GCC 链接脚本（128 KB Flash / 32 KB RAM）
├─ .clangd                       # clangd 编译数据库路径配置
├─ .gitignore                    # 忽略 build/、mx.scratch/ 等本地产物
├─ README.md                     # 工程说明、硬件对照、构建与调试入口
├─ Core/                         # CubeMX 生成的芯片初始化与外设驱动胶水层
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
├─ .settings/                    # STM32Cube 扩展工程元数据与 Bundle 版本锁定
└─ build/                        # 构建输出（自动生成、不入库；Debug/Release 分目录）
```

#### 9.2.2 根目录文件

- **`STM32G4_FOC_SpeedLoop.ioc`**
  - 作用：CubeMX 6.18.1 工程配置：MCU 型号、引脚、RCC/SYS/时钟、TIM/ADC/OPAMP/COMP/DAC/USART/FDCAN、NVIC、Project Manager（CMake/GCC/FW_G4 V1.6.3）
  - 维护方式：在 CubeMX 中修改后重新生成；不要手改
- **`.mxproject`**
  - 作用：CubeMX 内部索引/缓存：记录生成文件列表、头文件路径、工具链与包信息，供 CubeMX 增量生成使用
  - 维护方式：CubeMX 自动维护，不要手改
- **`CMakeLists.txt`**
  - 作用：顶层 CMake 工程入口：工程名、C11、使能 ASM/C、`add_subdirectory(cmake/stm32cubemx)`、添加 `User/Inc` 头文件路径、链接 `stm32cubemx` 与 `m`
  - 维护方式：用户可维护的唯一 CMake 配置入口（新增 `User/Src/*.c` 时在此加 `target_sources`）
- **`CMakePresets.json`**
  - 作用：CMake 预设：隐藏 `default` 预设使用 Ninja、`build/${presetName}` 与 `cmake/gcc-arm-none-eabi.cmake`；提供 `Debug` / `Release` 配置与构建预设
  - 维护方式：一般不改；VS Code CMake Tools 与 `cube-cmake --preset` 读取它
- **`startup_stm32g431xx.s`**
  - 作用：GCC 汇编启动文件：定义栈顶 `_estack`、中断向量表、`Reset_Handler`（调用 `SystemInit`、`__libc_init_array`、`main`）及弱符号异常处理入口
  - 维护方式：CubeMX 生成；不要手改
- **`STM32G431xx_FLASH.ld`**
  - 作用：GCC 链接脚本：FLASH 128 KB @ `0x08000000`、RAM 32 KB @ `0x20000000`；定义 `.isr_vector/.text/.rodata/.data/.bss`、`_estack`、`_Min_Heap_Size=0x200`、`_Min_Stack_Size=0x400`
  - 维护方式：CubeMX 生成；不要手改
- **`.clangd`**
  - 作用：clangd 配置：`CompileFlags.CompilationDatabase: build/Debug`，指定从 Debug 构建生成的 `compile_commands.json` 读取编译参数
  - 维护方式：用户配置；切换默认索引预设时可改
- **`.gitignore`**
  - 作用：工程级忽略规则：忽略 `build`、`mx.scratch`、`*.launch`，保留 `.settings` / `.vscode`（共享配置）
  - 维护方式：用户维护
- **`README.md`**
  - 作用：本实例工程说明：来源边界、硬件对照、控制架构、目录与文件作用、构建/调试步骤、修改约定与验证记录
  - 维护方式：用户维护；随工程更新

#### 9.2.3 `Core/Inc/`：外设声明与全局配置头文件

- **`main.h`**：包含 `stm32g4xx_hal.h`；定义按键/引脚标签宏（`Button1/2/3_Pin` 对应 PC10/PC11/PC13，`LED1/2_Pin` 对应 PC6/PC4，以及对应 GPIO 端口/EXTI 通道）；声明 `Error_Handler()`
- **`adc.h`**：声明 ADC 句柄 `hadc1`、`hadc2` 及 `MX_ADC1_Init()` / `MX_ADC2_Init()`
- **`comp.h`**：声明比较器句柄 `hcomp1` 及 `MX_COMP1_Init()`
- **`dac.h`**：声明 DAC 句柄 `hdac1`、`hdac3` 及 `MX_DAC1_Init()` / `MX_DAC3_Init()`
- **`dma.h`**：声明 `MX_DMA_Init()`（DMA/DMAMUX 时钟与中断初始化；DMA 句柄定义在 `usart.c`）
- **`fdcan.h`**：声明 FDCAN 句柄 `hfdcan1` 及 `MX_FDCAN1_Init()`
- **`gpio.h`**：声明 `MX_GPIO_Init()`（LED、按键 EXTI 与 GPIO 时钟初始化）
- **`opamp.h`**：声明运放句柄 `hopamp1/2/3` 及 `MX_OPAMP1/2/3_Init()`
- **`stm32g4xx_hal_conf.h`**：HAL 配置头：启用所需 HAL 模块宏、`HSE_VALUE=24000000UL`、`TICK_INT_PRIORITY=15UL`、`USE_RTOS=0`、断言/回调注册等编译开关
- **`stm32g4xx_it.h`**：声明 Cortex-M 异常处理函数与各外设 IRQHandler 原型（`SysTick_Handler`、`ADC1_2_IRQHandler`、`TIM4_IRQHandler` 等）
- **`tim.h`**：声明 TIM 句柄 `htim1`、`htim4` 及 `MX_TIM1_Init()` / `MX_TIM4_Init()`
- **`usart.h`**：声明串口句柄 `huart3` 及 `MX_USART3_UART_Init()`

#### 9.2.4 `Core/Src/`：CubeMX 生成的初始化、应用与中断入口

- **`main.c`**
  - 作用：主程序：`HAL_Init()`、`SystemClock_Config()`、14 个 `MX_*_Init()` 调用；`USER CODE` 区实现 FOC 参数/全局变量/模块实例、外设启动顺序、`foc_high_freq_task()`、`medium_freq_task()`、ADC 注入完成回调、TIM4 Hall 捕获回调、按键 EXTI 回调、`fputc()`；主循环为空闲 `while(1)`
  - 是否含用户代码：**是**（核心应用逻辑都在 USER CODE 区）
- **`adc.c`**
  - 作用：`MX_ADC1_Init()` 配置注入组 rank1/rank2（PA2/ADC1_IN3、PB1/ADC1_IN12）与规则通道（PB12/IN11）；`MX_ADC2_Init()` 配置注入组（PA6/ADC2_IN3）与规则通道（PA0/IN1）；`HAL_ADC_MspInit()` 配置 ADC12 时钟源（SYSCLK）、模拟 GPIO 与 `ADC1_2_IRQn` 优先级 0
  - 是否含用户代码：否（生成代码）
- **`comp.c`**
  - 作用：`MX_COMP1_Init()`：正输入 PB1/IO2、负输入内部 DAC3_CH1、无磁滞、上升沿中断；`HAL_COMP_MspInit()` 配置 PB1 模拟输入与 `COMP1_2_3_IRQn` 优先级 0
  - 是否含用户代码：否
- **`dac.c`**
  - 作用：`MX_DAC1_Init()`（PA4 外部输出，调试用）与 `MX_DAC3_Init()`（内部连接，供 COMP1 阈值）；`HAL_DAC_MspInit()` 使能 DAC1/DAC3 时钟与 PA4 模拟引脚
  - 是否含用户代码：否
- **`dma.c`**
  - 作用：`MX_DMA_Init()`：使能 DMAMUX1 与 DMA1 时钟，配置 `DMA1_Channel1_IRQn` 优先级 0
  - 是否含用户代码：否
- **`fdcan.c`**
  - 作用：`MX_FDCAN1_Init()`：FDCAN1 Classic 模式 500 kbps（Prescaler=20、Seg1=10、Seg2=5、SJW=1），PA11/PA12 AF9；`HAL_FDCAN_MspInit()` 设置 PCLK1 时钟源与 `FDCAN1_IT0_IRQn` 优先级 2；当前仅初始化、未收发
  - 是否含用户代码：否
- **`gpio.c`**
  - 作用：`MX_GPIO_Init()`：使能 GPIOC/A/B/F 时钟；PC4/PC6 推挽输出 LED（默认低）；PC13/PC10/PC11 上升沿 EXTI（无上下拉）；`EXTI15_10_IRQn` 优先级 3
  - 是否含用户代码：否
- **`opamp.c`**
  - 作用：`MX_OPAMP1/2/3_Init()`：三个片内运放独立模式、正常速度、工厂修调，分别连接三相电流采样电路引脚；`HAL_OPAMP_MspInit()` 配置模拟 GPIO
  - 是否含用户代码：否
- **`stm32g4xx_hal_msp.c`**
  - 作用：全局 `HAL_MspInit()`：使能 SYSCFG、PWR 时钟，并关闭 UCPD 死电池引脚内部上拉
  - 是否含用户代码：否
- **`stm32g4xx_it.c`**
  - 作用：异常与外设中断入口：HardFault 等异常；`SysTick_Handler()` 调用 `HAL_IncTick()` 和 `medium_freq_task()`；`DMA1_Channel1/ADC1_2/FDCAN1_IT0/TIM1_BRK_TIM15/TIM1_UP_TIM16/TIM1_CC/TIM4/USART3/EXTI15_10/COMP1_2_3` 各 IRQHandler 调用对应 HAL 处理函数
  - 是否含用户代码：**是**（USER CODE 仅增加 `medium_freq_task()` 声明与 1 kHz 调用）
- **`syscalls.c`**
  - 作用：newlib/Picolibc 最小系统调用桩：`_write/_read/_close/_fstat/_isatty/_lseek/_open/_wait/_unlink/_times/_stat/_link/_fork/_execve` 等；提供弱 `__io_putchar/__io_getchar`，并兼容 Picolibc
  - 是否含用户代码：否（生成代码；`printf` 字符输出实际由 `main.c` 的 `fputc()` 重定向到 USART3）
- **`sysmem.c`**
  - 作用：newlib/Picolibc 堆管理 `_sbrk()`：在 `_end` 与 `_estack - _Min_Stack_Size` 之间分配堆并做溢出保护；当前工程无动态内存分配
  - 是否含用户代码：否
- **`system_stm32g4xx.c`**
  - 作用：CMSIS 系统初始化：`SystemInit()` 设置向量表并在 `__FPU_PRESENT && __FPU_USED` 时开启 FPU CP10/CP11；`SystemCoreClockUpdate()` 与 `SystemCoreClock=160000000`
  - 是否含用户代码：否
- **`tim.c`**
  - 作用：`MX_TIM1_Init()`：中心对齐 1、PSC=0、ARR=7999、重复计数 1、CH1-3 PWM1 互补输出、CH4 PWM2（CCR4=7998）经 TRGO=OC4REF 触发 ADC、死区 120、BRK 来自 COMP1，并配置 TIM1 相关 GPIO/NVIC；`MX_TIM4_Init()`：PSC=49（3.2 MHz）、ARR=65535、Hall 接口模式、IC1 滤波 15、PB6/7/8 AF2、`TIM4_IRQn` 优先级 1
  - 是否含用户代码：否
- **`usart.c`**
  - 作用：`MX_USART3_UART_Init()`：USART3 921600-8N1、FIFO 阈值设置、PB10/PB11 AF7；`HAL_UART_MspInit()` 设置 USART3 时钟源 PCLK1、`hdma_usart3_tx`（DMA1_Channel1）及 `USART3_IRQn` 优先级 2
  - 是否含用户代码：否

#### 9.2.5 `User/`：用户维护的 FOC 算法模块

`User/` 是**用户代码区**，CubeMX 重新生成代码不会触碰。当前 `User/Inc/` 含 9 个 header-only 纯 C 模块（`static inline`，不生成独立 `.o`；核心算法不依赖 HAL，仅 `motor_driver.h` 包含 `tim.h` 使用 HAL 句柄）。`User/Src/` 当前不存在；新增 `.c` 时创建该目录并在根 `CMakeLists.txt` 的 `target_sources()` 中加入。

- **`User/Inc/math_utils.h`**
  - 作用 / 主要 API：通用数学工具：`FOC_PI/FOC_2PI/FOC_RAD2DEG/FOC_DEG2RAD`、`wrap_2pi()`、`wrap_pi()`、`fsign()`、`fclamp()`、`saturate_with_deadzone()`、`rising_edge_detect()`、`lowpass_lpf()`
  - 依赖：`<math.h>`、`<stdint.h>`
- **`User/Inc/pi_controller.h`**
  - 作用 / 主要 API：通用离散 PI：`pi_ctrl_t`、`pi_ctrl_init/reset/set_limit/step/step_ts`；输出饱和时按超调量与积分方向判断是否冻结积分（条件积分抗饱和）
  - 依赖：`math_utils.h`
- **`User/Inc/foc_transforms.h`**
  - 作用 / 主要 API：FOC 坐标变换：`clark_transform()`（等幅值 Clarke）、`park_transform()`、`inv_park_transform()`、`inv_park_transform_ptr()` 及 `ab_vec_t/dq_vec_t/abc_vec_t` 类型
  - 依赖：`<math.h>`
- **`User/Inc/svpwm.h`**
  - 作用 / 主要 API：共模（零序）注入 SVPWM：`svpwm_gen_t`、`svpwm_init()`、`svpwm_generate()`；`v_bus<1 V` 输出 50% 安全占空比，三相比较值限幅到 `[0, pwm_period]`
  - 依赖：`math_utils.h`
- **`User/Inc/hall_sensor.h`**
  - 作用 / 主要 API：Hall 转子位置/速度估算：`hall_sensor_t`、`hall_sensor_init()`、`hall_sensor_update()`（扇区表 `0x05/04/06/02/03/01`、220° 补偿、电转速公式、α=0.3 低通、每 FOC 周期角度增量）、`hall_sensor_interpolate()`（角度外推）及读取辅助函数
  - 依赖：`math_utils.h`
- **`User/Inc/current_sense.h`**
  - 作用 / 主要 API：电流采样与换算：`current_sensor_t`、`current_sensor_init()`、`current_sensor_calibrate()`（10 点小样本辅助校准，主流程未用）、`current_sensor_convert()`、`vbus_convert()`、`current_sensor_reset/is_calibrated()`
  - 依赖：`<stdint.h>`
- **`User/Inc/motor_driver.h`**
  - 作用 / 主要 API：TIM1 三相 PWM 适配层：`motor_pwm_start()`（三相互补启动）、`motor_pwm_stop()`、`motor_pwm_lowside_on()`（CCR=0 下桥臂导通给自举电容充电）、`motor_pwm_set_duty()`、`motor_pwm_set_safe()`
  - 依赖：`tim.h` / STM32 HAL
- **`User/Inc/speed_loop.h`**
  - 作用 / 主要 API：1 kHz 转速环：`speed_loop_t`、`speed_loop_init()`（Kp=0.003389、Ki=0.00144、±3 A、Ts=1 ms）、`speed_loop_run()`、`speed_loop_run_ts()`、`speed_loop_reset()`、`speed_loop_get_iq_ref()`
  - 依赖：`pi_controller.h`
- **`User/Inc/current_loop.h`**
  - 作用 / 主要 API：10 kHz 电流环 + 状态机：`current_loop_t`；`current_loop_init()`（Id/Iq PI Kp=0.26、Ki=35.0、±12.47 V、Ts=0.1 ms，SVPWM 周期 8000）、`current_loop_calib_sample()`（1600 点零偏平均）、`current_loop_state_machine()`（7 状态迁移）、`current_loop_run()`（Clarke→Park→Id/Iq PI→反 Park→SVPWM）、`current_loop_get_pwm/get_calib/get_state/get_fault/state_name`
  - 依赖：`foc_transforms.h`、`pi_controller.h`、`svpwm.h`、`math_utils.h`
- **`User/README.md`**
  - 作用 / 主要 API：模块目录说明、模块依赖图、新增 `.c` 与修改 CMake 的约定
  - 依赖：—

#### 9.2.6 `Drivers/`：ST 官方 CMSIS 与 HAL/LL 库

`Drivers/` 全部由 CubeMX 从 STM32Cube FW_G4 V1.6.3 固件包复制生成，仅供编译链接，**不要手改**；参与编译的具体文件由 `cmake/stm32cubemx/CMakeLists.txt` 决定。

- **`Drivers/CMSIS/Include/`**：ARM CMSIS 内核头文件：`core_cm4.h`（Cortex-M4 内核寄存器/NVIC/SysTick/FPU 内联函数）、`cmsis_compiler.h`、`cmsis_gcc.h`（GCC 编译器适配）、`cmsis_version.h`、`mpu_armv7.h`；其余 `core_cm0/1/3/7/23/33/35p`、`core_sc000/300`、`core_armv8*` 等为随包附带的其他内核兼容头，当前工程不参与编译（只使用 `core_cm4.h` 路径）
- **`Drivers/CMSIS/Device/ST/STM32G4xx/Include/`**：STM32G4 器件头文件：`stm32g431xx.h`（寄存器地址、中断号、`__FPU_PRESENT=1` 等）、`stm32g4xx.h`（器件族选择）、`system_stm32g4xx.h`（`SystemInit()`/`SystemCoreClock` 声明）；同目录 `LICENSE.txt` 为 ST 许可
- **`Drivers/STM32G4xx_HAL_Driver/Inc/`**：HAL/LL 公共与模块头文件：`stm32g4xx_hal.h`、`stm32g4xx_hal_def.h`；当前启用模块头：`stm32g4xx_hal_adc(_ex).h`、`hal_comp.h`、`hal_cortex.h`、`hal_dac(_ex).h`、`hal_dma(_ex).h`、`hal_exti.h`、`hal_fdcan.h`、`hal_flash(_ex).h`、`hal_flash_ramfunc.h`、`hal_gpio(_ex).h`、`hal_opamp(_ex).h`、`hal_pwr(_ex).h`、`hal_rcc(_ex).h`、`hal_tim(_ex).h`、`hal_uart(_ex).h`；`stm32g4xx_ll_*.h` 为随包附带的 LL 低层头（`ll_adc.h` 等，部分被 HAL 内联使用）；`Legacy/stm32_hal_legacy.h` 为旧版宏兼容头
- **`Drivers/STM32G4xx_HAL_Driver/Src/`**：HAL/LL 源文件实现，按功能分组：**系统/时钟/电源** `stm32g4xx_hal.c`、`hal_cortex.c`、`hal_pwr.c`、`hal_pwr_ex.c`、`hal_flash.c`、`hal_flash_ex.c`、`hal_flash_ramfunc.c`、`hal_rcc.c`、`hal_rcc_ex.c`；**GPIO/EXTI/DMA** `hal_gpio.c`、`hal_exti.c`、`hal_dma.c`、`hal_dma_ex.c`；**定时器** `hal_tim.c`、`hal_tim_ex.c`；**ADC** `hal_adc.c`、`hal_adc_ex.c`、`ll_adc.c`；**运放/比较器/DAC** `hal_opamp.c`、`hal_opamp_ex.c`、`hal_comp.c`、`hal_dac.c`、`hal_dac_ex.c`；**串口/FDCAN** `hal_uart.c`、`hal_uart_ex.c`、`hal_fdcan.c`；同目录 `LICENSE.txt` 为许可文件

#### 9.2.7 `cmake/`、`.vscode/`、`.settings/` 与构建输出

- **`cmake/gcc-arm-none-eabi.cmake`**：当前实际使用的 GCC 工具链文件：指定 `arm-none-eabi-gcc/g++/objcopy/size`；目标参数 `-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard`；Debug `-O0 -g3`、Release `-Os -g0`；链接脚本、`--specs=nano.specs`、`--gc-sections`、`-Map`、`-Wl,--print-memory-usage`；链接库 `m`
- **`cmake/starm-clang.cmake`**：CubeMX 同时生成的 STARM clang 可选工具链文件（默认 `STARM_PICOLIBC`、Debug `-Og -g3`、Release `-Oz -g0`、同样链接脚本）；当前 `CMakePresets.json` 使用 GCC 工具链，因此默认构建不启用它
- **`cmake/stm32cubemx/CMakeLists.txt`**：CubeMX 生成的项目清单：定义 `USE_HAL_DRIVER`、`STM32G431xx`（Debug 另加 `DEBUG`）；列出 `Core/Src` 应用源文件、启动文件、全部 HAL 源文件、头文件路径与 `m` 链接库；创建 `stm32cubemx` INTERFACE 目标与 `STM32_Drivers` OBJECT 库。**每次 CubeMX 重新生成会覆盖，禁止手改**
- **`.vscode/settings.json`**：VS Code 工程设置：`cmake.cmakePath="cube-cmake"`、`cmake.preferredGenerators=["Ninja"]`、配置参数 `-DCMAKE_COMMAND=cube-cmake`；clangd 路径 `cube` 与两条 `--query-driver=.../gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-gcc*` / `g++*` 参数
- **`.vscode/launch.json`**：ST-Link GDB 调试配置 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`：`type=stlinkgdbtarget`、`preBuild` 先构建、`runEntry="main"` 停在主函数、自动取工程 ELF、`liveWatch.enabled=true` 且采样 4 次/秒
- **`.vscode/extensions.json`**：推荐扩展清单：ST 官方 `stmicroelectronics.stm32-vscode-extension`、Microsoft C/C++ 与扩展包、CMake Tools、Eclipse CDT Serial Monitor、Memory Inspector
- **`.vscode/c_cpp_properties.json`**：C/C++ 扩展的 IntelliSense 回退配置：配置名 `STM32`，`compileCommands` 指向 `${workspaceFolder}/build/Debug/compile_commands.json`；本工程语义高亮/跳转主要由 clangd 提供
- **`.settings/ide.store.json`**：STM32Cube 扩展工程元数据：`sourceType=STM32CubeMX`、`device=STM32G431CBU6`、`core=Cortex-M4`、`toolchain=GCC`，用于侧栏识别工程与调试/构建入口
- **`.settings/bundles.store.json`**：期望锁定的离线工具 Bundles 版本：`cmake 4.0.1+st.3`、`ninja 1.13.1+st.1`、`gnu-tools-for-stm32 14.3.1+st.2`、`st-arm-clangd 19.1.2+st.3`、`programmer 2.23.0`、`stlink-gdbserver 7.14.0+st.2`
- **`.settings/bundles-lock.store.json`**：Bundles Manager 生成的跨平台解析锁定文件（记录各 Bundle 在 Windows/Linux/macOS 下的精确版本），用于离线复现与避免版本漂移
- **`build/`（自动生成，不入库）**：CMake 构建输出目录：`build/Debug/` 与 `build/Release/` 分别包含 `CMakeCache.txt`、`build.ninja`、`compile_commands.json`（Debug 供 clangd/IntelliSense 使用）、对象文件 `.obj`、栈用量 `.su`、`STM32G4_FOC_SpeedLoop.elf`、`.map` 等。可随时删除后重新配置构建；`mx.scratch/` 为 CubeMX 临时目录（同样忽略）

#### 9.2.8 维护归属与“按问题找文件”速查

- **CubeMX 生成**
  - 范围：`.ioc`、`.mxproject`、`Core/`、`Drivers/`、`cmake/stm32cubemx/CMakeLists.txt`、`startup_stm32g431xx.s`、`STM32G431xx_FLASH.ld`、`CMakePresets.json`、`cmake/*.cmake`
  - 规则：外设/引脚/时钟修改只在 CubeMX 中改 `.ioc` 后重新生成；生成文件不要手改（`main.c`/`stm32g4xx_it.c` 只在 USER CODE 区写代码）
- **用户维护**
  - 范围：`User/`、`Core/Src/main.c` 与 `stm32g4xx_it.c` 的 USER CODE 区、根 `CMakeLists.txt` 的用户新增项、`.vscode/`、`.settings/`、`.clangd`、`.gitignore`、`README.md`
  - 规则：可直接在 VS Code 中修改并提交；CubeMX 重新生成不会覆盖
- **构建产物**
  - 范围：`build/`、`mx.scratch/`
  - 规则：自动生成、`.gitignore` 已忽略；删掉后重新 `CMake: Delete Cache and Reconfigure` + 构建即可

- **改引脚、外设、时钟、NVIC、TIM/ADC/OPAMP 参数**：`STM32G4_FOC_SpeedLoop.ioc`（CubeMX 修改后生成）→ `Core/Src/adc.c/tim.c/opamp.c/dac.c/comp.c/gpio.c/usart.c`
- **改电流采样/换算/母线电压**：`User/Inc/current_sense.h`（换算与 `vbus_convert`）、`Core/Src/main.c` 的 `foc_high_freq_task()`
- **改 FOC 电流环/坐标变换/SVPWM**：`User/Inc/current_loop.h`、`foc_transforms.h`、`pi_controller.h`、`svpwm.h`
- **改转速环 PI**：`User/Inc/speed_loop.h`、`User/Inc/pi_controller.h`
- **改 Hall 相位/扇区/测速/角度外推**：`User/Inc/hall_sensor.h`、`Core/Src/main.c` 的 `HAL_TIM_IC_CaptureCallback()`、`PHASE_SHIFT_ANGLE`
- **改启停/故障状态机/校准/自举时序**：`User/Inc/current_loop.h`、`Core/Src/main.c` 的 `medium_freq_task()` 与 EXTI 回调
- **改中断入口/任务频率**：`Core/Src/stm32g4xx_it.c`、`Core/Src/tim.c`、`Core/Src/adc.c`、`Core/Src/main.c`
- **改构建预设/编译选项/链接库**：`CMakePresets.json`、根 `CMakeLists.txt`、`cmake/gcc-arm-none-eabi.cmake`（注意 CubeMX 重新生成覆盖规则）
- **改 VS Code 索引/调试/扩展推荐**：`.vscode/settings.json`、`.vscode/launch.json`、`.vscode/extensions.json`、`.clangd`、`.settings/`

### 9.3 硬件架构与原理图对照

![图 11 硬件框图](images/fig11.png)

*图 11：STM32G431 电机控制板 V1.0 硬件框图与引脚映射（依据 `docs/reference/STM32G4开发板原理图.pdf` 整理）。*

完整原理图渲染图见 `docs/images/hardware_schematic.png`（原始 PDF 见 `docs/reference/`）：

![硬件原理图 V1.0](images/hardware_schematic.png)

*硬件原理图 V1.0（2023-09-03）：MCU/LED/按键、三相全桥、运放与三相电流采样、电源 DCDC、霍尔/编码器、驱动、母线电压、排针接口。*

关键硬件事实：

- 主控 U1 标称 **STM32G431CBU6**（原理图），CubeMX 器件系列为 `STM32G431CBUx`（同一 128 KB Flash / 32 KB RAM 规格）；调试配置 `ide.store.json` 使用 `STM32G431CBU6`。
- 三相全桥 6× BSC0702LS，由 FD6288T 驱动；TIM1 三相互补 PWM 控制，死区 120 计数（约 0.75 µs @160 MHz，具体以 TIM1 时钟与死区计算为准）。
- 3 个 5 mΩ 分流电阻（R42/R43/R44）+ 片内 OPAMP1/2/3 放大 → ADC1/ADC2 注入组同步采样；转换系数采用参考标定值 `0.02197265625 A/LSB`。
- 母线电压 R45=75 kΩ、R46=3 kΩ 分压，比例 `(75+3)/3 = 26`，采样点 PA0/ADC2_IN1。
- COMP1 正输入接 PB1（C 相 OPAMP3 输出），负输入接内部 DAC3_CH1（约 2.4 V 阈值），输出硬件刹车 TIM1_BRK，实现逐周期过流封波。
- Hall 传感器经 RC 滤波/上拉接 PB8/PB7/PB6，TIM4 Hall 接口模式；采用参考标定安装相位偏移 **220° 电角度**（换电机/重装 Hall 必须重新标定）。
- 辅助电源：VDC → SCT2A10（+12 V，给栅极驱动）→ SCT2230（+5 V）→ AMS1117-3.3（+3.3 V）；逻辑地与功率地通过布局/采样点区分，调试时注意共地与安全。

### 9.4 软件架构与任务模型

![图 12 固件软件架构](images/fig12.png)

*图 12：应用任务层 / 纯 C FOC 模块层 / CubeMX HAL 层的分层架构与调用关系。*

**三个执行上下文**：

1. **10 kHz 电流环**（`ADC1_2_IRQn`，优先级 0）：
   `HAL_ADCEx_InjectedConvCpltCallback()` → 根据状态机：
   - `OFFSET_CALIB`：`current_loop_calib_sample()` 累加 1600 个样本；
   - `RUN`：`foc_high_freq_task()` → Hall 角度外推 → 读取 `JDR1/JDR2` → 电流换算 + Vbus → `current_loop_run()`（Clark/Park/PI/反Park/SVPWM）→ `motor_pwm_set_duty()` 写 TIM1 CCR → 刷新 `g_dbg_*`；
   - `CHARGE_BOOT`：仅更新 Hall 角度外推；
   - 其他状态：不执行 FOC。
2. **1 kHz 中频任务**（`SysTick_Handler`，优先级 15）：
   `medium_freq_task()` → `current_loop_state_machine()` → `RUN` 时 `speed_loop_run()`（1 kHz 转速环 PI）→ 状态切换动作（PWM 输出模式切换、校准值搬运、停机、故障保护）→ 刷新 `g_dbg_speed/g_dbg_iq_ref/g_dbg_cl_state`。
3. **异步事件中断**：
   - TIM4 捕获（优先级 1）→ `HAL_TIM_IC_CaptureCallback()` → 读 `HallTemp` 与 PB8/PB7/PB6 → `hall_sensor_update()` → 同步 `HallTheta/HallSpeed`；
   - PC13 EXTI（优先级 3）→ `HAL_GPIO_EXTI_Callback()` → 翻转 `Motor_state` 与 `g_motor_on_off`（启停请求）；
   - COMP1 过流（优先级 0）→ 硬件 TIM1_BRK 立即封波 + 中断入口（当前中断回调未做额外软件处理）。

![图 13 任务时序](images/fig13.png)

*图 13：多速率任务时序、NVIC 优先级与启动时间线。*

**启动状态机**（`User/Inc/current_loop.h`）：

![图 14 状态机](images/fig14.png)

*图 14：IDLE → OFFSET_CALIB → CHARGE_BOOT → RUN / STOP / FAULT 状态机与动作。*

| 状态 | 进入动作 | 角度/电流环行为 | 退出条件 |
|---|---|---|---|
| `IDLE` | PWM 关闭，`iq_ref=0` | 不运行 FOC | `start_cmd=1`（Button3 开）→ `OFFSET_CALIB` |
| `OFFSET_CALIB` | PWM 三相 50% 零矢量 | ADC ISR 累加 1600 点（10 kHz 约 160 ms），同时 `tick≥100 ms` | 校准完成且计时到 → `CHARGE_BOOT`；`stop_cmd` → `STOP` |
| `CHARGE_BOOT` | 三相下桥臂导通（CCR=0） | 不运行 FOC，仅 Hall 角度外推 | `tick≥10 ms` → `RUN`；`stop_cmd` → `STOP` |
| `RUN` | 搬校准偏移到 `g_currsense`；`speed_loop_reset()`；清 Hall 速度历史；PWM 回 50% | 10 kHz 电流环 FOC + 1 kHz 转速环 PI（`iq_ref`） | `stop_cmd=1` → `STOP`；故障 → `FAULT_NOW` |
| `STOP` | 关闭 PWM | 不运行 FOC | `tick≥400 ms` → `IDLE` |
| `FAULT_NOW` | 立即关 PWM，清 `g_motor_on_off`/`Motor_state` | 不运行 FOC | 下一 tick → `FAULT_OVER` |
| `FAULT_OVER` | 保持 PWM 关闭 | 不运行 FOC | `stop_cmd=1`（确认/清除）→ `IDLE` |

> 注：CubeMX 6.18.1 将 USART3/FDCAN/ADC12 的外设时钟配置生成在各自 `HAL_*_MspInit()` 中（`usart.c`/`fdcan.c`/`adc.c`），`SystemClock_Config()` 只配置 HSE/PLL/AHB/APB，功能等价。状态机参数 `CL_CALIB_TICKS=100 ms` 是下限，1600 点校准样本在 10 kHz 下实际约 160 ms；所有新编写模块注释均已统一为 10 kHz。

### 9.5 FOC 控制算法与代码走读

![图 15 FOC 控制框图](images/fig15.png)

*图 15：FOC 数据流（速度给定 + Hall 反馈 → 转速环 PI → 电流环 PI → 反 Park + SVPWM → TIM1 全桥 → PMSM → 采样反馈）。*

**关键公式与参数**：

- **电流换算**
  - 公式 / 参数：`I = (raw − offset) × 0.02197265625 A/LSB`
  - 说明：系数由 3.3 V/4096 与运放增益、5 mΩ 采样电阻决定；校准阶段自动求零点偏移（约 160 ms，零矢量下电机无电流）
- **母线电压**
  - 公式 / 参数：`Vbus = raw × (3.3/4096) × 26`
  - 说明：PA0/ADC2_IN1，R45=75 kΩ、R46=3 kΩ
- **Hall 扇区角**
  - 公式 / 参数：`{0x05:0°, 0x04:60°, 0x06:120°, 0x02:180°, 0x03:240°, 0x01:300°} + 220°`
  - 说明：安装相位补偿 220° 电角度（换电机/重装 Hall 需重标定）
- **Hall 电转速**
  - 公式 / 参数：`speed_rpm_elec = 10 × f_tim / capture_val`（`f_tim=3.2 MHz`）
  - 说明：机械转速 = 电转速 / 极对数（2 对极 → 除以 2）；一阶 LPF α=0.3
- **角度外推**
  - 公式 / 参数：`theta_add = π × f_tim / (3 × capture_val × f_foc)`，`theta += theta_add`
  - 说明：`f_foc=10 kHz`；每个 10 kHz 周期调用 `hall_sensor_interpolate()`
- **速度环 PI**
  - 公式 / 参数：Kp=0.003389，Ki=0.00144，Ts=1 ms，输出限幅 ±3 A
  - 说明：输入机械转速误差 (rpm)，输出 `iq_ref` (A)；仅在 `RUN` 且 1 kHz 节拍执行
- **电流环 PI**
  - 公式 / 参数：Kp=0.26，Ki=35.0，Ts=0.0001 s，输出限幅 ±12.47 V
  - 说明：Id 参考 = 0；Iq 参考 = iq_ref；带抗积分饱和（饱和且积分方向与超调同向时冻结积分）
- **SVPWM**
  - 公式 / 参数：反 Clark 得三相参考 → 注入零序 `−0.5(vmax+vmin)` → 占空比映射到 0..8000
  - 说明：PWM 周期 ARR=7999 对应计数 8000；`Vbus < 1 V` 时输出 50% 安全占空比
- **PWM**
  - 公式 / 参数：TIM1 中心对齐 10 kHz，死区 120，互补输出；CCR4=7998 触发 ADC
  - 说明：更新 `CCR1/2/3` 使用浮点比较值转 `uint32_t`
- **极对数 / 参考转速**
  - 公式 / 参数：2 对极（4 极）；初始 `g_speed_ref = 1000 rpm`
  - 说明：参考模型说明参考速度不能低于约 1000 rpm，否则启动可能失败

**代码组织**：

- **`User/Inc/math_utils.h`**
  - 关键 API：`wrap_2pi/wrap_pi/fsign/fclamp/saturate_with_deadzone/rising_edge_detect/lowpass_lpf`
  - 说明：零依赖数学工具，`static inline`
- **`User/Inc/pi_controller.h`**
  - 关键 API：`pi_ctrl_init/step/step_ts/reset/set_limit`
  - 说明：通用离散 PI + 抗积分饱和
- **`User/Inc/foc_transforms.h`**
  - 关键 API：`clark_transform/park_transform/inv_park_transform(_ptr)`
  - 说明：坐标变换
- **`User/Inc/svpwm.h`**
  - 关键 API：`svpwm_init/svpwm_generate`
  - 说明：共模注入 SVPWM，周期参数化
- **`User/Inc/hall_sensor.h`**
  - 关键 API：`hall_sensor_init/update/interpolate`
  - 说明：扇区查表、速度 LPF、角度外推（含 0 捕获保护）
- **`User/Inc/current_sense.h`**
  - 关键 API：`current_sensor_init/calibrate/convert/vbus_convert`
  - 说明：电流校准/换算（主流程使用 `current_loop` 内部校准）
- **`User/Inc/motor_driver.h`**
  - 关键 API：`motor_pwm_start/stop/lowside_on/set_duty/set_safe`
  - 说明：TIM1 三相互补 PWM 封装
- **`User/Inc/speed_loop.h`**
  - 关键 API：`speed_loop_init/run/reset/get_iq_ref`
  - 说明：1 kHz 转速环封装
- **`User/Inc/current_loop.h`**
  - 关键 API：`current_loop_init/calib_sample/state_machine/run/get_pwm/...`
  - 说明：电流环 + 启停状态机
- **`Core/Src/main.c`**
  - 关键 API：`foc_high_freq_task()`（static）、`medium_freq_task()`、`HAL_ADCEx_InjectedConvCpltCallback()`、`HAL_TIM_IC_CaptureCallback()`、`HAL_GPIO_EXTI_Callback()`、`fputc()`
  - 说明：全部在 USER CODE 区；参数集中在 USER CODE PD
- **`Core/Src/stm32g4xx_it.c`**
  - 关键 API：`SysTick_Handler` 中调用 `medium_freq_task()`
  - 说明：仅在 USER CODE 区添加一行声明与调用

**`main.c` 关键 USER CODE 区**：

- `USER CODE BEGIN Includes`：引入 9 个模块头文件；
- `USER CODE BEGIN PD`：`PHASE_SHIFT_ANGLE`、`FOC_HZ`、`HALL_TIM_HZ`、`MOTOR_POLE_PAIRS`、`SPEED_REF_RPM`、`CURRENT_SENSE_K`、`VBUS_DIVIDER` 等参数；
- `USER CODE BEGIN 2`：启动 OPAMP、ADC 校准/清标志、启动注入组、TIM1 时基/CH4 触发、DAC/DAC3、COMP1、TIM4 Hall，初始化 4 个模块实例（`g_hall`、`g_currsense`、`g_speed_loop`、`g_curr_loop`），设置 `g_speed_ref=1000`；
- `USER CODE BEGIN 4`：所有实时任务与回调实现（见上表）。

### 9.6 构建与离线验证结果

- **CMake 配置（Debug / Release）**：✅ 通过（cube-cmake 4.0.1+st.3，Ninja 1.13.1）
- **CubeMX 从零生成**：✅ CubeMX 6.18.1 新建工程，`STM32G4_FOC_SpeedLoop.ioc`（FW_G4 V1.6.3），生成 `Core/Drivers/cmake` 全新骨架；无旧工程文件
- **Debug 构建**：✅ 43 个编译单元，0 警告 0 错误；RAM 3240 B（9.89%），FLASH 53100 B（40.51%）；ELF 1,552,040 字节，MAP 880,123 字节
- **Release 构建**：✅ 0 警告 0 错误；RAM 3240 B（9.89%），FLASH 29892 B（22.81%）；ELF 77,460 字节
- **clangd**：✅ 19.1.2+st.3，`compile_commands.json` 42 条，`--check Core/Src/main.c` 返回 0 errors；编辑器显示参数内联提示与语义高亮
- **调试配置**：✅ `.vscode/launch.json` 已生成并通过扩展命令/截图流程验证配置入口；**未做 ST-Link 在线调试**（无硬件）
- **束版本锁定**：✅ `.settings/bundles.store.json` 锁定 6 个 Bundle，与离线目录一致
- **电机运行**：⏳ 待连接电机板与 ST-Link 后按第 9.7 节 / 第 10.10 节验证

![图 7 构建验证结果](images/fig07.png)

*图 7：实例工程 Debug/Release 构建输出、内存占用与验证清单。*

### 9.7 上板运行操作步骤（连接硬件后照做）

#### 第一步：安全检查与接线

1. 使用**限流直流电源**（建议先限制在 0.5–1 A，电压按板子要求；先不接电机或只接低压空载）。
2. 连接 ST-Link：SWDIO/PA13、SWCLK/PA14、GND、3V3（NRST 建议连接）；USB 接电脑。
3. 若使用串口：USB-TTL 的 RX 接 PB10（USART3 TX）、TX 接 PB11（USART3 RX）、GND 共地；或使用板载/ST-Link VCP 对应 COM 口。
4. 用万用表确认 3.3 V 逻辑电源与 +12 V 驱动电源正常、无短路。

#### 第二步：烧录与初始观察（不接电机/电机空载）

1. VS Code 打开 `example/STM32G4_FOC_SpeedLoop`，选 Debug 预设并构建，按 `F5` 启动调试（停在 main）。
2. 打开 Live Watch，添加 `g_dbg_v_bus`、`g_dbg_ia/ib/ic`、`g_dbg_cl_state`、`g_dbg_speed`、`g_currsense.ia_offset/ib_offset/ic_offset`、`g_hall.theta` 等。
3. 先不按启动键：`g_dbg_cl_state` 应为 0（IDLE），PWM 无输出（用示波器确认 PA8/9/10、PB13/14/15 为低/关断状态）。
4. 检查零点：按 Button3（PC13）启动，状态依次变为 1（OFFSET_CALIB，约 160 ms）→ 2（CHARGE_BOOT，10 ms）→ 3（RUN）；进入 RUN 时 `g_currsense.*_offset` 应接近 ADC 中点（约 2048，随运放偏置略有差异）；若三相 raw 值接近 0 或 4095，检查运放供电/采样电阻/接线。
5. 检查 Vbus：`g_dbg_v_bus` 应与万用表测得母线电压一致（分压比 26）。
6. 手动缓慢旋转电机（未通电或轻载），观察 `g_hall.theta` 是否平滑变化、`g_dbg_speed` 是否随转速变化；可记录 Hall 扇区顺序（0x05→0x04→0x06→0x02→0x03→0x01 或反向）。

#### 第三步：空载闭环启动

1. 确认电流采样零点与 Hall 方向/角度正确；仍使用限流电源。
2. 按 Button3 进入 RUN；观察 `g_dbg_cl_state=3`，`g_speed_ref=1000 rpm`；PI 会输出 `iq_ref`（限幅 ±3 A），电机应平稳起转并稳定在约 1000 rpm（机械转速，2 对极电机）。
3. 用 Live Watch 观察 `g_dbg_iq_ref`、`g_dbg_id`、`g_dbg_iq`、`g_dbg_speed`、`g_dbg_v_bus`；若电流过大/异响/抖动立即按 Button3 停止或断电。
4. 再次按 Button3：状态 → STOP（PWM 关闭），约 400 ms 后 → IDLE。
5. 若需要修改转速给定：可在调试 Watch 中写 `g_speed_ref`（Debug 下全局变量可写）或在代码中修改后重新构建；修改后先小步验证（模型要求不低于约 1000 rpm）。
6. 串口验证：`printf()` 输出会通过 USART3 以 921600-8N1 发送（可在代码中添加周期性日志测试）。

#### 第四步：常见电机问题排查

- **按 Button3 状态不变**：按键外部中断是否触发（Live Watch `g_motor_on_off` 是否翻转）；PC13 电路；EXTI15_10 是否使能；优先检查 `HAL_GPIO_EXTI_Callback`
- **状态停在 OFFSET_CALIB**：`calib_done` 是否置 1（ADC 注入中断是否触发，`adc1_in1..3` 是否变化）；`g_curr_loop.tick` 是否增长（SysTick 1 kHz）
- **进入 RUN 立即过流/封波**：COMP1 阈值（PB1 电压是否超过 DAC3 2.4 V）；电流零点是否错误；三相线序；先降低母线电压/限流
- **电机不转但有电流/发热**：Hall 相位补偿 `PHASE_SHIFT_ANGLE` 不准（220° 为参考电机标定值）；相序 U/V/W 接线；Hall H1/H2/H3 接线；检查 `g_dbg_theta` 与反电动势相位（示波器）
- **电机反转**：交换任意两相电机线或调整相序/角度符号；确认后重新标定相位偏移
- **启动抖动/失步**：参考转速不低于 1000 rpm；检查速度环 PI 输出是否饱和；检查电流环 PI 限幅与 Vbus；检查 Hall 信号抖动（RC 滤波/TIM4 滤波）
- **低速转速显示异常飙升**：TIM4 16 位计数器在 60° 时间 >20.5 ms 时溢出（2 对极约 <244 rpm）；后续可增加溢出计数或低速改用其他估计算法
- **Vbus 读数异常/跳动**：当前 `HAL_ADC_Start` + 立即 `HAL_ADC_GetValue` 的写法可能读到旧值/未完成值；建议后续改为 `HAL_ADC_PollForConversion()` 或定时器触发/DMA 采样

### 9.8 已知限制与后续改进建议

1. **Vbus 采样**：`foc_high_freq_task()` 中 `HAL_ADC_Start(&hadc2); vbus = vbus_convert(HAL_ADC_GetValue(&hadc2), ...)` 为沿用参考设计的“软件触发 + 立即读取”写法，未等待转换完成；若实测 Vbus 不准确，改为 `HAL_ADC_PollForConversion(&hadc2, 1)` 或让 ADC2 规则组由定时器/DMA 触发。
2. **故障注入**：`fault_inject` 目前固定为 `CL_FAULT_NONE`；COMP1 已在硬件层触发 TIM1_BRK，但软件状态机尚未接入 COMP 中断/过压/欠压/堵转故障，需要时可在 COMP 中断回调或 1 kHz 任务中置 `fault_inject`。
3. **按键去抖**：EXTI 回调直接翻转状态，机械按键抖动可能导致多次翻转；建议加 10–20 ms 时间去抖（在 SysTick 中采样或短暂屏蔽 EXTI）。
4. **Hall 低速限制**：TIM4 16 位捕获在低于约 244 rpm（2 对极）时可能溢出；若需要低速运行，增加 TIM4 更新中断累计溢出次数，或采用更高分辨率位置传感器（编码器/磁编码器）。
5. **参数适配**：PI 参数、电流/电压限幅、相位偏移 220°、极对数 2 为参考电机标定值；更换电机必须重新标定与整定。
6. **CMSIS-DSP 可选**：本实例未启用 `X-CUBE-ALGOBUILD`，因此没有 `Middlewares/`；纯 C FOC 模块只依赖 `math.h` + GCC `libm`。若后续需要 FFT/数字滤波等 DSP 功能，可在 CubeMX → Software Packs 中勾选 `X-CUBE-ALGOBUILD 1.3.0` 并重新生成，再在根 `CMakeLists.txt` 中按生成说明链接库。
7. **CAN 波特率**：CubeMX 配置计算为 **500 kbps** Classic（160 MHz / 20 / 16）；当前代码仅初始化 FDCAN1，尚未启用收发。

---

## 10. 从零构建实例工程：图文步骤实录

> 本章是实例工程 `example/STM32G4_FOC_SpeedLoop` 的**从零构建操作记录**：不使用任何旧工程文件、不在旧工程目录上修改，而是从 CubeMX 新建空 MCU 工程开始，全部在当前 VS Code + STM32Cube 官方环境中完成。旧工程 `E:\stm32_src\STM32G4_FOC_SpeedLoop_2` 仅作为硬件外设参数与 FOC 参数规格参考。
>
> 目标结果：CubeMX 6.18.1 新建工程（`STM32G4_FOC_SpeedLoop.ioc`，FW_G4 V1.6.3）→ 配置外设 → 生成 CMake 骨架 → VS Code 编写 9 个纯 C 算法模块与应用代码 → Debug/Release 0 警告构建 → clangd 0 errors → 准备好 ST-Link 调试配置。

![图 17 从零构建总览](images/fig17.png)

*图 17：从零构建实例工程的 9 个步骤（步骤 1–4 在 CubeMX 中新建/配置/生成；步骤 5–8 在 VS Code 中编码/构建/验证；步骤 9 为连接硬件后的调试）。*

### 10.1 从零构建原则与验收标准

- **不复制旧工程文件**：不拷贝旧 `.ioc`、旧 `Core/`、旧 `Drivers/`、旧 `cmake/`、旧 `CMakeLists.txt`，也不从旧 `User/` 复制头文件；新工程的每个文件要么由 CubeMX 6.18.1 新生成，要么在 VS Code 中新建输入。
- **只复用规格**：硬件原理图参数（引脚、电源、采样电阻）、FOC 数学公式与标定参数（PI、限幅、220° 相位补偿、2 对极、10 kHz 时序等）作为设计输入，不构成工程文件迁移。
- **每一步有可检查输出**：
  1. 新建 `.ioc` 中 `MxCube.Version=6.18.1`、`ProjectManager.FirmwarePackage=STM32Cube FW_G4 V1.6.3`；
  2. 外设初始化文件 `Core/Src/` 与 `cmake/stm32cubemx/CMakeLists.txt` 由 CubeMX 生成，且 `main.c` 中 `MX_*_Init()` 列表包含全部 14 个外设初始化函数；
  3. VS Code 基线构建通过后才开始写应用代码；
  4. 最终 Debug/Release 均 0 警告，clangd `--check` 0 errors，符号完整；
  5. 无 `Middlewares/`（未启用 X-CUBE-ALGOBUILD），FOC 数学库只链接 `m`。

### 10.2 步骤 1：在 VS Code 中启动 CubeMX 并新建空 MCU 工程

![图 18 步骤 1–2：新建工程与时钟](images/fig18.png)

*图 18：左侧为从 VS Code 侧栏启动 CubeMX 并新建 STM32G431CBUx 工程；右侧为工程元数据核对与 160 MHz 时钟配置。*

**操作步骤**：

1. 打开 VS Code，点击左侧活动栏 **STM32Cube** 图标，在 **STM32Cube 关键操作** 中点击 **启动 STM32CubeMX**（本机自动找到 CubeMX 6.18.1；若失败按 1.4 节设置路径）。
2. CubeMX 菜单 `File → New Project`，进入 **MCU Selector**。
3. 搜索并选择 `STM32G431CBUx`（`STM32G4` 系列、Cortex-M4、UFQFPN48、128 KB Flash / 32 KB RAM），点击 **Start Project**。此时得到的是**空白 .ioc**（仅默认 RCC/SYS），没有任何旧工程配置。
4. `File → Save Project As...` 保存为 `STM32G4_FOC_SpeedLoop.ioc`（放在纯英文路径，如 `D:\...\example\STM32G4_FOC_SpeedLoop` 的父目录下；CubeMX 会按工程名生成/整理工程文件夹）。
5. 检查 `.ioc` 元数据（右键文本打开或命令面板 `Toggle Maximize Panel` 后保存查看）：应出现 `MxCube.Version=6.18.1`、`MxDb.Version=DB.6.0.181`、`Mcu.UserName=STM32G431CBUx`、`Mcu.Package=UFQFPN48`。

### 10.3 步骤 2：配置 RCC、SYS 与 160 MHz 时钟

1. 在 **Pinout & Configuration → System Core → SYS**：
   - `Debug` 选择 **Serial Wire**（自动占用 PA13/PA14，供 ST-Link SWD 调试）；
   - `Timebase Source` 保持 **SysTick**；
   - 在 SYS Mode 中确认禁用 Dead Battery Signals（不启用 `VP_SYS_VS_DBSignals` 相关电池监测）。
2. **System Core → RCC**：
   - `High Speed Clock (HSE)` 选择 **Crystal/Ceramic Resonator**（占用 PF0/OSC_IN、PF1/OSC_OUT，对应板载 24 MHz 晶振）。
3. 切换到 **Clock Configuration** 选项卡：
   - `Input frequency` 填 **24 MHz**（HSE）；
   - `PLL Source Mux` 选 **HSE**；
   - `PLLM` 设为 **/3** → PLL 输入 8 MHz；
   - `PLLN` 设为 **×40** → VCO 320 MHz；
   - `PLLR` 设为 **/2** → **SYSCLK 160 MHz**；
   - `System Clock Mux` 选 **PLLCLK**；
   - `AHB Prescaler`、`APB1 Prescaler`、`APB2 Prescaler` 均为 **/1**（HCLK/PCLK1/PCLK2 = 160 MHz）；
   - `Power Regulator Voltage Scale` 选 **Scale 1 Boost**；Flash Latency 显示 **4 WS**。
4. 核对时钟树：SYSCLK/HCLK/PCLK1/PCLK2 = 160 MHz；APB1/APB2 Timer = 160 MHz；ADC12 使用 SYSCLK，USART3/FDCAN 使用 PCLK1（这些外设时钟选择在生成代码时会写入各自的 `HAL_*_MspInit()`，见 3.2.1 提示）。
5. 按 `Ctrl+S` 保存。详细时钟计算见 [图 4](#32-实例工程的外设配置清单可在-cubemx-中逐项复现) 与 `images/fig04.png`。

### 10.4 步骤 3：按分类配置电机控制外设

![图 19 步骤 3：外设配置](images/fig19.png)

*图 19：CubeMX Pinout & Configuration 中按 System Core / Analog / Timers / Connectivity 分类配置的全部外设与关键参数。*

按以下顺序在 CubeMX 中逐项配置（完整参数表见 3.2.2 与图 19）：

1. **System Core → GPIO**：
   - PC13 → `GPIO_EXTI13`（User Label：`Button3`），External Interrupt Mode with Rising edge trigger；
   - PC10 → `GPIO_EXTI10`（`Button1`）、PC11 → `GPIO_EXTI11`（`Button2`），Rising edge；
   - PC4 → `GPIO_Output`（`LED2`）、PC6 → `GPIO_Output`（`LED1`），Output Push Pull，初始 Low。
2. **Analog → OPAMP1 / OPAMP2 / OPAMP3**：
   - Mode 均选 **Standalone**（Normal Speed），Inverting Input = `IO0`（PA3/PA5/PB2），Non-Inverting = `IO0`（PA1/PA7/PB0），Internal Output = **DISABLE**（输出到 PA2/PA6/PB1 给 ADC）。
3. **Timers → TIM1**：
   - Clock Source = Internal Clock；
   - Channel1/2/3 = **PWM Generation CHx CHxN**（PA8/PA9/PA10 与 PB13/PB14/PB15）； Channel4 = **PWM Generation No Output**；
   - Parameter Settings：Mode = Center Aligned Mode 1，Prescaler = `1-1`，Counter Period = `7999`，Repetition Counter = `1`，Clock Division = `DIV2`；CH4 Mode = PWM Mode 2，Pulse = `7998`；Dead Time = `120`；Break and Dead Time 中 BKIN 使能、Break Source = **COMP1**、Filter = `2`；Master Output Trigger = **OC4REF (OC4REF used as trigger output)**，Trigger Output 2 = Reset。
4. **Timers → TIM4**：
   - Combined Channels = **Hall Sensor**（PB6/PB7/PB8 自动分配为 CH1/CH2/CH3 异或输入）；
   - Prescaler = `50-1`，Counter Period = `65535`，IC1 Filter = `15`，Polarity Rising，Commutation Delay = `0`，TRGO = OC2REF。
5. **Analog → ADC1**：
   - Clock Prescaler = **Asynchronous clock mode divided by 4**；Resolution 12-bit，Right alignment；
   - Regular：CH11（PB12）Sampling Time `2.5 Cycles`（旧板电位器预留）；
   - Injected：`Number Of Conversion = 2`；Injected Rank1 = CH3（PA2/OPAMP1，Sampling `6.5 Cycles`），Rank2 = CH12（PB1/OPAMP3，Sampling `6.5 Cycles`）；External Trigger = **Timer 1 Capture Compare 4 event**，Edge Rising。
6. **Analog → ADC2**：
   - 同上时钟/分辨率；Regular：CH1（PA0）Sampling `2.5 Cycles`（母线电压）；Injected：1 路 CH3（PA6/OPAMP2，`6.5 Cycles`），触发同 TIM1_CC4。
7. **Analog → COMP1**：
   - Non Inverting Input = `IO2`（PB1）；Inverting Input = `DAC3_OUT1`（内部）；Output Polarity Non-Inverted；Hysteresis None；Trigger Mode = **Interrupt on Rising Edge**（同时用于 TIM1 BRK）。
8. **Analog → DAC3 / DAC1**：
   - DAC3_CH1：Connected to on-chip peripheral = **only to internal peripheral**，Output Buffer Disabled，Trigger None（给 COMP1 作阈值）；
   - DAC1_CH1：PA4，Connected to external pin only，Output Buffer Enabled，Trigger None（调试输出）。
9. **Connectivity → USART3 + DMA**：
   - Mode = Asynchronous，Baud Rate = `921600`，8 bits，None parity，1 stop，TX/RX（PB10/PB11）；NVIC 勾选 USART3 global interrupt；
   - DMA Settings → Add `USART3_TX`，DMA1_Channel1，Memory→Peripheral，Byte，Normal，Low priority。
10. **Connectivity → FDCAN1**：
    - Frame Format = **Classic**，Mode = Normal；Nominal Prescaler = `20`，Seg1 = `10`，Seg2 = `5`，SJW = `1`（**500 kbps**）；Data 同参数；Std/Ext Filters = 1；TX FIFO；NVIC 勾选 FDCAN1_IT0。
11. **System Core → NVIC**：
    - Priority Group = 4 bits；勾选并使能：ADC1_2（0）、COMP1_2_3（0）、TIM1_CC（0）、TIM4（1）、TIM1_BRK/TIM1_UP（1）、USART3（2）、FDCAN1_IT0（2）、EXTI15_10（3）、DMA1_Channel1；SysTick 保持 15。
12. 全部配置完成后检查 Pinout 视图无红色冲突（所有已用引脚显示为绿色/已分配）。此时**不要**在 `Project Manager → Software Packs` 中勾选 X-CUBE-ALGOBUILD（本实例不需要）。

### 10.5 步骤 4：Project Manager 设置并生成全新 CMake 工程

![图 20 步骤 4：Project Manager 与生成代码](images/fig20.png)

*图 20：Project Manager 关键设置、Code Generator 勾选项、生成的工程结构及新 `.ioc` 元数据核对。*

1. 切换到 **Project Manager** 选项卡：
   - `Project Name`：`STM32G4_FOC_SpeedLoop`；`Project Location`：纯英文目录（生成后工程位于该目录下的 `STM32G4_FOC_SpeedLoop` 子目录）；
   - `Toolchain / IDE`：**CMake**；`Compiler / Linker`：**GCC**；
   - `Firmware Package`：**STM32Cube FW_G4 V1.6.3**；`Application Structure`：**Advanced**（`Core/Inc`、`Core/Src` 分离）；
   - `Generate Under Root` 保持默认；`Project Manager → Code Generator`：勾选 `Copy only the necessary library files`、`Keep User Code when re-generating`、`Generate peripheral initialization as a pair of .c/.h files per peripheral`、`Delete previously generated files when not re-generated`（首次生成前无需担心备份）。
2. 可先点击 `Save Project` 保存 `.ioc`，再点击 **GENERATE CODE**。首次生成如询问 Open Folder/打开工程可选取消（稍后在 VS Code 打开）。
3. 检查生成结果（与图 20 一致）：
   - 根目录出现 `STM32G4_FOC_SpeedLoop.ioc`、`CMakeLists.txt`、`CMakePresets.json`、`cmake/gcc-arm-none-eabi.cmake`、`cmake/stm32cubemx/CMakeLists.txt`、`Core/Inc`、`Core/Src`、`Drivers/`、`startup_stm32g431xx.s`、`STM32G431xx_FLASH.ld`、`.mxproject`；
   - 无 `Middlewares/`（因为未启用 X-CUBE-ALGOBUILD）；
   - `Core/Src/main.c` 中的 `MX_*_Init()` 调用顺序为：GPIO、DMA、USART3、ADC1、ADC2、OPAMP1、OPAMP2、OPAMP3、TIM1、COMP1、DAC1、DAC3、FDCAN1、TIM4；
   - `.ioc` 中可搜索确认 `ProjectManager.CoupleFile=true`、`ProjectManager.MainLocation=Core/Src`、`ProjectManager.TargetToolchain=CMake`、`ProjectManager.KeepUserCode=true`。
4. 这一步的产物是**可编译的空骨架**，没有任何应用逻辑；下面的步骤全部在 VS Code 中完成。

### 10.6 步骤 5：VS Code 打开新骨架并完成基线构建

![图 21 步骤 5–6：VS Code 基线与 User 模块](images/fig21.png)

*图 21：VS Code 打开新工程、选择 Debug 预设、基线构建；以及新建 `User/Inc` 9 个模块并修改根 `CMakeLists.txt`。*

1. VS Code → `文件 → 打开文件夹`，选择刚生成的 `STM32G4_FOC_SpeedLoop` 目录（不是仓库根目录，也不是父目录）。
2. 信任工作区（或启动时加 `--disable-workspace-trust`）；等待 STM32Cube 扩展发现项目：
   - 右下角若弹出“Configure discovered STM32Cube project(s)?”选 **是**；
   - 没有弹窗时打开 STM32Cube 侧栏，命令面板执行 `STM32Cube CMake: Setup projects`（中文界面“设置 STM32Cube 项目”）。
3. `Ctrl+Shift+P` → `CMake: Select Configure Preset` → **Debug**。
   - 若直接点构建提示 “无法获取生成目录”，就是还没选预设；选完即可。
4. 点击底部状态栏 **生成**（或命令面板 `CMake: Build`）。CMake Tools 会调用 `cube-cmake -G Ninja ...` 配置并编译空骨架；在输出面板（`Ctrl+Shift+U` → 通道 `CMake/生成`）确认配置成功并生成 `build/Debug/compile_commands.json`。实际配置输出可参考 `images/screenshot_cmake_configure.png`。
5. 基线构建通过说明：CubeMX 生成工程、Bundles 工具链、CMake 预设与 Ninja 全部正常；此时 `Core/Src/main.c` 仍是空 `while(1)`，尚未添加任何应用代码。先建立基线，后续任何编译错误都能明确归因到新增代码。

### 10.7 步骤 6：在 VS Code 新建 `User/Inc` 算法模块并修改根 `CMakeLists.txt`

1. **创建 `User/Inc` 目录**：VS Code 资源管理器右键工程根目录 → 新建文件夹 `User`，在 `User` 下新建 `Inc`，再新建 `User/README.md`（说明模块职责与依赖）。
2. 在 `User/Inc` 中逐个新建以下 9 个 header-only 文件（`static inline`，除 `motor_driver.h` 依赖 HAL `tim.h` 外，核心算法不依赖 HAL；公式与参数见 9.5 节与图 21；完整目录/文件清单见 9.2 节）：
   - `math_utils.h`：`FOC_PI/FOC_2PI`、`wrap_2pi`、`wrap_pi`、`fsign`、`fclamp`、`saturate_with_deadzone`、`rising_edge_detect`、`lowpass_lpf`；
   - `pi_controller.h`：`pi_ctrl_t` 与 `init/reset/set_limit/step/step_ts`（条件积分抗饱和）；
   - `foc_transforms.h`：`clark_transform`、`park_transform`、`inv_park_transform(_ptr)`；
   - `svpwm.h`：`svpwm_gen_t`、`svpwm_generate`（零序注入，`v_bus<1 V` 输出 50%，比较值限幅 0..8000）；
   - `hall_sensor.h`：`hall_sensor_t`、扇区表 `0x05/04/06/02/03/01 + 220°`、速度 LPF、`theta_add` 外推；
   - `current_sense.h`：`current_sensor_t`、零点校准辅助、电流换算、`vbus_convert`；
   - `motor_driver.h`：`motor_pwm_start/stop/lowside_on/set_duty/set_safe`；
   - `speed_loop.h`：`speed_loop_t`，Kp=0.003389、Ki=0.00144、±3 A、Ts=1 ms；
   - `current_loop.h`：`current_loop_t`、10 kHz 电流环（Kp=0.26、Ki=35.0、±12.47 V）、1600 点校准、6 状态状态机。
3. 修改根 `CMakeLists.txt`（**只改这一处**）：
   - 在 `target_include_directories` 中加入 `${CMAKE_CURRENT_SOURCE_DIR}/User/Inc`；
   - 在 `target_link_libraries` 的 `stm32cubemx` 后加入 `m`（若以后新增 `.c`，在 `target_sources` 中添加 `User/Src/...`）；
   - **不要**改 `cmake/stm32cubemx/CMakeLists.txt`（CubeMX 重新生成会覆盖）。
4. 修改后执行 `CMake: Delete Cache and Reconfigure` → 构建 → `STM32Cube clangd: Restart`，确保新头文件可被编译与 clangd 索引。此时尚未在 `main.c` 中调用模块，空骨架仍应构建通过。

### 10.8 步骤 7：在 USER CODE 安全区实现应用代码

![图 22 步骤 7：USER CODE 实现](images/fig22.png)

*图 22：`main.c` 的 7 个 USER CODE 插入点与 `stm32g4xx_it.c` 的 2 个插入点，以及初始化后的三个执行上下文。*

1. 打开 CubeMX 生成的 `Core/Src/main.c`，保持生成代码不动，只在以下区域写入：
   - `USER CODE BEGIN Includes`：`#include <stdio.h>` 与 6 个用户模块头文件（`math_utils.h`、`hall_sensor.h`、`current_sense.h`、`motor_driver.h`、`speed_loop.h`、`current_loop.h`）；
   - `USER CODE BEGIN PD`：`PHASE_SHIFT_ANGLE`（220°）、`FOC_HZ`（10000）、`HALL_TIM_HZ`（3200000）、`MOTOR_POLE_PAIRS`（2）、`SPEED_REF_RPM`（1000）、`CURRENT_SENSE_K`（0.02197265625）、`VBUS_DIVIDER`（26）；
   - `USER CODE BEGIN PV`：采样/状态量、10 个 volatile `g_dbg_*` 调试镜像量、4 个模块实例（`g_hall/g_currsense/g_speed_loop/g_curr_loop`）；
   - `USER CODE BEGIN PFP`：`static void foc_high_freq_task(void);`；
   - `USER CODE BEGIN 2`：按顺序启动 OPAMP×3 → ADC 校准/清标志 → 启动注入组（ADC1 开中断、ADC2 同步触发）→ TIM1 启动时基/CH4（ARR=7999、CCR4=7998）→ DAC3=3000 启动 + DAC1 启动 → COMP1 启动 → TIM4 Hall 启动 → 初始化 4 个模块并设置 `g_speed_ref`；
   - `USER CODE BEGIN 4`：实现 `foc_high_freq_task()`、`medium_freq_task()`、`HAL_GPIO_EXTI_Callback()`、`fputc()`、`HAL_ADCEx_InjectedConvCpltCallback()`、`HAL_TIM_IC_CaptureCallback()`（逻辑见 9.4/9.5 节）；
   - `USER CODE BEGIN WHILE/3`：保持空闲主循环。
2. 打开 `Core/Src/stm32g4xx_it.c`：
   - `USER CODE BEGIN Includes`：`extern void medium_freq_task(void);`
   - `SysTick_Handler()` 的 `USER CODE BEGIN SysTick_IRQn 1`：调用 `medium_freq_task();`
3. 保存全部文件并执行 `CMake: Build`；此时编译单元仍为 43 个，应 0 警告通过（最终 Debug/Release 内存占用见 10.9 节与图 7）。
4. 可选验证 USER CODE 安全性：在 CubeMX 中重新打开 `STM32G4_FOC_SpeedLoop.ioc` → `GENERATE CODE` → 检查 `main.c` 与 `stm32g4xx_it.c`，确认用户代码仍保留在 USER CODE 区内，`User/Inc` 未被触碰，根 `CMakeLists.txt` 的 `User/Inc` 与 `m` 仍在。

### 10.9 步骤 8：添加 VS Code / 扩展配置并完成构建、索引与离线验收

1. 在工程根目录新建 `.vscode/settings.json`：写入 `cmake.cmakePath="cube-cmake"`、`cmake.preferredGenerators=["Ninja"]`、`stm32cube-ide-clangd.path="cube"` 与 `arguments`（`starm-clangd`、两条 `--query-driver=${env:CUBE_BUNDLE_PATH}/gnu-tools-for-stm32/14.3.1+st.2/bin/arm-none-eabi-gcc*` 等），内容见 6.2 节。
2. 新建 `.vscode/launch.json`：在运行与调试视图 `添加配置 → STM32Cube: STM32 Launch ST-Link GDB Server`，按 7.2 节补上 `preBuild`、`runEntry: "main"`、`imagesAndSymbols` 与 `liveWatch`（本工程已提供完整 JSON）。
3. 新建 `.vscode/extensions.json`（推荐扩展列表）、`.clangd`（`CompileFlags: CompilationDatabase: build/Debug`）、`.gitignore`（忽略 `build`、`mx.scratch`，保留 `.settings` `.vscode`）。
4. 新建 `.settings/ide.store.json`（`sourceType: STM32CubeMX`，`device: STM32G431CBU6`，`core: Cortex-M4`，`toolchain: GCC`）与 Bundle 锁定文件：
   - 可在 STM32Cube 侧栏 **STM32Cube Bundles 管理器 → 工程** 中固定已安装的版本（cmake 4.0.1+st.3、ninja 1.13.1+st.1、gnu-tools 14.3.1+st.2、st-arm-clangd 19.1.2+st.3、programmer 2.23.0、stlink-gdbserver 7.14.0+st.2），扩展会写出 `bundles.store.json` / `bundles-lock.store.json`；本工程已包含。
5. `Developer: Reload Window` 或重启 VS Code，确认运行与调试视图出现 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`，STM32Cube 侧栏显示工程与 Bundles。

![图 7 从零构建实例工程的构建结果](images/fig07.png)

*图 7：从零构建实例工程的 Debug/Release 实测结果（0 警告；RAM 3240 B / FLASH Debug 53100 B、Release 29892 B；clangd 0 errors）。*

6. VS Code 中执行 `CMake: Select Configure Preset → Debug` → `CMake: Build`；再切换 `Release` 构建一次。打开 Build Analyzer 查看 RAM/FLASH 占用（见 5.5 节）。
7. 命令行一键复验（离线可用）：

```powershell
cd D:\yzhelloworld_github\motor_control_src\stm32cube_vscode_guide
powershell -ExecutionPolicy Bypass -File tools\verify_example.ps1
```

脚本会依次配置并构建 Debug/Release、打印 ELF 大小与关键符号、检查 `compile_commands.json` 条数，并使用 `starm-clangd --query-driver=... --check Core/Src/main.c` 做语法检查。本机最终输出要点：

```text
Debug   : RAM 3240 B (9.89%) / FLASH 53100 B (40.51%)；ELF 1,552,040 B；MAP 880,123 B
Release : RAM 3240 B (9.89%) / FLASH 29892 B (22.81%)；ELF 77,460 B
符号    : foc_high_freq_task / medium_freq_task / HAL_ADCEx_InjectedConvCpltCallback / hall_sensor_update
索引    : compile_commands.json 42 条；clangd: All checks completed, 0 errors
结果    : ALL CHECKS PASSED
```

8. 在 VS Code 中确认：
   - `build/Debug/compile_commands.json` 已生成；状态栏 `clangd: idle`；
   - 打开 `Core/Src/main.c`，clangd 显示参数名内联提示（`hall: &g_hall`、`cs:` 等）且无红波浪线（参考 `images/screenshot_clangd_foc_code.png`）；
   - 若索引报红：按 6.4 节排查并 `STM32Cube clangd: Restart`。

### 10.10 步骤 9：连接 ST-Link 与电机控制板（上板验证）

![图 23 步骤 8–9：验收与上板调试](images/fig23.png)

*图 23：离线验收结果（A）与连接硬件后的上板前检查（B）、首次上电 Live Watch 验证顺序（C）。*

> **当前环境未连接 ST-Link 与电机板**：以下为上板操作清单，尚未在本次离线环境中执行；连接硬件后按顺序操作即可。

1. **接线**：ST-Link 的 SWDIO→PA13、SWCLK→PA14、GND→GND、3V3→3V3、NRST→NRST（建议）；串口 USB-TTL RX→PB10、TX→PB11、GND 共地。
2. **供电与安全**：使用限流直流电源（建议先 0.5–1 A），先不接电机/高压；确认控制板 3.3 V 与驱动 +12 V 正常、无短路。
3. **连接探针**：设备管理器确认 ST-Link 无感叹号；VS Code 运行与调试视图的 **STM32Cube 设备与开发板** 能识别探针；必要时升级固件。检查 `launch.json` 中 `type: "stlinkgdbtarget"`、`preBuild`、`runEntry: "main"`、`liveWatch.enabled: true`。
4. **启动调试**：在 `main()` 或 `foc_high_freq_task()` 设断点，按 `F5` 选择 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`；扩展自动构建、启动 ST-LINK GDB Server、烧录 ELF 并停在 `main`。
5. **Live Watch 观察**（打开侧栏 STM32Cube 实时监视，添加以下 `volatile` 全局量）：
   - `g_dbg_cl_state`（0=IDLE、1=OFFSET_CALIB、2=CHARGE_BOOT、3=RUN、4=STOP、5=FAULT_NOW、6=FAULT_OVER）；
   - `g_dbg_v_bus`、`g_dbg_ia/ib/ic`、`g_dbg_theta`、`g_dbg_speed`、`g_dbg_id/iq`、`g_dbg_iq_ref`；
   - `g_curr_loop.state`、`g_curr_loop.fault_code`、`g_currsense.ia_offset/ib_offset/ic_offset`、`g_hall.theta/speed`、`g_motor_on_off`、`g_speed_ref`。
6. **验证顺序**：
   - 不按启动键：`g_dbg_cl_state=0`，示波器确认 PA8/9/10、PB13/14/15 无 PWM 输出；
   - 按 Button3（PC13）：状态 1（OFFSET_CALIB，1600 点 @10 kHz ≈160 ms，零矢量）→ 2（CHARGE_BOOT，下桥导通 10 ms）→ 3（RUN）；校准后 `g_currsense.*_offset` 接近 2048；`g_dbg_v_bus` 应与万用表一致（分压比 26）；
   - 手转电机：`g_hall.theta` 平滑变化，`g_dbg_speed` 随转速变化，Hall 顺序 `0x05→0x04→0x06→0x02→0x03→0x01`（或反向）；
   - 空载闭环：RUN 后 `g_dbg_speed ≈ 1000 rpm`，`g_dbg_iq_ref` 在 ±3 A 内，`g_dbg_id ≈ 0`；异常立即按 Button3 或断电；
   - 再次按 Button3：进入 STOP 关闭 PWM，约 400 ms 后回 IDLE；
   - 串口：USART3 PB10/PB11，921600-8N1，在 Serial Monitor 观察 `printf` 输出。
7. 详细故障排查表见 9.7 第四节；调试界面说明见第 7 章与图 10。

### 10.11 从零复现检查清单

- **1 新建 CubeMX 空工程**：`.ioc` 中 `MxCube.Version=6.18.1`、`Mcu.UserName=STM32G431CBUx`，无旧工程字段/文件
- **2 时钟配置**：Clock Configuration 显示 SYSCLK/HCLK/PCLK1/PCLK2=160 MHz，Flash 4 WS，Scale1 Boost
- **3 外设配置**：Pinout 无冲突；`Core/Src/` 生成 `adc.c/comp.c/dac.c/dma.c/fdcan.c/gpio.c/opamp.c/tim.c/usart.c`
- **4 生成 CMake 骨架**：根目录 `.ioc` 名为 `STM32G4_FOC_SpeedLoop.ioc`，`CMakePresets.json` 含 Debug/Release，`main.c` 含 14 个 `MX_*_Init()` 调用，无 `Middlewares/`
- **5 VS Code 基线构建**：`build/Debug/compile_commands.json` 生成，空骨架编译通过（43 个编译单元）
- **6 User 模块与 CMake**：`User/Inc` 下 9 个 `.h` 文件；根 `CMakeLists.txt` 含 `User/Inc` 与 `m`；`cmake/stm32cubemx/CMakeLists.txt` 未手改
- **7 USER CODE 应用**：`main.c` / `stm32g4xx_it.c` 全部应用代码在 `USER CODE` 区内；CubeMX 重新生成后仍存在
- **8 VS Code 配置与验证**：`.vscode/` `.settings/` `.clangd` `.gitignore` 齐全；`tools/verify_example.ps1` 输出 `ALL CHECKS PASSED`；Debug/Release 0 警告，clangd 0 errors
- **9 上板调试**：连接 ST-Link 与电机板后按 10.10 节执行（当前环境未连接硬件，未执行）

---

## 11. 常见问题排查（FAQ）

### 11.1 安装与离线

**Q1：离线打开 VS Code 一直转圈/报网络错误？**
设置 `stm32cube-ide-core.LocalOnly: true`、`stm32cube-ide-core.synchronizePdscRepositoriesOnStartup: false`，并确认本地 Bundles/Packs 已拷贝；检查 `cube --list` 能列出工具。

**Q2：侧栏没有 STM32Cube 图标 / 提示缺少视图？**
确认安装了 `STM32CubeIDE for Visual Studio Code` 扩展包且已启用；打开命令面板 `Developer: Reload Window` 重载窗口；确认没有把扩展装到另一个 VS Code Profile 而当前窗口用了别的 Profile。

**Q3：`启动 STM32CubeMX` 没反应？**
按 1.4 节设置 `stm32cube-ide-core.configuration.productSTM32CubeMX.executablePath`；也可以直接运行开始菜单中的 STM32CubeMX，不影响 VS Code 构建。

**Q4：Bundles Manager 显示版本缺失/锁定版本不存在？**
离线机器上的 Bundle 版本必须与 `.settings/bundles.store.json` 一致（本工程：cmake 4.0.1+st.3、ninja 1.13.1+st.1、gnu-tools 14.3.1+st.2、st-arm-clangd 19.1.2+st.3、programmer 2.23.0、stlink-gdbserver 7.14.0+st.2）。若离线机器版本不同：拷贝对应版本目录，或修改 `.settings/bundles.store.json` 为本机已装版本并删除 `.settings/bundles-lock.store.json` 让扩展重新解析（修改前备份）。

### 11.2 工程识别与 CMake

**Q5：打开工程后没有识别为 STM32Cube 项目、没有 CMake 预设？**
确认根目录有 `CMakeLists.txt`、`CMakePresets.json`、`.settings/ide.store.json`、`.ioc`；执行 `STM32Cube CMake: Setup projects`；确认没有打开成仓库根目录或多层子目录。

**Q6：点击构建提示 “无法获取生成目录”？**
按 5.2 节先执行 `CMake: Select Configure Preset` 选择 Debug；再构建。若仍失败：`CMake: Delete Cache and Reconfigure`，检查 `cmake.cmakePath` 是否为 `cube-cmake`。

**Q7：CubeMX 重新生成后页面出现大量编译错误/找不到源文件？**
删除 `build/` 重新配置；检查 `cmake/stm32cubemx/CMakeLists.txt` 是否已更新；确认不要手动改该文件；确认 USER CODE 区代码还在；检查根 `CMakeLists.txt` 的 `User/Inc` 和 `m` 是否还在。

**Q8：打开旧工程 `.ioc` 提示 firmware version available，选哪个？**
见 4.3：Continue 保持旧版设置生成，Migrate 升级到 V1.6.3；选择后点击 Generate Code 即可。

**Q8b：实例工程是从旧工程迁移的吗？**
不是。实例工程是在 CubeMX 6.18.1 中从空 MCU 工程新建、配置、生成，并在 VS Code 中从零编写算法与应用代码；旧工程只作为硬件外设参数与 FOC 参数的参考规格。新 `.ioc` 为 `STM32G4_FOC_SpeedLoop.ioc`（6.18.1 / FW_G4 V1.6.3），不含 `Middlewares/`；完整从零步骤见第 10 章。

### 11.3 clangd / 编辑器

**Q9：编译通过但编辑器满屏红波浪线？**
按 6.4 节：先确认 `compile_commands.json` 已生成；确认 `.clangd` 指向正确；重启 clangd；检查 `--query-driver` 路径与 GCC Bundle 版本一致；确认 `C_Cpp.intelliSenseEngine` 为 `disabled`。

**Q10：没有参数名内联提示/跳转很慢？**
内联提示（inlay hints）需 clangd 索引完成（状态栏 `clangd: idle`）；首次打开大工程等待几秒；检查是否被其他 C/C++ 插件接管；确认 `stm32cube-ide-clangd.enable` 为 true。

**Q11：如何格式化和静态检查代码？**
默认关闭 clangd 格式化/lint。可在设置搜索 `stm32cube-ide-clangd.enableFormatting` / `enableLinting` 开启；或使用本机 C/C++ 扩展的 clang-format（用户全局配置已有 `C_Cpp.clang_format_fallbackStyle`），选中代码 `Shift+Alt+F`。

### 11.4 调试

**Q12：当前没有 ST-Link/电机板，怎么确认环境没问题？**
运行 `tools/verify_example.ps1` 或按 5.3 节命令行构建 Debug/Release；在 VS Code 中确认 CMake 预设可选、Build 成功、clangd 正常、STM32Cube 侧栏能识别工程即可。调试相关仅需确认 `launch.json` 被 VS Code 识别（运行与调试视图出现 `STM32Cube: ST-Link 调试 (FOC_SpeedLoop)`）。

**Q13：F5 报找不到 program / 二进制？**
先选择 CMake 配置预设 Debug 并构建一次；确认 `launch.json` 中 `imagesAndSymbols` 使用扩展命令 `${command:st-stm32-ide-debug-launch.get-projects-binary-from-context1}`；确认活动工程是 `STM32G4_FOC_SpeedLoop`。

**Q14：ST-Link 无法连接/下载失败？** 见 7.7 表格；重点检查 SWD 接线、目标供电、NRST/connect under reset、SWD 频率、读保护与驱动。

**Q15：VS Code 打开项目很卡？**
关闭不必要的扩展（或使用专用 Profile）；关闭无关的大文件夹；减少 clangd 日志级别；确保工程只包含必要目录；本机若同时启用 PlatformIO/Keil Assistant 等扩展可能争抢后台资源。

### 11.5 环境重置与恢复

- **构建缓存重置**：删除 `build/` 目录，或 `CMake: Delete Cache and Reconfigure`。
- **clangd 重置**：删除 `build/Debug/.cache/clangd`，执行 `STM32Cube clangd: Restart`。
- **CubeMX 改动无法撤销**：用 Git 恢复或从备份恢复；`.ioc` 与外设生成文件一起回滚。
- **扩展状态异常**：命令面板 `Developer: Reload Window`；仍异常可临时创建新的 VS Code Profile 只装 ST 扩展包验证。
- **离线 Bundle 损坏**：从备份恢复 `%LOCALAPPDATA%\stm32cube\bundles` 对应版本目录，或在联网环境通过 Bundles Manager 重装后校验 `cube --list`。

---

## 12. 附录

### 12.1 速查卡

见 [`STM32CubeIDE_VSCode_速查卡.md`](STM32CubeIDE_VSCode_速查卡.md)。

### 12.2 launch.json 可选属性（ST-Link，节选）

- **`origin`**
  - 类型：string
  - 说明：配置来源标记（snippet）
- **`cwd`**
  - 类型：string
  - 说明：启动 GDB 的工作目录，通常 `${workspaceFolder}`
- **`preBuild`**
  - 类型：string
  - 说明：调试前构建命令（默认 `${command:st-stm32-ide-debug-launch.build}`）
- **`program` / `imagesAndSymbols`**
  - 类型：string / array
  - 说明：要烧录/加载符号的文件；模板用扩展上下文命令自动解析
- **`runEntry`**
  - 类型：string
  - 说明：下载后运行到的入口函数，默认 `main`
- **`deviceName`**
  - 类型：string
  - 说明：目标芯片型号（如 `STM32G431CBU6`）
- **`svdPath`**
  - 类型：string
  - 说明：外设寄存器描述文件路径（默认由 DFP 解析）
- **`interface`**
  - 类型：string
  - 说明：`swd` / `jtag`
- **`interfaceFrequency`**
  - 类型：number/string
  - 说明：SWD/JTAG 频率（kHz），如 `4000`、`1000`
- **`reset`**
  - 类型：string
  - 说明：`connect-under-reset` / `software-reset` / `hardware-reset` / `core-reset` / `none-reset`
- **`serverSerialNumber`**
  - 类型：string
  - 说明：指定 ST-Link 序列号（多探针）
- **`verify`**
  - 类型：boolean
  - 说明：下载后校验 Flash
- **`incrementalFlashing`**
  - 类型：boolean
  - 说明：增量烧录
- **`liveWatch`**
  - 类型：object
  - 说明：`{ "enabled": true, "samplesPerSecond": "4" }`
- **`initCommands`**
  - 类型：string[]
  - 说明：连接后、下载前的 GDB 命令
- **`serverSemihosting`**
  - 类型：object
  - 说明：半主机模式设置（默认关闭/按需）

### 12.3 离线命令行常用工具位置

- **`cube` 包装器**：`%USERPROFILE%\.vscode\extensions\stmicroelectronics.stm32cube-ide-core-1.6.0-win32-x64\resources\binaries\win32\x86_64\cube.exe`
- **`cube-cmake`**：`%USERPROFILE%\.vscode\extensions\stmicroelectronics.stm32cube-ide-build-cmake-1.48.0-win32-x64\resources\cube-cmake\win32\x86_64\cube-cmake.exe`
- **Bundles 根目录**：`%LOCALAPPDATA%\stm32cube\bundles`
- **CMake**：`%LOCALAPPDATA%\stm32cube\bundles\cmake\4.0.1+st.3\bin\cmake.exe`
- **Ninja**：`%LOCALAPPDATA%\stm32cube\bundles\ninja\1.13.1+st.1\bin\ninja.exe`
- **GCC 工具链**：`%LOCALAPPDATA%\stm32cube\bundles\gnu-tools-for-stm32\14.3.1+st.2\bin\arm-none-eabi-gcc.exe`
- **clangd**：`%LOCALAPPDATA%\stm32cube\bundles\st-arm-clangd\19.1.2+st.3\bin\starm-clangd.exe`
- **ST-LINK GDB Server**：`%LOCALAPPDATA%\stm32cube\bundles\stlink-gdbserver\7.14.0+st.2\bin\ST-LINK_gdbserver.exe`
- **STM32CubeProgrammer CLI**：`%LOCALAPPDATA%\stm32cube\bundles\programmer\2.24.0+st.1\bin\STM32_Programmer_CLI.exe`
- **DFP Packs**：`%LOCALAPPDATA%\stm32cube\packs`
- **CubeMX 固件仓库**：`%USERPROFILE%\STM32Cube\Repository`

### 12.4 参考资料（联网时进一步查阅）

- ST 官方在线文档：STM32CubeIDE for Visual Studio Code Documentation — <https://dev.st.com/stm32cube-docs/stm32cubeide-vscode/latest/en/>
- ST UM3512：STM32CubeIDE for Visual Studio Code installation guide（系统要求、安装、探针驱动、Profile 建议）
- ST UM1718：STM32CubeMX User Manual（外设配置、`.ioc`、命令行脚本 `-q`/`-s`、`project generate` 等）
- ST 官方扩展 Forum：<https://community.st.com/t5/stm32-vscode-extension-mcus/bd-p/stm32-vscode-extension-mcus>
- CMake 文档：<https://cmake.org/documentation/>；Ninja：<https://ninja-build.org/>
- clangd 文档：<https://clangd.llvm.org/>
- VS Code 文档：<https://code.visualstudio.com/docs>
- DAPLink（Arm 开源调试/烧录固件，Apache-2.0）：<https://github.com/ARMmbed/DAPLink> · <https://daplink.io/>
- OpenOCD 官方文档与配置：<https://openocd.org/doc/html/> · <https://github.com/openocd-org/openocd>（Windows 可用 xPack OpenOCD 构建）

> 离线时不需要访问以上链接；本手册与实例工程已覆盖全部操作。

### 12.5 ????

- **`images/fig01.png`**???
- **`images/fig02.png`**???
- **`images/fig03.png`**???
- **`images/fig04.png`**???
- **`images/fig05.png`**???
- **`images/fig06.png`**???
- **`images/fig07.png`**???
- **`images/fig08.png`**???
- **`images/fig09.png`**???
- **`images/fig10.png`**???
- **`images/fig11.png`**???
- **`images/fig12.png`**???
- **`images/fig13.png`**???
- **`images/fig14.png`**???
- **`images/fig15.png`**???
- **`images/fig16.png`**???
- **`images/fig17.png`**???
- **`images/fig18.png`**???
- **`images/fig19.png`**???
- **`images/fig20.png`**???
- **`images/fig21.png`**???
- **`images/fig22.png`**???
- **`images/fig23.png`**???
- **`images/screenshot_stm32cube_sidebar.png`**???
- **`images/screenshot_cmake_configure.png`**???
- **`images/screenshot_clangd_foc_code.png`**???
- **`images/screenshot_clangd_inlay_hints.png`**???
- **`images/st_official_debug_ui.png`**???
- **`images/st_official_build_analyzer.png`**???
- **`images/st_official_bundles_manager.png`**???
- **`images/st_official_cmake_build.png`**???
- **`images/hardware_schematic.png`**???

---

*文档结束。如发现环境版本、菜单文字与手册略有差异，以实际界面为准；核心工作流与安全规则保持不变。*
