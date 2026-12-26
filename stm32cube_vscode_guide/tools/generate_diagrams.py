#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate offline documentation diagrams (PNG) from HTML/CSS using Edge headless.

Usage:
    python tools/generate_diagrams.py
Requirements:
    Windows + Microsoft Edge (msedge.exe). No network required.
All outputs are written to docs/images/fig01.png ... fig23.png.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "images")
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

CSS = r"""
*{box-sizing:border-box}
body{margin:0;background:#f1f5f9;font-family:'Microsoft YaHei','Segoe UI',sans-serif;color:#0f172a;}
.figure{position:relative;overflow:hidden;background:#f8fafc;}
.header{position:absolute;left:56px;top:28px;right:56px;}
.kicker{font-size:17px;font-weight:700;color:#1d4ed8;letter-spacing:1px;}
.title{font-size:36px;font-weight:800;margin-top:4px;line-height:1.2;}
.sub{font-size:18px;color:#475569;margin-top:8px;line-height:1.45;}
.box{position:absolute;background:#fff;border:1.5px solid #dbe3ee;border-radius:16px;box-shadow:0 6px 18px rgba(15,23,42,.06);padding:16px 18px;z-index:2;}
.box h3{margin:0 0 8px 0;font-size:22px;line-height:1.25;}
.box p,.box li{font-size:16px;line-height:1.5;color:#334155;margin:4px 0;}
.box ul,.box ol{margin:4px 0 0 0;padding-left:21px;}
.mono{font-family:Consolas,'Cascadia Mono',monospace;}
.chip{display:inline-block;background:#eef4ff;color:#1d4ed8;border:1px solid #c7d9ff;border-radius:999px;padding:3px 10px;margin:3px 3px 3px 0;font-size:14px;font-weight:600;}
.chip.gray{background:#f1f5f9;color:#334155;border-color:#cbd5e1;}
.pill{display:inline-block;padding:3px 10px;border-radius:8px;font-size:14px;font-weight:700;}
.tag{display:inline-block;padding:2px 8px;border-radius:6px;font-size:13px;font-weight:700;vertical-align:middle;}
.blue{background:#dbeafe;color:#1d4ed8;}
.green{background:#dcfce7;color:#15803d;}
.orange{background:#ffedd5;color:#c2410c;}
.red{background:#fee2e2;color:#b91c1c;}
.purple{background:#ede9fe;color:#6d28d9;}
.gray{background:#e2e8f0;color:#334155;}
svg.arrows{position:absolute;left:0;top:0;z-index:1;pointer-events:none;}
.lbl{position:absolute;z-index:4;font-size:14px;font-weight:700;color:#334155;background:#f8fafc;padding:2px 7px;border-radius:6px;border:1px solid #e2e8f0;white-space:nowrap;}
.footer{position:absolute;left:56px;bottom:18px;right:56px;font-size:14px;color:#64748b;border-top:1px solid #e2e8f0;padding-top:8px;}
.code{background:#0f172a;color:#e2e8f0;border-radius:14px;padding:16px 20px;font-family:Consolas,'Cascadia Mono',monospace;font-size:15px;line-height:1.55;white-space:pre;overflow:hidden;}
.code .c{color:#94a3b8}.code .g{color:#86efac}.code .w{color:#fca5a5}.code .o{color:#fdba74}.code .b{color:#93c5fd}.code .p{color:#d8b4fe}
table.t{width:100%;border-collapse:collapse;font-size:15px}
table.t th{background:#eef4ff;color:#1e3a8a;text-align:left;padding:8px 10px}
table.t td{padding:7px 10px;border-bottom:1px solid #e2e8f0;color:#334155}
.number{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:50%;background:#1d4ed8;color:#fff;font-weight:800;font-size:15px;}
.numdot{position:absolute;z-index:5;display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;background:#dc2626;color:#fff;font-weight:800;font-size:16px;border:3px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.35);}
.mini{background:#f8fafc;border:1px solid #dbe3ee;border-radius:12px;padding:10px 12px;font-size:14px;line-height:1.45;color:#334155;}
.mini b{color:#0f172a;font-size:15px;}
"""

COLORS = {
    "blue": "#2563eb", "gray": "#64748b", "orange": "#ea580c", "green": "#16a34a",
    "red": "#dc2626", "purple": "#7c3aed", "teal": "#0d9488", "slate": "#334155",
}


def box(x, y, w, h, title="", body="", accent="blue", cls="", title_style=""):
    a = COLORS.get(accent, accent)
    t = f'<h3 style="{title_style}">{title}</h3>' if title else ""
    return (f'<div class="box {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
            f'border-top:5px solid {a}">{t}{body}</div>')


def _markers():
    defs = []
    for name, col in COLORS.items():
        defs.append(
            f'<marker id="m-{name}" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto" markerUnits="strokeWidth">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{col}"/></marker>')
    return "<defs>" + "".join(defs) + "</defs>"


class Fig:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts, self.svgs, self.labels = [], [], []

    def add(self, html):
        self.parts.append(html)

    def arr(self, points, color="gray", dashed=False, width=3, both=False, label="", lx=0, ly=0):
        pts = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="8 7"' if dashed else ""
        me = f' marker-end="url(#m-{color})"'
        ms = f' marker-start="url(#m-{color})"' if both else ""
        self.svgs.append(
            f'<polyline points="{pts}" fill="none" stroke="{COLORS.get(color, color)}" stroke-width="{width}"'
            f'{dash}{me}{ms} stroke-linejoin="round" stroke-linecap="round"/>')
        if label:
            self.labels.append(f'<div class="lbl" style="left:{lx}px;top:{ly}px">{label}</div>')

    def html(self, kicker, title, sub="", footer=""):
        sub_html = f'<div class="sub">{sub}</div>' if sub else ""
        ft = f'<div class="footer">{footer}</div>' if footer else ""
        return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
                f'<div class="figure" style="width:{self.w}px;height:{self.h}px">'
                f'<div class="header"><div class="kicker">{kicker}</div><div class="title">{title}</div>{sub_html}</div>'
                f'<svg class="arrows" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">{_markers()}'
                + "".join(self.svgs) + "</svg>" + "".join(self.parts) + "".join(self.labels) + ft + "</div></body></html>")


FIGURES = []


def figure(w, h, kicker, title, sub="", footer=""):
    def deco(fn):
        def run():
            f = Fig(w, h)
            fn(f)
            return f.html(kicker, title, sub, footer)
        FIGURES.append((fn.__name__, w, h, run))
        return fn
    return deco


# ------------------------------------------------------------------ Fig 01
@figure(1600, 940, "01 · 工具链全景", "VS Code + STM32Cube 官方扩展：一套环境，全本地闭环",
        "核心思想：CubeMX 管外设与工程骨架，VS Code 扩展包管编辑/构建/调试，Bundles 与 DFP Pack 离线缓存全部工具和芯片数据。",
        "离线路径说明：Bundles → %LOCALAPPDATA%\\stm32cube\\bundles；Packs → %LOCALAPPDATA%\\stm32cube\\packs；Firmware → %USERPROFILE%\\STM32Cube\\Repository。")
def fig01(f):
    f.add(box(56, 138, 440, 250, "STM32CubeMX 6.18.1（经典桌面版）",
              '<p>图形化配置引脚 / 时钟 / 外设 / NVIC，生成带 <span class="mono">USER CODE</span> 安全区的 CMake 工程骨架。</p>'
              '<p><span class="chip">STM32G431CBUx</span><span class="chip">HSE 24 MHz → 160 MHz</span><span class="chip">CMake 工具链</span></p>'
              '<p class="mono" style="font-size:15px">输入：外设需求 + 芯片型号<br>输出：*.ioc + Core/ + Drivers/ + cmake/</p>', "orange"))
    f.add(box(600, 138, 620, 250, "VS Code + STM32CubeIDE for VS Code 3.12.0（扩展包）",
              '<p>一个扩展包装配全部子扩展（实装版本）：</p>'
              '<p><span class="chip">Core 1.6.0</span><span class="chip">Project Manager 1.6.0</span><span class="chip">Build CMake 1.48.0</span>'
              '<span class="chip">Bundles 1.6.0</span><span class="chip">clangd 1.2.0</span><span class="chip">Debug Core 1.6.0</span>'
              '<span class="chip">ST-Link GDB 1.6.0</span><span class="chip">Build Analyzer 1.6.0</span><span class="chip">Registers 1.6.1</span></p>'
              '<p>同装依赖：<span class="chip gray">CMake Tools 1.25.10</span><span class="chip gray">Memory Inspector</span>'
              '<span class="chip gray">Serial Monitor</span></p>', "blue"))
    f.add(box(1270, 138, 274, 250, "离线缓存（本机已装）",
              '<ul style="padding-left:18px"><li>CMake <b>4.0.1+st.3</b></li><li>Ninja <b>1.13.1+st.1</b></li>'
              '<li>GCC <b>14.3.1+st.2</b></li><li>clangd <b>19.1.2+st.3</b></li>'
              '<li>ST-LINK GDB <b>7.14.0</b></li><li>Programmer <b>2.24.0</b></li><li>G4 DFP Pack <b>1.2.0</b></li></ul>', "purple"))
    f.add(box(56, 448, 520, 220, "工程文件夹（CubeMX CMake 结构）",
              '<p class="mono" style="font-size:15px;line-height:1.65">STM32G4_FOC_SpeedLoop/<br>'
              '├─ STM32G4_GPIO.ioc&nbsp;&nbsp;<span class="tag orange">CubeMX 配置</span><br>'
              '├─ CMakeLists.txt / CMakePresets.json<br>'
              '├─ cmake/stm32cubemx/&nbsp;&nbsp;<span class="tag red">重新生成覆盖</span><br>'
              '├─ Core/&nbsp;&nbsp;<span class="tag green">USER CODE 保护区</span><br>'
              '├─ User/Inc/&nbsp;&nbsp;<span class="tag green">纯 C FOC 算法模块</span><br>'
              '├─ .vscode/ + .settings/&nbsp;&nbsp;<span class="tag blue">扩展与调试配置</span><br>'
              '└─ build/Debug/&nbsp;&nbsp;<span class="tag gray">构建产物</span></p>', "green"))
    f.add(box(640, 448, 380, 220, "构建与索引",
              '<p><b>构建：</b>CMake + Ninja + arm-none-eabi-gcc</p>'
              '<p><b>产物：</b><span class="mono">.elf</span> / <span class="mono">.map</span> / <span class="mono">.su</span></p>'
              '<p><b>索引：</b><span class="mono">compile_commands.json</span> → clangd → 补全/跳转/内联提示</p>'
              '<p><b>分析：</b>Build Analyzer 读取 <span class="mono">.map</span> 显示 RAM/FLASH 与符号占用</p>', "teal"))
    f.add(box(1084, 448, 460, 220, "调试与观测",
              '<p><b>ST-Link 调试：</b>ST DAP（stlinkgdbtarget）→ ST-LINK_gdbserver → ST-Link → SWD</p>'
              '<p><b>外设寄存器：</b>SVD（来自 DFP Pack）驱动寄存器树 / 外设视图</p>'
              '<p><b>实时监视：</b>Live Watch 周期采样 <span class="mono">volatile</span> 全局量</p>'
              '<p><b>串口：</b>Serial Monitor ↔ USART3（PB10/PB11）</p>', "blue"))
    f.add(box(56, 738, 1488, 128, "目标硬件（Euler STM32G431 电机控制板 V1.0）",
              '<p style="font-size:17px">STM32G431CBU6（Cortex-M4F, 128 KB Flash / 32 KB RAM） ← SWD（PA13/PA14） ← ST-Link；'
              'USART3（PB10/PB11）↔ USB-TTL / ST-Link VCP；TIM1 → FD6288T → 三相全桥 → PMSM；OPAMP/ADC 采样三相电流；'
              'TIM4 捕获 Hall；COMP1 硬件过流保护。</p>', "slate"))
    f.arr([(498, 263), (596, 263)], "orange", label="生成 CMake 工程", lx=484, ly=218)
    f.arr([(1222, 263), (1266, 263)], "purple", label="按需离线解析", lx=1190, ly=218)
    f.arr([(760, 390), (760, 444)], "blue", label="打开工程文件夹", lx=778, ly=405)
    f.arr([(316, 390), (316, 444)], "green", label="纳入工程", lx=330, ly=405)
    f.arr([(578, 558), (636, 558)], "gray")
    f.arr([(1022, 558), (1080, 558)], "blue", label="ELF", lx=1028, ly=524)
    f.arr([(830, 670), (830, 734)], "teal", label="预构建 + 烧录", lx=848, ly=690)
    f.arr([(1314, 670), (1314, 734)], "blue", label="SWD / 串口", lx=1332, ly=690)


# ------------------------------------------------------------------ Fig 02
@figure(1600, 900, "02 · 开发闭环", "从零到在板运行：8 步标准工作流",
        "每一步都有明确输入/输出；任何时候离线都能按此顺序复现。4→5 与 5→6→7 的循环代表“改代码 → 构建 → 调试”的日常迭代。",
        "实例工程已走完 1–6 步；第 7 步为连接 ST-Link 与电机板后的上板验证流程（当前环境未接硬件，仅完成离线构建与配置验证）。")
def fig02(f):
    steps = [
        ("1", "环境就绪", "确认 VS Code、官方扩展包、CubeMX、Bundles 与 DFP 已安装", "验证：cube --list", "blue"),
        ("2", "CubeMX 配外设", "打开/新建 .ioc，配置时钟、引脚、TIM/ADC/OPAMP/COMP/USART/NVIC", "产物：*.ioc", "blue"),
        ("3", "生成 CMake 工程", "Project Manager → Toolchain=CMake，保留 USER CODE，生成代码", "产物：CMake 骨架", "blue"),
        ("4", "VS Code 打开选预设", "打开工程目录 → 自动发现 → 选择 Debug 配置预设 → 等待配置完成", "产物：build/Debug", "blue"),
        ("5", "编写应用代码", "算法模块放 User/Inc；在 USER CODE 区写业务；更新根 CMakeLists", "产物：应用源码", "green"),
        ("6", "构建与检查", "CMake: Build → 查看编译输出、Build Analyzer、ELF/MAP", "产物：.elf/.map", "green"),
        ("7", "下载 / 调试 / 串口", "F5 启动 ST-Link 调试；断点、寄存器、Live Watch；串口监视", "产物：验证结果", "orange"),
        ("8", "发布与归档", "Release 构建、objcopy 生成 hex/bin、版本标签与文档归档", "产物：发布固件", "purple"),
    ]
    xs = [56, 428, 800, 1172]
    ys = [160, 420]
    w, h = 348, 200
    for i, (n, t, d, out, color) in enumerate(steps):
        r, c = divmod(i, 4)
        x, y = xs[c], ys[r]
        f.add(box(x, y, w, h, f'<span class="number" style="background:{COLORS[color]}">{n}</span> {t}',
                  f'<p style="font-size:15px;margin-top:10px">{d}</p><p style="margin-top:12px"><span class="pill {color}">{out}</span></p>',
                  color, title_style="display:flex;align-items:center;gap:8px;font-size:20px"))
        if c < 3:
            f.arr([(x + w + 2, y + 100), (x + w + 22, y + 100)], "gray", width=3)
    f.arr([(1346, 362), (1346, 388), (230, 388), (230, 416)], "gray", width=2.5)
    f.add('<div class="lbl" style="left:742px;top:374px">进入日常迭代</div>')
    f.add(box(56, 660, 1488, 130, "日常迭代路径（90% 的时间）",
              '<p style="font-size:17px;line-height:1.6">修改 <span class="mono">User/Inc/*.h</span> 或 <span class="mono">Core/Src/main.c</span> 的 USER CODE 区 → '
              '<b>Build（F7）</b> → 查看 Problems / 输出 → <b>Debug（F5）</b> → 用 Live Watch / 寄存器 / 串口验证 → 再修改。<br>'
              '只有修改引脚 / 时钟 / 外设时，才回到第 2 步用 CubeMX 重新生成。发布阶段从第 6 步产物导出 HEX/BIN 并打 Git 标签。</p>', "slate"))


# ------------------------------------------------------------------ Fig 03
@figure(1600, 880, "03 · 工程创建路线", "我该用哪种方式创建 / 迁移工程？",
        "优先路线 A：CubeMX 生成 CMake 工程。已有旧工程时，按“旧工程类型”选 B/C/F；不要直接在 Keil/Eclipse 工程目录里硬改。",
        "无论哪条路线，最终目标结构一致：.ioc（可选）+ CMakeLists.txt + CMakePresets.json + cmake/ + Core/ + .settings/。")
def fig03(f):
    f.add(box(560, 150, 480, 92, "我的工程从哪里来？",
              '<p style="text-align:center;font-size:16px">先判断：是否需要图形化配置外设 / 旧工程是什么 IDE？</p>', "slate", cls="center"))
    branches = [
        (56, 226, "A · 推荐", "新项目 / 需要改外设", "CubeMX 新建/打开 .ioc → Toolchain=CMake → 生成 → VS Code 打开", "blue"),
        (288, 226, "B · 旧 CubeMX 工程", "已有 .ioc（如 _2）", "备份后用新版 CubeMX 打开（处理迁移提示）→ 重新生成 → VS Code 打开", "orange"),
        (520, 226, "C · Eclipse 工程", "含 .project / .cproject", "扩展命令：转换 Eclipse STM32CubeIDE 项目 → 生成 CMake 骨架", "purple"),
        (752, 226, "D · 学习示例", "想从官方例程起步", "STM32Cube 侧栏 → 导入 STM32Cube 示例 → 选择型号/示例 → 作为新工程打开", "green"),
        (984, 226, "E · 空工程", "纯手写外设/极简", "扩展命令：创建空项目 → 生成 CMake + 启动文件 + 链接脚本 → 自己加 HAL", "teal"),
        (1216, 328, "F · 已有 CMake 工程", "已带 CMakeLists.txt + .ioc", "直接“打开文件夹” → 扩展自动发现 STM32Cube 项目 → 选择预设 → 构建", "slate"),
    ]
    for x, w, tag, cond, how, col in branches:
        cx = x + w / 2
        f.arr([(800, 242), (800, 280), (cx, 280), (cx, 316)], col, width=2.5)
        f.add(box(x, 320, w, 132, f'<span class="pill {col}">{tag}</span> {cond}',
                  f'<p style="font-size:14px;margin-top:8px">{how}</p>', col, title_style="font-size:16px;line-height:1.45"))
    f.add(box(56, 510, 1488, 280, "统一后的工程结构与离线验证清单",
              '<div style="display:grid;grid-template-columns:1.15fr 1fr;gap:26px;margin-top:6px">'
              '<div class="code" style="font-size:15px;padding:14px 18px">'
              '<span class="g">工程根目录/</span>\n'
              '├─ *.ioc                      <span class="c"># CubeMX 配置（可选但强烈建议保留）</span>\n'
              '├─ CMakeLists.txt             <span class="c"># 目标、用户源文件/头文件路径、链接库</span>\n'
              '├─ CMakePresets.json          <span class="c"># Debug / Release 预设</span>\n'
              '├─ cmake/stm32cubemx/         <span class="c"># CubeMX 生成，勿手改</span>\n'
              '├─ Core/ Drivers/             <span class="c"># CubeMX 生成代码、HAL 驱动</span>\n'
              '├─ User/Inc/                  <span class="c"># 自己的算法模块（本项目 9 个头文件）</span>\n'
              '├─ .vscode/ .settings/        <span class="c"># 扩展、clangd、调试、Bundle 锁定</span>\n'
              '└─ build/{Debug,Release}/     <span class="c"># CMake/Ninja 产物</span></div>'
              '<div><p><b>打开后 4 件事：</b></p><ol>'
              '<li>确认扩展识别到 STM32Cube 项目（侧栏出现工程与 Bundles）。</li>'
              '<li>选择 CMake 配置预设 Debug。</li>'
              '<li>执行 Build，确认生成 <span class="mono">.elf</span> 与 <span class="mono">compile_commands.json</span>。</li>'
              '<li>检查 clangd 不再报红（状态栏 clangd: idle）。</li></ol>'
              '<p><span class="tag green">成功标志</span> 构建输出出现 <span class="mono">Memory region Used Size …</span>；<br>'
              '<span class="tag orange">注意</span> 若提示“无法获取生成目录”，先选择配置预设 Debug。</p>'
              '<p style="font-size:14px;color:#64748b">迁移提示（B 路线）：旧 .ioc 用 CubeMX 6.18 打开时若弹出 “New STM32Cube firmware version available”，'
              '选 <b>Continue</b> 保持旧版兼容，或 <b>Migrate</b> 升级到 FW_G4 V1.6.3，之后重新生成代码。</p></div></div>', "slate"))


# ------------------------------------------------------------------ Fig 04
@figure(1600, 860, "04 · 时钟与定时", "STM32G431 时钟树与关键频率（实例工程实测计算）",
        "主频 160 MHz 来自外部 24 MHz 晶振；所有 FOC 时序（PWM、ADC 触发、Hall 捕获、SysTick）都由它分频/倍频得到。",
        "计算公式：PWM 中心对齐频率 = f_TIM1 / (2 × ARR) = 160 MHz / (2 × 8000) = 10 kHz；TIM4 = 160 MHz / 50 = 3.2 MHz。")
def fig04(f):
    f.add(box(56, 160, 210, 110, "HSE 外部晶振", '<p class="mono" style="font-size:22px;color:#1d4ed8;text-align:center"><b>24 MHz</b></p>', "orange"))
    f.add(box(326, 160, 190, 110, "PLLM", '<p class="mono" style="font-size:20px;text-align:center">÷ 3 → <b>8 MHz</b></p>', "purple"))
    f.add(box(576, 160, 220, 110, "PLLN × 40", '<p class="mono" style="font-size:20px;text-align:center">VCO <b>320 MHz</b></p>', "purple"))
    f.add(box(856, 160, 220, 110, "PLLR ÷ 2", '<p class="mono" style="font-size:20px;text-align:center">SYSCLK <b>160 MHz</b></p>', "blue"))
    f.add(box(1136, 160, 408, 110, "电压调节 / Flash 等待", '<p>PWR 电压 Scale 1 + Boost；Flash Latency 4 WS</p>', "green"))
    f.arr([(268, 215), (322, 215)], "orange")
    f.arr([(518, 215), (572, 215)], "purple")
    f.arr([(798, 215), (852, 215)], "purple")
    f.arr([(1078, 215), (1132, 215)], "blue")
    f.add(box(400, 350, 800, 100, "系统总线（AHB / APB1 / APB2 均为 1 分频）",
              '<div style="display:flex;justify-content:space-around;text-align:center;margin-top:4px">'
              '<div><div class="mono" style="font-size:24px;font-weight:800">160 MHz</div><div>HCLK / SysTick 1 ms</div></div>'
              '<div><div class="mono" style="font-size:24px;font-weight:800">160 MHz</div><div>PCLK1 / PCLK2</div></div>'
              '<div><div class="mono" style="font-size:24px;font-weight:800">160 MHz</div><div>APB1/2 Timer Clock</div></div></div>', "blue"))
    f.arr([(960, 274), (960, 302), (800, 302), (800, 346)], "blue")
    cards = [
        (56, 520, 340, 200, "TIM1 → PWM + ADC 触发", "orange",
         '<p class="mono">中心对齐 · PSC=1 · ARR=7999 · RCR=1</p>'
         '<p class="mono" style="font-size:20px;color:#c2410c"><b>10 kHz PWM / FOC</b></p>'
         '<p>CCR4 = 7998，OC4REF → ADC1/ADC2 注入组；RCR=1（每个完整 PWM 周期一次中断）；死区 120。</p>'),
        (428, 520, 340, 200, "ADC1 / ADC2", "teal",
         '<p>ADC 时钟源：SYSCLK 160 MHz，异步 ÷4</p>'
         '<p class="mono" style="font-size:20px;color:#0f766e"><b>40 MHz ADC Clock</b></p>'
         '<p>12-bit，注入组采样 6.5 周期；与 PWM 同步触发，避开开关噪声。</p>'),
        (800, 520, 340, 200, "TIM4 → Hall 捕获", "green",
         '<p class="mono">PSC=50 · ARR=65535 · Hall 模式</p>'
         '<p class="mono" style="font-size:20px;color:#15803d"><b>3.2 MHz 计数</b></p>'
         '<p>60° 电角度时间 = capture/3.2M；16 位满量程 ≈ 20.5 ms，对应机械转速下限约 244 rpm（2 对极）。</p>'),
        (1172, 520, 372, 200, "USART3 / FDCAN1 / SysTick", "purple",
         '<p><b>USART3：</b>PCLK1 160 MHz → <span class="mono">921600-8N1</span></p>'
         '<p><b>FDCAN1：</b>160 MHz ÷ 20 ÷ (1+10+5) = <span class="mono"><b>500 kbps</b></span>（Classic，采样点 68.75%）</p>'
         '<p><b>SysTick：</b>1 ms 中断（优先级 15）→ <span class="mono">medium_freq_task()</span> 1 kHz</p>'),
    ]
    for x, y, w, h, t, c, b in cards:
        f.add(box(x, y, w, h, t, b, c))
        f.arr([(800, 454), (800, 486), (x + w / 2, 486), (x + w / 2, 516)], "gray", width=2.5)
    f.add(box(56, 750, 1488, 62, "",
              '<p style="font-size:17px;margin:2px 0"><b>时序一致性检查：</b>'
              '电流环 Ts=100 µs ↔ 10 kHz ADC ISR ✔ &nbsp;&nbsp; 转速环 Ts=1 ms ↔ 1 kHz SysTick ✔ &nbsp;&nbsp; '
              'Hall 角度外推 foc_freq=10000 Hz ↔ FOC 10 kHz ✔ &nbsp;&nbsp; 电机极对数=2（4 极）✔</p>', "slate"))


# ------------------------------------------------------------------ Fig 05
@figure(1540, 880, "05 · CubeMX 重新生成安全规则", "哪些文件会被覆盖？把代码写在“安全区”里",
        "CubeMX 重新生成只重写生成文件与 USER CODE 之外的内容；只要遵守“生成文件只在 USER CODE 内写、自己的模块放 User/”，就不会丢代码。",
        "根 CMakeLists.txt 由 CubeMX 仅首次生成，之后不会覆盖；cmake/stm32cubemx/CMakeLists.txt 每次生成都会重写，禁止手改。")
def fig05(f):
    f.add(box(56, 160, 370, 250, "CubeMX（*.ioc）",
              '<p>修改引脚 / 时钟 / 外设 / 中间件后点击 <b>Generate Code</b>。</p>'
              '<p>建议：生成前提交 Git；确认 <span class="mono">ProjectManager.KeepUserCode=true</span>；勾选 <b>Keep User Code when re-generating</b>。</p>', "orange"))
    f.add(box(56, 450, 370, 360, "重新生成会覆盖 / 重写",
              '<p><span class="tag red">覆盖</span> <span class="mono">Core/Src/*.c</span>、<span class="mono">Core/Inc/*.h</span> 中 USER CODE 之外的代码</p>'
              '<p><span class="tag red">覆盖</span> <span class="mono">cmake/stm32cubemx/CMakeLists.txt</span>（源文件/驱动清单）</p>'
              '<p><span class="tag red">覆盖</span> <span class="mono">Drivers/</span>（及已启用的 <span class="mono">Middlewares/</span>，按配置更新）</p>'
              '<p><span class="tag orange">仅首次</span> 根 <span class="mono">CMakeLists.txt</span>、<span class="mono">CMakePresets.json</span>、链接脚本、启动文件</p>'
              '<p><span class="tag green">不触碰</span> <span class="mono">User/</span>、<span class="mono">.vscode/</span>、<span class="mono">.settings/</span>、README、自定义文件</p>', "red"))
    f.add(box(490, 160, 520, 650, "main.c 的安全边界（示意）",
              '<div class="code" style="height:572px;font-size:14.5px;line-height:1.5;padding:14px 16px">'
              '<span class="g">/* USER CODE BEGIN Includes */</span>\n'
              '#include "main.h"\n'
              '#include "hall_sensor.h"   <span class="c">// 安全：重新生成保留</span>\n'
              '<span class="g">/* USER CODE END Includes */</span>\n\n'
              '<span class="w">// ↓ 危险区：USER CODE 之外，重新生成会被覆盖</span>\n'
              'int main(void) {\n'
              '  HAL_Init();\n'
              '  SystemClock_Config();\n'
              '  MX_GPIO_Init();\n'
              '  <span class="g">/* USER CODE BEGIN 2 */</span>\n'
              '  hall_sensor_init(&amp;g_hall, ...);  <span class="c">// 安全</span>\n'
              '  current_loop_init(&amp;g_curr_loop);  <span class="c">// 安全</span>\n'
              '  <span class="g">/* USER CODE END 2 */</span>\n'
              '  while (1) {\n'
              '    <span class="g">/* USER CODE BEGIN 3 */</span>\n'
              '    <span class="g">/* USER CODE END 3 */</span>\n'
              '  }\n'
              '}\n\n'
              '<span class="g">/* USER CODE BEGIN 4 */</span>\n'
              'void HAL_ADCEx_InjectedConvCpltCallback(...) {\n'
              '  <span class="c">// FOC 高频任务 / 状态机 / 回调都写在 USER CODE 4 内</span>\n'
              '}\n'
              '<span class="g">/* USER CODE END 4 */</span></div>', "green"))
    f.add(box(1044, 160, 440, 310, "独立模块与构建配置（永久安全）",
              '<p><b>User/Inc/</b>：9 个 FOC 头文件（移植自旧工程）；<b>User/Src/</b>：以后新增 .c 放这里</p>'
              '<p><b>根 CMakeLists.txt</b>：只在这里加用户源文件 / include / 库</p>'
              '<div class="code" style="font-size:13px;padding:12px 14px">'
              'target_include_directories(${PROJECT_NAME} PRIVATE\n'
              '    User/Inc)  <span class="c"># 已有：User/Inc</span>\n'
              'target_sources(${PROJECT_NAME} PRIVATE\n'
              '    User/Src/my_app.c)  <span class="c"># 以后新增 .c</span>\n'
              'target_link_libraries(${PROJECT_NAME}\n'
              '    stm32cubemx m)</div>', "blue"))
    f.add(box(1044, 500, 440, 310, "重新生成后的标准检查清单",
              '<ol><li><span class="mono">git diff --stat</span>：确认只改了预期的生成文件。</li>'
              '<li>检查 <span class="mono">main.c</span> / <span class="mono">stm32g4xx_it.c</span> 的 USER CODE 仍在。</li>'
              '<li>检查根 <span class="mono">CMakeLists.txt</span> 的 <span class="mono">User/Inc</span> 仍在。</li>'
              '<li>删除 <span class="mono">build/</span> 后重新配置/构建（CubeMX 可能增删源文件）。</li>'
              '<li>重启 clangd，确认 <span class="mono">compile_commands.json</span> 更新。</li>'
              '<li>若 CubeMX 提示固件包版本迁移：<b>Continue</b> 保持旧版兼容，<b>Migrate</b> 升级到 V1.6.3，二选一后生成。</li></ol>', "purple"))
    f.arr([(430, 285), (486, 285)], "orange", label="Generate Code", lx=414, ly=244)
    f.arr([(430, 630), (486, 630)], "red")
    f.arr([(1014, 315), (1040, 315)], "blue", width=2)


# ------------------------------------------------------------------ Fig 06
@figure(1600, 910, "06 · 构建系统", "CMake + Ninja + Bundles：一次配置，离线可重复构建",
        "VS Code 中点击“生成”或命令行 cube-cmake，都会经 cube 包装器解析本地 Bundles，然后由 CMake 生成 Ninja 构建文件并调用 arm-none-eabi-gcc。",
        "本机实测：CMake 4.0.1+st.3、Ninja 1.13.1+st.1、GCC 14.3.1+st.2；Debug RAM 3232 B (9.86%) / FLASH 51928 B (39.62%)。")
def fig06(f):
    f.add(box(56, 160, 370, 210, "输入文件（工程根目录）",
              '<p class="mono" style="font-size:15px">CMakeLists.txt<br>CMakePresets.json<br>cmake/gcc-arm-none-eabi.cmake<br>cmake/stm32cubemx/CMakeLists.txt<br>STM32G431xx_FLASH.ld<br>User/Inc + Core/Src</p>', "blue"))
    f.add(box(56, 430, 370, 260, "VS Code / CMake Tools",
              '<p><b>方式 A：</b>选择配置预设 <span class="mono">Debug</span>，点击状态栏“生成”或按 <span class="mono">F7</span>。</p>'
              '<p><b>方式 B：</b>命令面板 <span class="mono">CMake: Build</span>。</p>'
              '<p><b>方式 C：</b>离线终端（按手册配置 PATH）：</p>'
              '<div class="code" style="font-size:13px;padding:10px 12px">cube-cmake --preset Debug\ncube-cmake --build --preset Debug</div>', "teal"))
    f.add(box(520, 160, 460, 250, "cube 包装器 → 本地 Bundles（离线）",
              '<p><span class="mono">cube.exe</span>（扩展 Core resources/binaries）与 '
              '<span class="mono">cube-cmake.exe</span>（Build CMake resources）负责把 Bundle 加入 PATH：</p>'
              '<p><span class="chip">cmake 4.0.1+st.3</span><span class="chip">ninja 1.13.1+st.1</span>'
              '<span class="chip">gnu-tools 14.3.1+st.2</span><span class="chip">st-arm-clangd 19.1.2+st.3</span></p>'
              '<p class="mono" style="font-size:14px">%LOCALAPPDATA%\\stm32cube\\bundles\\&lt;name&gt;\\&lt;version&gt;\\...</p>', "purple"))
    f.add(box(520, 470, 460, 220, "CMake 配置（Debug）",
              '<div class="code" style="font-size:13.5px;padding:12px 14px">'
              'cube-cmake -DCMAKE_BUILD_TYPE=Debug \\\n'
              '  -DCMAKE_TOOLCHAIN_FILE=cmake/gcc-arm-none-eabi.cmake \\\n'
              '  -DCMAKE_EXPORT_COMPILE_COMMANDS=TRUE \\\n'
              '  -S . -B build/Debug -G Ninja</div>'
              '<p style="margin-top:8px">配置输出：<span class="mono">build/Debug/build.ninja</span>、'
              '<span class="mono">compile_commands.json</span>、<span class="mono">CMakeCache.txt</span></p>', "orange"))
    f.add(box(1044, 160, 500, 250, "阶段 1：配置与索引",
              '<p><b>clangd：</b>读取 <span class="mono">.clangd</span> 指向的 <span class="mono">build/Debug/compile_commands.json</span>，'
              '结合 <span class="mono">--query-driver</span> 自动获取 GCC 系统头路径，提供补全 / 跳转 / 内联参数提示。</p>'
              '<p><b>CMake Tools：</b>生成并解析项目 API，驱动状态栏预设、目标选择与构建按钮。</p>'
              '<p><b>注意：</b>必须先成功配置一次，clangd 的红波浪线才会消失。</p>', "blue"))
    f.add(box(1044, 470, 500, 280, "阶段 2：编译、链接与产物",
              '<p>Ninja 调用 <span class="mono">arm-none-eabi-gcc</span> 编译 Core/Drivers 与 User 头文件，链接生成：</p>'
              '<div class="code" style="font-size:13.5px;padding:12px 14px">build/Debug/STM32G4_FOC_SpeedLoop.elf\nbuild/Debug/STM32G4_FOC_SpeedLoop.map\nbuild/Debug/.su  <span class="c"># -fstack-usage 栈用量</span></div>'
              '<p style="margin-top:8px">链接脚本打印 <span class="mono">Memory region Used Size…</span>；Build Analyzer 读取 .map 统计区域与符号；'
              '调试器加载 .elf 烧录并设置断点。</p>', "green"))
    f.arr([(430, 265), (516, 265)], "blue", label="读取", lx=438, ly=230)
    f.arr([(430, 560), (516, 560)], "gray", dashed=True)
    f.arr([(750, 414), (750, 466)], "purple", label="解析工具路径", lx=764, ly=424)
    f.arr([(984, 285), (1040, 285)], "blue", label="compile_commands", lx=990, ly=250)
    f.arr([(984, 580), (1040, 580)], "green", label="ninja", lx=1000, ly=548)
    f.add(box(56, 770, 1488, 86, "",
              '<p style="font-size:15px;margin:2px 0"><b>调试提示：</b>若提示“无法获取生成目录”，先执行 '
              '<span class="mono">CMake: Select Configure Preset → Debug</span>；若出现 <span class="mono">Manually-specified variables were not used: CMAKE_COMMAND</span>，'
              '是旧工程 <span class="mono">.vscode/settings.json</span> 中 <span class="mono">-DCMAKE_COMMAND=cube-cmake</span> 的无害提示，可忽略或删除该项。</p>', "slate"))


# ------------------------------------------------------------------ Fig 07
@figure(1600, 900, "07 · 构建结果（本机实测）", "从零构建的实例工程：Debug / Release 均零警告通过",
        "验证环境：Windows 11 x64 + VS Code 1.151.1 + STM32CubeIDE for VS Code 3.12.0 + CubeMX 6.18.1（FW_G4 V1.6.3）+ cube-cmake 4.0.1+st.3 + GCC 14.3.1+st.2。",
        "可复现命令：cube-cmake --preset Debug && cube-cmake --build --preset Debug；Release 同理。当前环境未连接 ST-Link/电机板，上板运行需按第 7、10.10 节连接硬件。")
def fig07(f):
    f.add(box(56, 150, 720, 320, "Debug 构建输出（CMake + Ninja）",
              '<div class="code" style="font-size:14.5px;line-height:1.55;padding:14px 18px;height:240px">'
              '<span class="c">-- Build type: Debug</span>\n'
              '<span class="c">-- The C compiler identification is GNU 14.3.1</span>\n'
              '[43/43] Linking C executable STM32G4_FOC_SpeedLoop.elf\n'
              'Memory region         Used Size  Region Size  %age Used\n'
              '             RAM:        3240 B        32 KB       9.89%\n'
              '           FLASH:       53100 B       128 KB      40.51%\n'
              '<span class="c"># 0 warnings / 0 errors；生成 compile_commands.json（42 条编译命令）</span></div>', "green"))
    f.add(box(816, 150, 728, 320, "内存占用对比（arm-none-eabi-size）",
              '<p style="margin-bottom:6px"><b>RAM（32 KB）</b>　Debug = Release = 3240 B（9.89%）</p>'
              '<div style="height:24px;background:#e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:14px">'
              '<div style="width:9.89%;height:100%;background:#2563eb"></div></div>'
              '<p style="margin-bottom:6px"><b>FLASH（128 KB）</b></p>'
              '<p style="font-size:15px">Debug：53100 B（40.51%）—— <span class="mono">-O0 -g3</span>，含调试信息</p>'
              '<div style="height:24px;background:#e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:10px">'
              '<div style="width:40.51%;height:100%;background:#f59e0b"></div></div>'
              '<p style="font-size:15px">Release：29892 B（22.81%）—— <span class="mono">-Os</span>，代码体积减少 43.7%</p>'
              '<div style="height:24px;background:#e2e8f0;border-radius:8px;overflow:hidden">'
              '<div style="width:22.81%;height:100%;background:#16a34a"></div></div>', "orange"))
    f.add(box(56, 500, 720, 300, "验证清单（离线可重复）",
              '<table class="t"><tr><th>检查项</th><th>结果</th></tr>'
              '<tr><td>CubeMX 6.18.1 从零生成工程（FW_G4 V1.6.3）</td><td><span class="tag green">完成</span></td></tr>'
              '<tr><td>CMake 配置（Debug / Release 预设）</td><td><span class="tag green">通过</span></td></tr>'
              '<tr><td>编译与链接（GCC 14.3.1+st.2、Ninja 1.13.1）</td><td><span class="tag green">通过，0 警告</span></td></tr>'
              '<tr><td>ELF 关键符号（foc_high_freq_task / medium_freq_task / callbacks）</td><td><span class="tag green">已生成</span></td></tr>'
              '<tr><td>clangd 19.1.2 索引（compile_commands.json 42 条）</td><td><span class="tag green">0 errors</span></td></tr>'
              '<tr><td>ST-Link 调试 / 电机上板运行</td><td><span class="tag orange">待连接硬件验证</span></td></tr></table>', "slate"))
    f.add(box(816, 500, 728, 300, "关键文件与大小",
              '<p class="mono" style="font-size:15px;line-height:1.7">build/Debug/STM32G4_FOC_SpeedLoop.elf&nbsp;&nbsp;1,552,040 B（含符号）<br>'
              'build/Debug/STM32G4_FOC_SpeedLoop.map&nbsp;&nbsp;880,123 B<br>'
              'build/Release/STM32G4_FOC_SpeedLoop.elf&nbsp;&nbsp;77,460 B（Flash 占用 29,892 B）<br>'
              'build/Debug/compile_commands.json&nbsp;&nbsp;42 条编译命令</p>'
              '<p><b>符号核对：</b><span class="mono">foc_high_freq_task</span>、<span class="mono">medium_freq_task</span>、'
              '<span class="mono">HAL_ADCEx_InjectedConvCpltCallback</span>、<span class="mono">hall_sensor_update</span> 均在 ELF 中。</p>'
              '<p><b>构建命令：</b>cube-cmake --preset Debug → cube-cmake --build --preset Debug；Release 预设同理。</p>', "blue"))


# ------------------------------------------------------------------ Fig 08
@figure(1600, 810, "08 · 代码索引", "clangd 如何理解 STM32 工程：从 compile_commands 到智能编辑",
        "STM32Cube 扩展默认关闭 Microsoft C/C++ IntelliSense，改用 ST 定制的 st-arm-clangd 19.1.2；它完全依赖构建系统生成的编译数据库。",
        "关键点：先成功 Build/Configure 生成 compile_commands.json → clangd 才能正确解析头文件与宏；修改 CMake 后需重启 clangd。")
def fig08(f):
    f.add(box(56, 160, 420, 230, "输入 1：编译数据库",
              '<p class="mono" style="font-size:15px">build/Debug/compile_commands.json</p>'
              '<p>由 CMake 在配置阶段生成（<span class="mono">CMAKE_EXPORT_COMPILE_COMMANDS TRUE</span>），记录每个 .c 的完整编译命令、宏定义（STM32G431xx / USE_HAL_DRIVER / DEBUG）与 -I 路径。</p>'
              '<p>根目录 <span class="mono">.clangd</span>：<br><span class="mono">CompileFlags: CompilationDatabase: build/Debug</span></p>', "teal"))
    f.add(box(56, 430, 420, 300, "输入 2：clangd 启动配置",
              '<p><span class="mono">.vscode/settings.json</span></p>'
              '<div class="code" style="font-size:13px;padding:12px 14px">"stm32cube-ide-clangd.path": "cube",\n"stm32cube-ide-clangd.arguments": [\n  "starm-clangd",\n  "--query-driver=.../arm-none-eabi-gcc*"\n]</div>'
              '<p style="margin-top:8px"><span class="mono">--query-driver</span> 让 clangd 自动探测 GCC 内置头文件（stdint.h、math.h 等），避免 <span class="mono">stdint.h not found</span>。</p>', "blue"))
    f.add(box(560, 160, 460, 230, "st-arm-clangd 19.1.2（Bundle）",
              '<p>通过 <span class="mono">cube starm-clangd</span> 解析工程，在后台建立 AST 与符号索引（缓存位于 <span class="mono">build/Debug/.cache/clangd</span>）。</p>'
              '<p>状态栏显示 <span class="mono">clangd: idle</span> 表示索引完成；构建后首次打开大工程可能需要数秒。</p>'
              '<p><b>常用命令：</b>重启 / 关闭 clangd；打开 AST、查看类型层次、查看内存占用、切换头文件/源文件。</p>', "purple"))
    f.add(box(560, 430, 460, 250, "在编辑器中得到什么",
              '<ul><li><b>补全与参数提示：</b>函数调用处显示参数名（如 <span class="mono">hall: &amp;g_hall</span>）</li>'
              '<li><b>跳转：</b>F12 转到定义、Alt+F12 预览定义、Shift+F12 查找引用</li>'
              '<li><b>悬停：</b>显示函数注释、结构体字段、宏展开</li>'
              '<li><b>语义高亮与未激活区：</b>区分宏/变量/函数；<span class="mono">#if 0</span> 等灰显</li>'
              '<li><b>诊断：</b>语法与包含错误实时提示（前提：compile_commands 正确）</li></ul>', "green"))
    f.add(box(1080, 160, 464, 520, "失败时的排查顺序",
              '<ol style="font-size:16px;line-height:1.7">'
              '<li>确认 <span class="mono">build/Debug/compile_commands.json</span> 存在且时间戳更新。</li>'
              '<li>检查 <span class="mono">.clangd</span> 的 <span class="mono">CompilationDatabase</span> 路径与当前预设一致（Debug / Release）。</li>'
              '<li>检查 <span class="mono">--query-driver</span> 中 GCC 版本路径是否存在（本机 14.3.1+st.2）。</li>'
              '<li>确认 <span class="mono">C_Cpp.intelliSenseEngine</span> 为 <span class="mono">disabled</span>，避免两套引擎冲突。</li>'
              '<li>命令面板执行 <span class="mono">STM32Cube clangd: Restart</span>。</li>'
              '<li>仍不行：查看 Output → <span class="mono">clangd</span> 日志 / 设置 <span class="mono">stm32cube-ide-clangd.trace</span>。</li>'
              '<li>临时兜底：在 <span class="mono">stm32cube-ide-clangd.fallbackFlags</span> 加 <span class="mono">-I...</span>（不推荐长期使用）。</li></ol>'
              '<p style="margin-top:12px;background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:10px 12px;color:#9a3412">'
              '<b>注意：</b>代码能编译（Build 通过）但编辑器报红，几乎都是 clangd 索引/配置问题，不是代码错误。</p>', "orange"))
    f.arr([(476, 275), (556, 275)], "teal")
    f.arr([(476, 555), (556, 555)], "blue")
    f.arr([(1020, 275), (1076, 275)], "purple")
    f.arr([(1020, 555), (1076, 555)], "green")
    f.arr([(790, 390), (790, 426)], "purple", both=True)


# ------------------------------------------------------------------ Fig 09
@figure(1600, 880, "09 · 调试链路", "ST-Link 调试架构：从 F5 到芯片 SWD 接口",
        "扩展内置 ST 提供的 DAP 调试适配器，不再需要手写 OpenOCD/GDB 脚本；launch.json 只需声明 type=stlinkgdbtarget 与镜像来源。",
        "当前环境未连接 ST-Link 与目标板；本节配置已随实例工程提供，连接硬件后可直接复用。")
def fig09(f):
    y0, h0, w0 = 150, 255, 350
    xs = [56, 432, 808, 1184]
    f.add(box(xs[0], y0, w0, h0, "VS Code 调试前端",
              '<p class="mono" style="font-size:13px;line-height:1.5;margin-top:2px">"type": "stlinkgdbtarget"<br>'
              '"preBuild": "${command:...build}"<br>"runEntry": "main"<br>'
              '"liveWatch": {enabled: true, samplesPerSecond: "4"}</p>'
              '<p style="font-size:14.5px"><b>界面：</b>断点 · 单步 · 变量/监视 · 调用栈 · 寄存器 · Live Watch · 故障寄存器</p>', "blue"))
    f.add(box(xs[1], y0, w0, h0, "ST DAP 调试适配器",
              '<p>模块：<span class="mono">debug-core 1.6.0</span> + <span class="mono">debug-stlink-gdbserver 1.6.0</span></p>'
              '<p>调试类型：<span class="mono">stlinkgdbtarget</span>（另有 jlink / openocd / generic）</p>'
              '<p>职责：解析 launch.json、启动 GDB 与 GDB Server、桥接 VS Code DAP 消息与事件。</p>', "purple"))
    f.add(box(xs[2], y0, w0, h0, "GDB + ST-LINK GDB Server",
              '<p>GDB：<span class="mono">arm-none-eabi-gdb 14.3.1+st.2</span></p>'
              '<p>GDB Server：<span class="mono">ST-LINK_gdbserver 7.14.0+st.2</span>（本地离线 Bundle）</p>'
              '<p>烧录：STM32CubeProgrammer 2.24.0 算法下载 ELF/HEX；支持校验、增量烧录、connect under reset。</p>', "teal"))
    f.add(box(xs[3], y0, w0, h0, "ST-Link 调试器",
              '<p>接口：<b>SWD</b>（默认），信号 SWDIO / SWCLK / GND / 3V3（建议接 NRST）。</p>'
              '<p>接口频率默认 4 MHz，可在 launch.json 用 <span class="mono">interfaceFrequency</span> 调低。</p>'
              '<p>驱动：ST-Link USB 驱动（扩展侧栏安装/检查）；固件可命令面板升级。</p>', "orange"))
    for i in range(3):
        f.arr([(xs[i] + w0 + 2, y0 + 128), (xs[i + 1] - 2, y0 + 128)], ["blue", "purple", "teal"][i])
    f.add(box(56, 455, 480, 210, "外设寄存器视图",
              '<p>读取芯片 <b>SVD 描述文件</b>（DFP Pack 提供，如 STM32G4 系列），直接查看/修改外设寄存器位。</p>'
              '<p>常用：TIM1→CCR1/2/3、ARR、BDTR；ADC1/2→JDR1/2、ISR；GPIOA/B→IDR/ODR；OPAMP / COMP / DAC / USART3。</p>', "green"))
    f.add(box(560, 455, 480, 210, "Live Watch 实时监视",
              '<p>对 <span class="mono">volatile</span> 全局变量按固定采样率（默认 4 次/秒）轮询，不暂停 CPU。</p>'
              '<p>适合观察 <span class="mono">g_dbg_v_bus / g_dbg_ia / g_dbg_iq / g_dbg_speed / g_dbg_cl_state</span> 等运行中变化量。</p>'
              '<p>局部变量在栈帧外无法访问，因此工程提供镜像全局量。</p>', "purple"))
    f.add(box(1064, 455, 470, 210, "辅助观测与维护",
              '<p><b>Fault Analyzer：</b>解析 HardFault/BusFault/MemManage/UsageFault 状态寄存器。</p>'
              '<p><b>Serial Monitor：</b>USART3（PB10/PB11，921600-8N1）串口日志。</p>'
              '<p><b>STM32CubeProgrammer CLI：</b>整片擦除、读保护、独立烧录 HEX/BIN。</p>', "blue"))
    f.arr([(296, 408), (296, 451)], "green", dashed=True, label="SVD 寄存器", lx=306, ly=418, width=2.5)
    f.arr([(800, 408), (800, 451)], "purple", dashed=True, label="DAP 读内存", lx=812, ly=418, width=2.5)
    f.arr([(1500, 408), (1500, 448), (1568, 448), (1568, 675), (1350, 675), (1350, 706)], "orange", width=2.8)
    f.add('<div class="lbl" style="left:1508px;top:414px">SWD</div>')
    f.add(box(56, 705, 1488, 105, "目标芯片：STM32G431CBU6（Cortex-M4F, 128 KB Flash / 32 KB RAM）",
              '<p style="font-size:17px;margin:4px 0">PA13 = SWDIO，PA14 = SWCLK，PG10 = NRST；调试期间 SWD 引脚不可被用户代码重配置为普通 GPIO。'
              '串口观测用 USART3（PB10 TX / PB11 RX，921600-8N1）；若用 USB-TTL 或 ST-Link VCP，在 Serial Monitor 选择对应 COM 口。</p>', "slate"))


# ------------------------------------------------------------------ Fig 10
@figure(1600, 900, "10 · 调试界面导览", "调试会话界面各区域作用（ST 官方导览截图 + 中文标注）",
        "截图来源于本机安装的 STM32CubeIDE for VS Code 扩展导览（另一示例工程），用于说明界面布局；本项目调试时会显示相同区域。",
        "连接 ST-Link 后按 F5 启动本节所示调试界面；建议先在 main() 或 foc_high_freq_task() 设置断点。")
def fig10(f):
    img = "file:///" + os.path.join(OUT, "st_official_debug_ui.png").replace("\\", "/")
    f.add(f'<img src="{img}" style="position:absolute;left:56px;top:150px;width:1150px;height:auto;border-radius:12px;border:1px solid #cbd5e1;z-index:2">')
    for n, x, y in [(1, 150, 256), (2, 150, 468), (3, 150, 600), (4, 150, 700), (5, 680, 820), (6, 600, 510)]:
        f.add(f'<div class="numdot" style="left:{x}px;top:{y}px">{n}</div>')
    f.add(box(1240, 150, 304, 715, "界面区域说明",
              '<ol style="font-size:15px;line-height:1.55;padding-left:20px">'
              '<li><b>变量 / 监视（Variables / Watch）：</b>局部变量、寄存器值、手动添加的表达式。</li>'
              '<li><b>调用栈（Call Stack）：</b>当前停在哪个函数、哪一行；可切换栈帧查看上层局部变量。</li>'
              '<li><b>断点（Breakpoints）：</b>文件/行号列表，可启用、禁用、条件断点、日志点。</li>'
              '<li><b>STM32Cube 故障状态寄存器：</b>HardFault、BusFault、MemManage、UsageFault 等一键展开，定位死机原因。</li>'
              '<li><b>调试控制台：</b>GDB / 烧录器日志（下载、断点、复位信息）。</li>'
              '<li><b>STM32Cube 寄存器树：</b>按外设浏览/修改 TIM1、ADC、GPIO 等寄存器，需 DFP SVD 支持。</li>'
              '</ol>'
              '<p style="margin-top:10px;background:#eef4ff;border:1px solid #c7d9ff;border-radius:10px;padding:9px 10px;color:#1e3a8a;font-size:14px">'
              '本工程调试时还可在侧栏打开 <b>STM32Cube 实时监视</b>，无需暂停即可读取调试变量。</p>', "blue"))


# ------------------------------------------------------------------ Fig 11
@figure(1600, 1080, "11 · 实例硬件架构", "STM32G431 电机控制板 V1.0 硬件框图与引脚映射",
        "依据《STM32G4开发板原理图.pdf》（V1.0，2023-09-03）整理；所有外设配置与 CubeMX 工程一一对应。",
        "完整原理图见 docs/reference/STM32G4开发板原理图.pdf 与 docs/images/hardware_schematic.png；电流系数 0.02197265625 A/LSB、母线分压比 26 均来自旧工程标定。")
def fig11(f):
    f.add(box(56, 150, 400, 270, "驱动 + 三相全桥（功率级）",
              '<p><b>FD6288T</b> 三相半桥栅极驱动器（+12 V 供电）</p>'
              '<p>输入：HIN1/2/3、LIN1/2/3 ← TIM1_CH1/2/3 + CH1N/2N/3N（互补 PWM，死区 120）</p>'
              '<p>输出：6× <b>BSC0702LS</b> MOSFET 三相全桥 → OUTU / OUTV / OUTW → 电机接口 CN1</p>'
              '<p>硬件刹车：COMP1 输出 → TIM1_BRK，过流立即封波</p>', "orange"))
    f.add(box(56, 450, 400, 340, "三相电流采样（5 mΩ 分流）",
              '<p style="font-size:15px">R42 / R43 / R44 = <b>5 mΩ</b> 采样电阻（U/V/W 下桥）</p>'
              '<p style="font-size:15px">差分信号 SESU/SESV/SESW_P/N → 片内 <b>OPAMP1/2/3</b>（Standalone）</p>'
              '<p style="font-size:15px">A：OPAMP1 → PA2 → <b>ADC1_IN3</b>（注入 rank1 → JDR1）<br>'
              'B：OPAMP2 → PA6 → <b>ADC2_IN3</b>（注入 rank1 → JDR1）<br>'
              'C：OPAMP3 → PB1 → <b>ADC1_IN12</b>（注入 rank2 → JDR2）</p>'
              '<p style="font-size:15px">换算：I = (raw − offset) × <b>0.02197265625 A/LSB</b></p>', "teal"))
    f.add(box(56, 820, 400, 120, "电流环采样时序",
              '<p style="font-size:15px">TIM1_CC4（CCR4=7998）在 PWM 周期末触发 ADC1/ADC2 注入组同步采样；ADC1 注入完成中断执行 10 kHz 电流环，避开开关瞬态噪声。</p>', "slate"))
    f.add(box(500, 150, 610, 660, "STM32G431CBU6（UFQFPN48）",
              '<p style="font-size:16px">Cortex-M4F · 128 KB Flash · 32 KB RAM · HSE 24 MHz · SYSCLK 160 MHz</p>'
              '<table class="t" style="margin-top:8px;font-size:14px">'
              '<tr><th>外设</th><th>引脚 / 配置</th><th>用途</th></tr>'
              '<tr><td>TIM1</td><td>PA8/9/10 (CH1-3)<br>PB13/14/15 (CH1N-3N)</td><td>三相互补 PWM 10 kHz，中心对齐，死区 120，BRK=COMP1</td></tr>'
              '<tr><td>TIM4</td><td>PB6/7/8 (CH1/2/3)，Hall 模式</td><td>Hall 异或输入捕获，3.2 MHz，测速 + 绝对扇区</td></tr>'
              '<tr><td>ADC1 + ADC2</td><td>PA2/PA6/PB1 注入；PA0 规则</td><td>三相电流同步采样（TIM1_CC4 触发）+ 母线电压</td></tr>'
              '<tr><td>OPAMP1-3</td><td>PA1/3→PA2；PA7/5→PA6；PB0/2→PB1</td><td>三相电流差分放大</td></tr>'
              '<tr><td>COMP1 + DAC3</td><td>PB1 与 DAC3 内部阈值比较</td><td>硬件过流保护 → TIM1 BRK</td></tr>'
              '<tr><td>DAC1</td><td>PA4</td><td>调试模拟输出</td></tr>'
              '<tr><td>USART3 + DMA1_Ch1</td><td>PB10 TX / PB11 RX</td><td>921600-8N1 调试串口 / printf</td></tr>'
              '<tr><td>FDCAN1</td><td>PA11 RX / PA12 TX</td><td>500 kbps Classic CAN（L9616 收发器，预留）</td></tr>'
              '<tr><td>GPIO / EXTI</td><td>PC13/PC10/PC11 按键；PC6/PC4 LED</td><td>Button3 启停电机；LED 指示</td></tr>'
              '<tr><td>SWD</td><td>PA13 SWDIO / PA14 SWCLK</td><td>ST-Link 下载与调试</td></tr></table>', "blue"))
    f.add(box(1150, 150, 394, 220, "母线电压与辅助电源",
              '<p>VDC 母线 → R45 75 kΩ / R46 3 kΩ 分压 → <b>PA0 / ADC2_IN1</b></p>'
              '<p>Vbus = raw × (3.3 / 4096) × <b>26</b></p>'
              '<p>辅助电源：VDC → SCT2A10 → +12 V → SCT2230 → +5 V → AMS1117-3.3 → +3.3 V（VDDA 经磁珠/电容滤波）</p>', "purple"))
    f.add(box(1150, 400, 394, 220, "Hall 位置传感器接口",
              '<p>电机霍尔 H1/H2/H3 → 上拉 + RC 滤波 → <b>PB8 / PB7 / PB6</b></p>'
              '<p>配置：TIM4 Hall Sensor Interface（XOR + 边沿捕获），中断优先级 1</p>'
              '<p>扇区编码 0x05/0x04/0x06/0x02/0x03/0x01，安装相位补偿 220° 电角度</p>', "green"))
    f.add(box(1150, 650, 394, 350, "通信 / 调试 / 人机接口",
              '<p><b>SWD：</b>PA13/PA14（+ NRST、3V3、GND）</p>'
              '<p><b>USART3：</b>PB10/PB11，921600-8N1，printf 重定向</p>'
              '<p><b>FDCAN1：</b>PA11/PA12 → L9616-TR 收发器 → CAN_L/CAN_H（120 Ω 终端电阻）</p>'
              '<p><b>按键：</b>PC13=Button3（启停），PC10/PC11=Button1/2，EXTI 上升沿，优先级 3</p>'
              '<p><b>LED：</b>PC6=LED1，PC4=LED2（低电平点亮）</p>'
              '<p><b>扩展：</b>SPI/I2C 排针 H16/H17、编码器接口（原理图预留）</p>', "slate"))
    f.arr([(460, 285), (496, 285)], "orange", both=True, width=3)
    f.arr([(460, 600), (496, 600)], "teal", both=True, width=3)
    f.arr([(1114, 250), (1146, 250)], "purple", both=True, width=3)
    f.arr([(1114, 510), (1146, 510)], "green", both=True, width=3)
    f.arr([(1114, 800), (1146, 800)], "gray", both=True, width=3)
    f.add(box(500, 840, 610, 80, "",
              '<p style="font-size:15px;margin:2px 0"><b>重点核对：</b>原理图 U1 标称 STM32G431CBU6；CubeMX 中器件系列应选 STM32G431CBUx（同一系列 128 KB Flash / 32 KB RAM，外设与引脚一致）。</p>', "slate"))


# ------------------------------------------------------------------ Fig 12
@figure(1600, 1020, "12 · 固件软件架构", "分层架构：应用任务 / 纯 C FOC 模块 / CubeMX HAL",
        "CubeMX 生成层只负责“配置与驱动”，应用与算法都在 USER CODE 或 User/ 中；算法模块全部 header-only static inline，便于跨 MCU 移植与单元测试。",
        "代码边界：蓝色 = 用户维护；绿色 = 纯 C 算法模块；橙色 = CubeMX 生成（仅 USER CODE 可改）。")
def fig12(f):
    f.add(box(56, 140, 1488, 180, "① 应用与任务调度层（Core/Src/main.c + stm32g4xx_it.c 的 USER CODE 区）",
              '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:8px">'
              '<div class="mini"><b>foc_high_freq_task()</b><br>10 kHz · ADC 注入完成中断<br>角度外推 → 采样 → 电流环 → 更新 CCR</div>'
              '<div class="mini"><b>medium_freq_task()</b><br>1 kHz · SysTick_Handler<br>状态机 + 转速环 PI → iq_ref</div>'
              '<div class="mini"><b>HAL_TIM_IC_CaptureCallback()</b><br>TIM4 捕获中断（随转速）<br>Hall 测速 / 扇区绝对角 / 角度增量</div>'
              '<div class="mini"><b>HAL_GPIO_EXTI_Callback()</b><br>PC13 按键（Button3）<br>翻转 g_motor_on_off 启停请求</div></div>', "blue"))
    f.add(box(56, 370, 1488, 250, "② 纯 C FOC 算法模块（User/Inc/，header-only，零 HAL 依赖核心）",
              '<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:8px">'
              '<div class="mini"><b>current_loop.h</b><br>电流环 + 状态机<br>Clark/Park → PI → 反Park → SVPWM；IDLE/CALIB/BOOT/RUN/STOP/FAULT</div>'
              '<div class="mini"><b>speed_loop.h</b><br>1 kHz 转速环 PI<br>Kp=0.003389, Ki=0.00144<br>Iq 限幅 ±3 A</div>'
              '<div class="mini"><b>hall_sensor.h</b><br>扇区角度查表<br>一阶 LPF（α=0.3）<br>角度外推 theta_add</div>'
              '<div class="mini"><b>foc_transforms.h</b><br>Clark / Park / 反 Park<br>（αβ ↔ dq 坐标变换）</div>'
              '<div class="mini"><b>svpwm.h</b><br>共模注入 SVPWM<br>参数化 PWM 周期 8000<br>输出 tABC 比较值</div></div>'
              '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:12px">'
              '<div class="mini"><b>pi_controller.h</b><br>通用离散 PI + 抗积分饱和</div>'
              '<div class="mini"><b>current_sense.h</b><br>ADC→A 换算 + 零点校准 + Vbus 换算</div>'
              '<div class="mini"><b>motor_driver.h</b><br>封装 TIM1 三相互补 PWM 启停/占空比</div>'
              '<div class="mini"><b>math_utils.h</b><br>wrap_2pi · fclamp · fsign · LPF · 上升沿</div></div>', "green"))
    f.add(box(56, 690, 1488, 140, "③ CubeMX 生成层 + ST HAL / CMSIS（Core/Src, Core/Inc, Drivers, Middlewares）",
              '<p style="font-size:16px">初始化：<span class="mono">MX_GPIO/DMA/USART3/ADC1/ADC2/OPAMP1-3/TIM1/COMP1/DAC1/DAC3/FDCAN1/TIM4_Init()</span>；'
              '中断入口：<span class="mono">stm32g4xx_it.c</span> 调用 <span class="mono">HAL_*_IRQHandler()</span> 并回调用户函数；'
              'HAL 驱动按需裁剪；数学函数由 newlib-nano <span class="mono">libm</span> 提供（根 CMakeLists 链接 <span class="mono">m</span>），并含系统调用 <span class="mono">syscalls.c/sysmem.c</span>。</p>'
              '<p style="margin-top:6px"><span class="tag orange">重新生成会覆盖</span> 上述生成文件（USER CODE 区除外）与 <span class="mono">cmake/stm32cubemx/CMakeLists.txt</span>；'
              '<span class="tag green">不会触碰</span> User/ 与根 CMakeLists.txt。</p>', "orange"))
    f.add(box(56, 860, 1488, 74, "",
              '<p style="font-size:17px;margin:2px 0;text-align:center"><b>硬件：</b>STM32G431CBU6 · TIM1/TIM4 · ADC1/ADC2 · OPAMP1-3 · COMP1 · DAC1/DAC3 · USART3+DMA · FDCAN1 · GPIO/EXTI · SWD</p>', "slate"))
    f.arr([(800, 324), (800, 366)], "blue", both=True, label="调用", lx=812, ly=332)
    f.arr([(800, 624), (800, 686)], "green", both=True, label="HAL API / 中断回调", lx=812, ly=640)


# ------------------------------------------------------------------ Fig 13
@figure(1600, 970, "13 · 任务时序与优先级", "多速率实时任务：10 kHz 电流环 + 1 kHz 转速环 + 事件中断",
        "STM32G431 单核通过 NVIC 抢占优先级实现分层：ADC 注入（0）最高 → Hall 捕获（1）→ 串口/CAN（2）→ 按键（3）→ SysTick（15）。",
        "注：OFFSET_CALIB 需同时满足 tick≥100 ms 且累计 1600 个 ADC 样本，在 10 kHz 下约 160 ms；状态机随后进入 10 ms 自举充电与 RUN。")
def fig13(f):
    f.add(box(56, 150, 340, 450, "NVIC 抢占优先级（数字越小越高）",
              '<table class="t" style="font-size:14.5px">'
              '<tr><th>优先级</th><th>中断源 → 任务</th></tr>'
              '<tr><td><span class="tag red">0</span></td><td>ADC1_2 → 10 kHz 电流环<br>TIM1_CC / TIM1_UP / TIM1_BRK<br>COMP1_2_3（过流）</td></tr>'
              '<tr><td><span class="tag orange">1</span></td><td>TIM4 → Hall 捕获（测速 + 扇区角度）</td></tr>'
              '<tr><td><span class="tag blue">2</span></td><td>USART3 / FDCAN1_IT0</td></tr>'
              '<tr><td><span class="tag green">3</span></td><td>EXTI15_10 → 按键启停</td></tr>'
              '<tr><td><span class="tag gray">15</span></td><td>SysTick → 1 kHz 中频任务</td></tr></table>'
              '<p style="margin-top:8px;font-size:14px;color:#64748b">SysTick 优先级最低，保证控制中断不被 HAL 时基延迟；中频任务代码需保持短小（微秒级）。</p>', "slate"))
    f.add(box(430, 150, 1114, 240, "① 10 kHz 电流环（每 100 µs 一次，TIM1_CC4 → ADC 注入触发）",
              '<svg width="1050" height="118" viewBox="0 0 1050 118" style="margin-top:2px">'
              '<defs><marker id="ta" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8z" fill="#ea580c"/></marker></defs>'
              '<polyline points="20,90 100,20 180,90 260,20 340,90 420,20 500,90 580,20 660,90 740,20 820,90 900,20 980,90" fill="none" stroke="#2563eb" stroke-width="2.5"/>'
              '<line x1="20" y1="100" x2="1020" y2="100" stroke="#cbd5e1"/>'
              '<g stroke="#ea580c" stroke-width="2" marker-end="url(#ta)">'
              '<line x1="145" y1="20" x2="145" y2="98"/><line x1="305" y1="20" x2="305" y2="98"/>'
              '<line x1="465" y1="20" x2="465" y2="98"/><line x1="625" y1="20" x2="625" y2="98"/>'
              '<line x1="785" y1="20" x2="785" y2="98"/><line x1="945" y1="20" x2="945" y2="98"/></g>'
              '<text x="24" y="114" font-size="12" fill="#64748b">TIM1 中心对齐计数</text>'
              '<text x="300" y="114" font-size="12" fill="#c2410c">CCR4 触发 ADC 注入 → ADC1_2_IRQn</text></svg>'
              '<p style="font-size:15px;margin-top:4px"><b>每个周期（100 µs）：</b>读 JDR1/JDR2 → Hall 角度外推 → 电流换算 + Vbus → Clark/Park → Id/Iq PI → 反 Park → SVPWM → 写 TIM1 CCR1/2/3 → 刷新 g_dbg_*。</p>', "blue"))
    f.add(box(430, 420, 1114, 210, "② 1 kHz 中频任务（每 1 ms 一次，SysTick_Handler → medium_freq_task）",
              '<div style="display:flex;gap:10px;margin-top:8px;align-items:stretch">'
              '<div class="mini" style="flex:1"><b>每 1 ms 执行</b><br>状态机更新 → RUN 时转速环 PI（Kp/Ki, Ts=1 ms）→ 更新 iq_ref</div>'
              '<div class="mini" style="flex:1"><b>零阶保持</b><br>10 kHz 电流环每个周期直接读取最近一次 iq_ref，无需加锁（32-bit float 读写原子）</div>'
              '<div class="mini" style="flex:1"><b>状态切换动作</b><br>校准 / 自举充电 / 停机 / 故障时切换 PWM 输出与校准值搬运</div></div>'
              '<p style="margin-top:10px;color:#64748b;font-size:14px">1000 次 SysTick = 1 s；100 次 = OFFSET_CALIB 的 100 ms 下限（校准样本 1600 点 @10 kHz 决定实际约 160 ms）。</p>', "purple"))
    f.add(box(56, 680, 760, 210, "③ 异步事件中断",
              '<p><b>Hall 捕获（TIM4）：</b>2 对极电机 1000 rpm → 电频率 33.3 Hz → 每电周期 6 次跳变 → 约 <b>200 次/秒</b>中断。'
              '每次更新绝对扇区角（+220°）并计算 theta_add；10 kHz 电流环在每个周期累加外推。</p>'
              '<p><b>按键（EXTI15_10）：</b>PC13 上升沿翻转 g_motor_on_off；机械按键建议在应用层增加去抖。</p>'
              '<p><b>过流（COMP1）：</b>硬件直接触发 TIM1_BRK 封波，同时进入 COMP1_2_3_IRQHandler（优先级 0）。</p>', "green"))
    f.add(box(850, 680, 694, 210, "④ 启动 → 运行时间线（Button3 按下后）",
              '<svg width="640" height="78" viewBox="0 0 640 78">'
              '<rect x="6" y="12" width="86" height="34" rx="6" fill="#fde68a" stroke="#d97706"/><text x="24" y="34" font-size="13" fill="#92400e">IDLE</text>'
              '<rect x="96" y="12" width="252" height="34" rx="6" fill="#bfdbfe" stroke="#2563eb"/><text x="108" y="34" font-size="13" fill="#1e3a8a">OFFSET_CALIB ≈160 ms</text>'
              '<rect x="352" y="12" width="118" height="34" rx="6" fill="#fed7aa" stroke="#ea580c"/><text x="362" y="34" font-size="13" fill="#9a3412">BOOT 10 ms</text>'
              '<rect x="474" y="12" width="158" height="34" rx="6" fill="#bbf7d0" stroke="#16a34a"/><text x="492" y="34" font-size="13" fill="#166534">RUN（闭环 FOC）</text>'
              '<text x="8" y="66" font-size="12" fill="#64748b">CALIB：零矢量 + 采样 1600 点；BOOT：三相下桥臂导通；</text></svg>'
              '<p style="font-size:15px;margin-top:2px"><b>停机：</b>进入 STOP 关闭 PWM，等待 400 ms 后回 IDLE；<b>故障：</b>立即封波，进入 FAULT_NOW → FAULT_OVER。</p>', "orange"))


# ------------------------------------------------------------------ Fig 14
@figure(1600, 940, "14 · 启动状态机", "电机启停状态机：IDLE → OFFSET_CALIB → CHARGE_BOOT → RUN / STOP / FAULT",
        "状态机在 1 kHz 中频任务中推进（原实现来自 ST MCSDK 思路）；高频电流环只根据状态决定是否运行 FOC。",
        "源码：User/Inc/current_loop.h（current_loop_state_machine）与 Core/Src/main.c（medium_freq_task）。")
def fig14(f):
    f.add(box(320, 130, 520, 92, "OFFSET_CALIB 进入动作",
              '<p style="font-size:15px;margin:2px 0">PWM 输出 50% 零矢量；ADC ISR 调用 current_loop_calib_sample() 累加 1600 点；完成后将零点偏移写入 g_currsense。</p>', "blue"))
    f.add(box(890, 130, 570, 92, "RUN 进入动作",
              '<p style="font-size:15px;margin:2px 0">搬运校准偏移到 g_currsense；speed_loop_reset()；清空 Hall 速度滤波历史；PWM 先输出 50% 零矢量，下一 10 kHz 周期进入闭环。</p>', "green"))
    f.add(box(70, 310, 180, 150, "IDLE", '<p>等待启动命令<br>PWM 关闭<br>iq_ref = 0</p>', "gray"))
    f.add(box(320, 285, 280, 205, "OFFSET_CALIB", '<p>零矢量（三相 50%）</p><p>ADC ISR 累加样本<br>1600 点 @10 kHz ≈ 160 ms<br>且 tick ≥ 100 ms</p>', "blue"))
    f.add(box(670, 285, 260, 205, "CHARGE_BOOT", '<p>三相下桥臂导通（CCR=0）</p><p>自举电容预充电<br>持续 10 ms</p>', "orange"))
    f.add(box(1010, 285, 250, 205, "RUN", '<p>10 kHz 电流环 FOC</p><p>1 kHz 转速环 PI</p><p>PWM 正常输出</p>', "green"))
    f.add(box(1010, 590, 250, 155, "STOP", '<p>PWM 关闭<br>计时 400 ms 后回 IDLE</p>', "purple"))
    f.add(box(680, 620, 250, 140, "FAULT_NOW", '<p>立即封波（PWM off）<br>下一 tick 转 FAULT_OVER</p>', "red"))
    f.add(box(320, 620, 280, 140, "FAULT_OVER", '<p>保持封波，等待确认<br>stop_cmd → 清故障回 IDLE</p>', "red"))
    f.arr([(253, 385), (316, 385)], "blue", width=3)
    f.add('<div class="lbl" style="left:98px;top:244px">start_cmd=1（Button3 开）</div>')
    f.arr([(603, 385), (666, 385)], "blue", width=3)
    f.add('<div class="lbl" style="left:486px;top:244px">calib_done &amp;&amp; tick≥100</div>')
    f.arr([(933, 385), (1006, 385)], "orange", width=3)
    f.add('<div class="lbl" style="left:892px;top:244px">tick ≥ 10 ms</div>')
    f.arr([(1135, 494), (1135, 586)], "purple", width=3)
    f.add('<div class="lbl" style="left:1148px;top:520px">stop_cmd=1</div>')
    f.arr([(1010, 660), (990, 660), (990, 790), (160, 790), (160, 464)], "purple", dashed=True, width=2.8)
    f.add('<div class="lbl" style="left:520px;top:776px">tick ≥ 400 ms → IDLE</div>')
    f.arr([(1262, 420), (1340, 420), (1340, 560), (805, 560), (805, 616)], "red", dashed=True, width=2.8)
    f.add('<div class="lbl" style="left:1000px;top:534px">任意状态 fault ≠ 0</div>')
    f.arr([(676, 690), (604, 690)], "red", width=3)
    f.add('<div class="lbl" style="left:596px;top:700px;font-size:12px">自动转</div>')
    f.arr([(316, 680), (160, 680), (160, 464)], "red", dashed=True, width=2.8)
    f.add('<div class="lbl" style="left:56px;top:722px">stop_cmd 确认 → 清故障 → IDLE</div>')
    f.add(box(56, 832, 1488, 70, "",
              '<p style="font-size:15.5px;margin:2px 0"><b>按钮逻辑：</b>Button3(PC13) 上升沿触发 → Motor_state 翻转 → g_motor_on_off=1/0；'
              '<b>停止命令</b> stop_cmd 只在 on→off 的 1 ms 边沿产生一次；<b>故障注入点</b> fault_inject 目前为 CL_FAULT_NONE，后续可接 COMP1/过压/欠压/堵转检测。</p>', "slate"))


# ------------------------------------------------------------------ Fig 15
@figure(1600, 850, "15 · FOC 控制框图", "磁场定向控制（FOC）数据流：10 kHz 电流环 + 1 kHz 速度环",
        "对应实例工程代码：hall_sensor.h → current_sense.h → current_loop.h（Clark/Park/PI/反Park/SVPWM）→ motor_driver.h。",
        "参数：电流环 Kp=0.26, Ki=35.0, Ts=0.0001 s, 输出限幅 ±12.47 V；速度环 Kp=0.003389, Ki=0.00144, Ts=0.001 s, iq_ref 限幅 ±3 A；PWM 周期 8000。")
def fig15(f):
    def blk(x, y, w, h, title, body, color="blue"):
        return box(x, y, w, h, title, f'<p style="font-size:15px;line-height:1.45">{body}</p>', color)
    f.add(blk(56, 160, 280, 200, "速度给定 + Hall 反馈",
              '<b>g_speed_ref = 1000 rpm</b>（机械）<br>模型要求不低于约 1000 rpm<br>'
              'Hall 测速（经 α=0.3 LPF）<br>speed 反馈 → 速度环<br>theta → Park / 反 Park', "slate"))
    f.add(blk(370, 180, 260, 180, "转速环 PI（1 kHz）",
              'Kp=0.003389 · Ki=0.00144<br>Ts = 1 ms<br>输出限幅 ±3 A<br>输出：<b>iq_ref</b>', "purple"))
    f.add(blk(670, 170, 280, 200, "电流环 PI（10 kHz）",
              '<b>Id 轴：</b>Id* = 0 → PI_d → Vd<br><b>Iq 轴：</b>Iq* = iq_ref → PI_q → Vq<br>'
              'Kp=0.26 · Ki=35.0 · Ts=100 µs<br>限幅 ±12.47 V，抗积分饱和', "blue"))
    f.add(blk(990, 170, 260, 200, "反 Park + SVPWM",
              'Vd/Vq + theta → Vα/Vβ<br>共模注入 SVPWM<br>PWM 周期 = 8000（ARR）<br>'
              'Vbus 参与归一化与限幅<br>输出：<b>tA, tB, tC</b>', "teal"))
    f.add(blk(1290, 170, 254, 200, "TIM1 + 三相全桥 + PMSM",
              '中心对齐 10 kHz<br>CH1-3 + CH1N-3N，死区 120<br>FD6288T → 6×MOSFET<br>PMSM：2 对极（4 极）<br>'
              'COMP1 → TIM1_BRK 保护', "orange"))
    f.add(blk(56, 500, 280, 160, "Hall 传感器 + TIM4",
              'PB8/PB7/PB6 扇区码<br>220° 相位补偿<br>一阶 LPF α=0.3<br>theta（电角度）/ speed（rpm）', "green"))
    f.add(blk(370, 500, 280, 160, "电流采样（10 kHz）",
              'OPAMP1/2/3 → ADC1/ADC2 注入<br>Ia: JDR1(ADC1) · Ib: JDR1(ADC2)<br>Ic: JDR2(ADC1)<br>'
              'I = (raw−offset) × 0.02197265625 A/LSB', "teal"))
    f.add(blk(690, 500, 300, 160, "Clark + Park 坐标变换",
              'Clark：Ia/Ib/Ic → Iα/Iβ<br>Park：Iα/Iβ + theta → Id/Iq<br>10 kHz 反馈到 PI_d / PI_q', "green"))
    f.add(blk(1020, 500, 260, 160, "母线电压 Vbus 采样",
              'PA0 → ADC2_IN1 规则组<br>分压比 26<br>Vbus = raw × (3.3/4096) × 26<br>供 SVPWM 调制使用', "purple"))
    f.add(box(56, 720, 1488, 70, "",
              '<p style="font-size:16px;margin:2px 0;text-align:center"><b>闭环：</b>转速误差 → iq_ref → 电流误差 → Vd/Vq → 三相电压 → 电机电流/转速变化；Hall 提供换相角度，ADC 提供电流反馈。</p>', "slate"))
    f.arr([(336, 260), (366, 260)], "slate")
    f.arr([(630, 270), (666, 270)], "purple", label="iq_ref", lx=626, ly=236)
    f.arr([(950, 270), (986, 270)], "blue", label="Vd, Vq", lx=940, ly=236)
    f.arr([(1250, 270), (1286, 270)], "teal", label="tABC", lx=1238, ly=236)
    f.arr([(196, 496), (196, 364)], "green", width=2.8)
    f.add('<div class="lbl" style="left:206px;top:414px">speed 反馈</div>')
    f.arr([(300, 660), (300, 684), (760, 684), (760, 664)], "green", width=2.5)
    f.add('<div class="lbl" style="left:424px;top:665px">theta → Park / 反 Park</div>')
    f.arr([(654, 580), (686, 580)], "teal", width=2.8)
    f.add('<div class="lbl" style="left:642px;top:544px">Ia/Ib/Ic</div>')
    f.arr([(1417, 374), (1417, 470), (354, 470), (354, 600), (366, 600)], "gray", width=2.5)
    f.add('<div class="lbl" style="left:960px;top:442px">三相电流 → 采样</div>')
    f.arr([(840, 496), (840, 374)], "green", width=2.8)
    f.add('<div class="lbl" style="left:852px;top:404px">Id / Iq 反馈</div>')
    f.arr([(1150, 496), (1150, 374)], "purple", dashed=True, width=2.5)
    f.add('<div class="lbl" style="left:1160px;top:404px">Vbus</div>')


# ------------------------------------------------------------------ Fig 16
@figure(1600, 930, "16 · 实例工程结构", "示例工程目录导航：哪些文件归谁维护？",
        "根目录：example/STM32G4_FOC_SpeedLoop（可直接用 VS Code 打开）。工程由 CubeMX 6.18.1 从空 MCU 工程首次生成；User/Inc 是随后在 VS Code 中从零编写的 9 个 FOC 模块，另含 .vscode/.settings 配置。",
        "完整文件可在 VS Code 资源管理器中查看；首次打开先按手册第 4 章选择 Debug 预设并构建。")
def fig16(f):
    tree = (
        '<div class="code" style="position:absolute;left:56px;top:160px;width:880px;height:690px;font-size:15px;line-height:1.58;padding:18px 22px;z-index:2">'
        '<span class="g">STM32G4_FOC_SpeedLoop/</span>\n'
        '├─ <span class="o">STM32G4_FOC_SpeedLoop.ioc</span>    <span class="c"># 从零新建的 CubeMX 配置（6.18.1 / FW_G4 V1.6.3）</span>\n'
        '├─ <span class="o">CMakePresets.json</span>             <span class="c"># Debug / Release 预设（Ninja + GCC 工具链）</span>\n'
        '├─ <span class="o">CMakeLists.txt</span>                <span class="c"># 目标名/用户 include/链接库（在 CubeMX 生成基础上修改）</span>\n'
        '├─ <span class="o">cmake/</span>\n'
        '│  ├─ gcc-arm-none-eabi.cmake      <span class="c"># Cortex-M4F 编译/链接参数</span>\n'
        '│  ├─ starm-clang.cmake             <span class="c"># 备用 Clang 工具链</span>\n'
        '│  └─ <span class="w">stm32cubemx/CMakeLists.txt</span>  <span class="c"># CubeMX 生成，勿手改</span>\n'
        '├─ <span class="w">Core/</span>                          <span class="c"># CubeMX 6.18.1 首次生成：main.c / adc.c / tim.c / ...</span>\n'
        '│  ├─ Inc/                         <span class="c"># 生成头文件（main.h / adc.h / tim.h ...）</span>\n'
        '│  └─ Src/main.c                   <span class="c"># 在 USER CODE 区从零实现应用（启停/FOC 任务/回调）</span>\n'
        '│     Src/stm32g4xx_it.c           <span class="c"># USER CODE 区调用 medium_freq_task()</span>\n'
        '├─ <span class="w">Drivers/</span>                       <span class="c"># STM32G4 HAL 驱动 + CMSIS（CubeMX 生成）</span>\n'
        '├─ <span class="g">User/</span>\n'
        '│  ├─ README.md                    <span class="c"># 模块说明</span>\n'
        '│  └─ Inc/                         <span class="c"># 在 VS Code 中从零编写的 9 个纯 C FOC 模块</span>\n'
        '│     math_utils.h · pi_controller.h · foc_transforms.h · svpwm.h\n'
        '│     hall_sensor.h · current_sense.h · motor_driver.h · speed_loop.h · current_loop.h\n'
        '├─ <span class="b">.vscode/</span>                        <span class="c"># settings.json / launch.json / extensions.json</span>\n'
        '├─ <span class="b">.settings/</span>                       <span class="c"># ide.store.json + bundles 锁定（离线复现）</span>\n'
        '├─ <span class="p">.clangd</span>                         <span class="c"># 指向 build/Debug/compile_commands.json</span>\n'
        '├─ <span class="p">build/</span>                          <span class="c"># 构建产物（Debug / Release，.gitignore 忽略）</span>\n'
        '├─ startup_stm32g431xx.s · STM32G431xx_FLASH.ld · .mxproject\n'
        '└─ README.md                       <span class="c"># 本工程说明与硬件对照</span></div>'
    )
    f.add(tree)
    f.add(box(980, 160, 564, 195, "CubeMX 生成（从空 MCU 工程首次生成）",
              '<p><span class="mono">STM32G4_FOC_SpeedLoop.ioc</span> → 生成 <span class="mono">Core/</span>、<span class="mono">Drivers/</span>、<span class="mono">cmake/stm32cubemx/CMakeLists.txt</span>；'
              '根 CMakeLists / Presets / 启动文件 / 链接脚本仅首次生成。未启用 X-CUBE-ALGOBUILD，因此无 Middlewares 目录。</p>'
              '<p><span class="tag red">只改 USER CODE</span> 其余生成内容不手改；修改外设用 CubeMX 打开 .ioc 重新生成。</p>', "orange"))
    f.add(box(980, 375, 564, 165, "用户维护（永久保留）",
              '<p><span class="mono">User/Inc</span> 9 个头文件 + <span class="mono">main.c</span>/<span class="mono">stm32g4xx_it.c</span> 的 USER CODE 区；'
              '根 <span class="mono">CMakeLists.txt</span> 的 include 与用户源文件列表；<span class="mono">README.md</span>。<br>'
              '算法改动只碰这些位置；新算法模块继续放 <span class="mono">User/</span>。</p>', "green"))
    f.add(box(980, 560, 564, 135, "VS Code / 扩展配置",
              '<p><span class="mono">.vscode/settings.json</span>（cube-cmake、clangd query-driver）、<span class="mono">launch.json</span>（ST-Link 调试 + Live Watch）、'
              '<span class="mono">.settings/</span>（项目 Bundle 版本锁定）。换机器时一并拷贝可保持行为一致。</p>', "blue"))
    f.add(box(980, 715, 564, 135, "构建输出（可删除重建）",
              '<p><span class="mono">build/Debug|Release/</span> 下的 <span class="mono">.elf</span>、<span class="mono">.map</span>、<span class="mono">.su</span>、'
              '<span class="mono">compile_commands.json</span>；删除后重新选择预设 / 构建即可恢复。</p>', "purple"))


# ------------------------------------------------------------------ Fig 17
@figure(1600, 990, "17 · 从零构建总览", "从零构建实例工程：在 VS Code + STM32Cube 官方环境的 9 个步骤",
        "不复制任何旧工程文件：从 CubeMX 新建空 MCU 工程开始，配置外设 → 生成 CMake 骨架 → 在 VS Code 中编写 User/ 模块与应用代码 → 构建/索引/验证。",
        "旧工程 E:\\stm32_src\\STM32G4_FOC_SpeedLoop_2 仅作为硬件外设参数与 FOC 参数（PI、220°、2 对极等）的参考规格，不作为工程来源；新工程 .ioc 为 6.18.1 / FW_G4 V1.6.3 新建。")
def fig17(f):
    steps = [
        ("1", "CubeMX 新建 MCU 工程", "VS Code 侧栏点击“启动 STM32CubeMX”→ File → New Project → 搜索并选择 STM32G431CBUx（UFQFPN48）→ Start Project。", "产物：空白 .ioc（6.18.1）", "blue"),
        ("2", "配置 RCC / SYS / 时钟", "RCC：HSE Crystal 24 MHz；SYS：Serial Wire + SysTick、关闭 Dead Battery；Clock Configuration：PLL /3 ×40 /2 = 160 MHz，AHB/APB=1，电压 Scale1 Boost，Flash 4 WS。", "检查：SYSCLK=160 MHz", "blue"),
        ("3", "配置电机控制外设", "按 CubeMX 左侧分类逐项配置：TIM1、TIM4、ADC1/ADC2、OPAMP1-3、COMP1、DAC1/DAC3、USART3+DMA、FDCAN1、GPIO/EXTI、NVIC。", "产物：完整外设 .ioc", "blue"),
        ("4", "Project Manager + 生成代码", "设置 Project Name=STM32G4_FOC_SpeedLoop、Toolchain=CMake、Compiler=GCC、FW_G4 V1.6.3、Keep User Code；点击 GENERATE CODE，CubeMX 生成全新工程骨架。", "产物：Core/ Drivers/ cmake/", "orange"),
        ("5", "VS Code 打开空骨架并基线构建", "打开 example/STM32G4_FOC_SpeedLoop → 扩展自动发现 → Select Configure Preset: Debug → Build；确认生成的空 main 工程可编译并产生 compile_commands.json。", "产物：build/Debug 基线", "teal"),
        ("6", "从零编写 User/Inc 模块", "在 VS Code 中新建 User/Inc 下 9 个 header-only 模块（math_utils / pi_controller / foc_transforms / svpwm / hall_sensor / current_sense / motor_driver / speed_loop / current_loop）；根 CMakeLists 加 User/Inc 与 m。", "产物：纯 C FOC 算法库", "green"),
        ("7", "在 USER CODE 区实现应用", "main.c：Includes/PD/PV/ USER CODE 2 初始化 / USER CODE 4 任务与回调；stm32g4xx_it.c：SysTick 调用 medium_freq_task()；添加 .vscode / .settings / .clangd。", "产物：完整应用代码", "green"),
        ("8", "构建、索引与验证", "Debug/Release 构建零警告；Build Analyzer 查看 RAM/FLASH；clangd 索引 0 errors；tools/verify_example.ps1 一键复验。", "产物：ELF/MAP/报告", "purple"),
        ("9", "连接 ST-Link 上板调试", "SWD 接线 → F5 启动调试 → 断电检查、限流上电、Live Watch 观察状态机/电流/Hall、Button3 启停、串口日志；当前环境未接硬件，步骤已备好。", "状态：待硬件验证", "red"),
    ]
    xs, ys, w, h = [56, 570, 1084], [150, 385, 620], 460, 195
    for i, (n, t, d, out, color) in enumerate(steps):
        r, c = divmod(i, 3)
        x, y = xs[c], ys[r]
        f.add(box(x, y, w, h, f'<span class="number" style="background:{COLORS[color]}">{n}</span> {t}',
                  f'<p style="font-size:14.5px;line-height:1.5;margin-top:8px">{d}</p>'
                  f'<p style="margin-top:8px"><span class="pill {color}">{out}</span></p>',
                  color, title_style="display:flex;align-items:center;gap:8px;font-size:20px"))
        if c < 2:
            f.arr([(x + w + 2, y + 96), (x + w + 50, y + 96)], "gray", width=3)
    f.add(box(56, 838, 1488, 58, "",
              '<p style="font-size:15px;margin:2px 0;text-align:center"><b>说明：</b>步骤 1–4 生成的所有外设初始化文件（adc.c/tim.c/opamp.c/comp.c/dac.c/usart.c/fdcan.c/gpio.c 等）均由 CubeMX 6.18.1 从空工程重新生成；步骤 6–7 的算法与应用代码全部在 VS Code 中新建并写入 USER CODE 区。</p>', "slate"))


# ------------------------------------------------------------------ Fig 18
@figure(1600, 850, "18 · 步骤 1–2", "CubeMX 新建空 MCU 工程并配置 160 MHz 时钟",
        "从 VS Code 侧栏启动 STM32CubeMX，File → New Project 选择 STM32G431CBUx；随后在 Pinout & Configuration 配置 SYS/RCC，在 Clock Configuration 配置 PLL。",
        "新建工程保存为 STM32G4_FOC_SpeedLoop.ioc；此时 MxCube.Version=6.18.1、MxDb.Version=DB.6.0.181、FirmwarePackage=STM32Cube FW_G4 V1.6.3，无任何旧工程内容。")
def fig18(f):
    # card 1: launch & MCU select
    f.add(box(56, 150, 460, 560, "① 启动 CubeMX 并新建工程",
              '<div class="mini" style="margin-top:6px">'
              '<div style="background:#0f172a;color:#e2e8f0;border-radius:10px;padding:10px 12px;font-size:14px;line-height:1.6">'
              '<b>VS Code 侧栏 → STM32Cube 关键操作</b><br>▶ 启动 STM32CubeMX<br>▶ 启动 STM32CubeMX2（不用）<br>▶ 创建空项目（仅纯 CMake）</div>'
              '<p style="margin-top:12px"><b>CubeMX 菜单：</b>File → New Project</p>'
              '<p><b>MCU Selector 搜索：</b><span class="mono">STM32G431CBUx</span></p>'
              '<div style="border:1.5px solid #93c5fd;background:#eff6ff;border-radius:10px;padding:10px 12px">'
              '<b>STM32G431CBUx</b><br><span style="font-size:13.5px">STM32G4 · Cortex-M4 · UFQFPN48 · 128 KB Flash / 32 KB RAM</span></div>'
              '<p style="margin-top:12px"><b>点击 Start Project</b> → 空白 <span class="mono">.ioc</span> 工程建立。</p>'
              '<p style="color:#64748b;font-size:14px">提示：新工程仅包含默认 RCC/SYS，外设全部需要后续按步骤配置，确保不存在旧工程文件。</p></div>', "blue"))
    # card 2: clock configuration
    f.add(box(556, 150, 600, 560, "② Clock Configuration + SYS/RCC",
              '<div class="mini" style="margin-top:6px">'
              '<p><b>System Core → SYS：</b>Debug = <b>Serial Wire</b>；Timebase Source = <b>SysTick</b>；取消 Dead Battery Signals（<span class="mono">DisableDeadBatterySignals</span>）。</p>'
              '<p><b>System Core → RCC：</b>High Speed Clock (HSE) = <b>Crystal/Ceramic Resonator</b>（PF0/PF1）。</p></div>'
              '<div style="margin-top:16px;display:flex;gap:8px;align-items:center;justify-content:center;flex-wrap:wrap">'
              '<div class="clk">HSE<br><b>24 MHz</b></div><div class="ca">→</div>'
              '<div class="clk">PLLM<br><b>÷3 → 8 MHz</b></div><div class="ca">→</div>'
              '<div class="clk">PLLN<br><b>×40 → 320 MHz</b></div><div class="ca">→</div>'
              '<div class="clk">PLLR<br><b>÷2 → 160 MHz</b></div></div>'
              '<div style="margin-top:14px;display:flex;gap:8px;align-items:center;justify-content:center;flex-wrap:wrap">'
              '<div class="clk2">SYSCLK <b>160 MHz</b></div><div class="ca">→</div>'
              '<div class="clk2">AHB /1 <b>160 MHz</b></div><div class="ca">→</div>'
              '<div class="clk2">APB1/2 /1 <b>160 MHz</b></div></div>'
              '<p style="margin-top:16px;font-size:15px"><b>Clock Configuration 还要确认：</b>PLL Source = HSE；System Clock Mux = PLLCLK；PowerRegulator Voltage Scale = <b>Scale 1 Boost</b>；Flash Latency = <b>4 WS</b>；ADC12 可选 SYSCLK，USART3/FDCAN = PCLK1（生成代码时会写入各 MspInit）。</p>', "purple"))
    # card 3: outputs
    f.add(box(1186, 150, 358, 560, "新工程元数据（生成后核对）",
              '<div class="code" style="font-size:13.5px;line-height:1.65;padding:12px 14px;white-space:pre-wrap">MxCube.Version=6.18.1\nMxDb.Version=DB.6.0.181\nMcu.UserName=STM32G431CBUx\nMcu.Package=UFQFPN48\nProjectManager.FirmwarePackage=\n  STM32Cube FW_G4 V1.6.3\nProjectManager.TargetToolchain=CMake\nProjectManager.CompilerLinker=GCC\nProjectManager.ProjectName=\n  STM32G4_FOC_SpeedLoop</div>'
              '<p style="margin-top:14px"><b>时钟频率核对：</b></p>'
              '<table class="t" style="font-size:14px"><tr><th>时钟</th><th>频率</th></tr>'
              '<tr><td>SYSCLK / HCLK</td><td>160 MHz</td></tr>'
              '<tr><td>PCLK1 / PCLK2</td><td>160 MHz</td></tr>'
              '<tr><td>APB1/2 Timer</td><td>160 MHz</td></tr>'
              '<tr><td>TIM1 → PWM/FOC</td><td>10 kHz</td></tr>'
              '<tr><td>TIM4 → Hall</td><td>3.2 MHz</td></tr></table>', "slate"))
    f.add('<style>.clk{background:#eef4ff;border:1.5px solid #c7d9ff;border-radius:10px;padding:6px 8px;text-align:center;font-size:12.5px;color:#334155;min-width:96px}.clk b{color:#1d4ed8;font-size:14px}.clk2{background:#ecfdf5;border:1.5px solid #a7f3d0;border-radius:10px;padding:6px 10px;text-align:center;font-size:13px;color:#334155}.clk2 b{color:#047857}.ca{font-size:18px;color:#64748b;font-weight:800}</style>')
    f.arr([(518, 420), (552, 420)], "blue")
    f.arr([(1158, 420), (1182, 420)], "purple")


# ------------------------------------------------------------------ Fig 19
@figure(1600, 1120, "19 · 步骤 3", "CubeMX 配置电机控制外设：按左侧分类逐项设置",
        "在 Pinout & Configuration 视图中按 System Core / Analog / Timers / Connectivity 分类配置；每个外设的引脚由 CubeMX 自动分配为 Alternate Function。",
        "所有参数必须与硬件原理图和 FOC 时序一致：TIM1 10 kHz 互补 + CC4 触发 ADC；ADC1/ADC2 注入组同步采样；OPAMP1-3 差分放大；COMP1→TIM1 BRK。")
def fig19(f):
    f.add(box(56, 150, 350, 880, "CubeMX 左侧分类（点击路径）",
              '<p style="font-size:14.5px;margin-top:2px"><b>System Core</b></p>'
              '<p style="font-size:14px;line-height:1.5"><b>RCC：</b>HSE Crystal（PF0/PF1）<br>'
              '<b>SYS：</b>Serial Wire（PA13/PA14）；SysTick；禁用 Dead Battery<br>'
              '<b>GPIO：</b>PC13/PC10/PC11 = GPIO_EXTI rising；PC4/PC6 = Output<br>'
              '<b>NVIC：</b>按右表优先级勾选使能</p>'
              '<p style="font-size:14.5px;margin-top:10px"><b>Analog</b></p>'
              '<p style="font-size:14px;line-height:1.5"><b>OPAMP1/2/3：</b>Standalone，NormalSpeed，VINP/VINM/VOUT 引脚<br>'
              '<b>ADC1/ADC2：</b>注入组 + 规则组，时钟异步 /4<br>'
              '<b>COMP1：</b>INP=PB1，INM=DAC3_CH1，IT rising<br>'
              '<b>DAC1/DAC3：</b>DAC1_OUT1=PA4；DAC3 内部连接 COMP1</p>'
              '<p style="font-size:14.5px;margin-top:10px"><b>Timers</b></p>'
              '<p style="font-size:14px;line-height:1.5"><b>TIM1：</b>CH1-3 PWM CHxN + CH4 No Output；Center Aligned 1；BRK=COMP1<br>'
              '<b>TIM4：</b>Hall Sensor Interface（CH1/2/3 XOR）</p>'
              '<p style="font-size:14.5px;margin-top:10px"><b>Connectivity</b></p>'
              '<p style="font-size:14px;line-height:1.5"><b>USART3：</b>Asynchronous + DMA1_Ch1 TX<br>'
              '<b>FDCAN1：</b>Classic 500 kbps，PA11/PA12</p>', "blue"))
    f.add(box(440, 150, 1104, 880, "各外设关键参数清单（照表配置）",
              '<table class="t" style="font-size:14px">'
              '<tr><th style="width:17%">外设</th><th style="width:23%">引脚 / 模式</th><th>关键参数（CubeMX 中设置的值）</th></tr>'
              '<tr><td>TIM1</td><td>PA8/9/10 CH1-3；PB13/14/15 CH1N-3N</td><td>Clock Source Internal；CH1-3 PWM Generation CHx CHxN；CH4 PWM No Output；Mode1 Center Aligned，PSC=<b>1-1</b>，ARR=<b>7999</b>，RCR=<b>1</b>，Clock Division DIV2；CH4 Mode PWM2，Pulse=<b>7998</b>；Dead Time=<b>120</b>；Break enabled，Source=<b>COMP1</b>，Filter=<b>2</b>；TRGO=<b>OC4REF</b>，TRGO2=Reset</td></tr>'
              '<tr><td>TIM4</td><td>PB6/PB7/PB8 CH1/CH2/CH3</td><td>Combined Channels = <b>Hall Sensor</b>（XOR）；PSC=<b>50-1</b>，ARR=<b>65535</b>；IC1 Filter=<b>15</b>，Polarity Rising；Commutation Delay=0；TRGO=OC2REF</td></tr>'
              '<tr><td>OPAMP1<br>OPAMP2<br>OPAMP3</td><td>PA1/PA3→PA2<br>PA7/PA5→PA6<br>PB0/PB2→PB1</td><td>Mode = <b>Standalone</b>；Power Mode = Normal Speed；Inverting Input = IO0（VINM）；Non Inverting = IO0（VINP）；Internal Output = <b>DISABLE</b>（输出到引脚给 ADC）</td></tr>'
              '<tr><td>ADC1 + ADC2</td><td>注入：PA2(CH3)、PB1(CH12)；<br>PA6(CH3)<br>规则：PB12(CH11)、PA0(CH1)</td><td>Clock Prescaler = <b>Asynchronous clock mode divided by 4</b>；Resolution 12-bit，Right alignment；Scan = Enable(ADC1)/Disable(ADC2)；Injected：ADC1 CH3 rank1 + CH12 rank2，ADC2 CH3 rank1，Sampling=<b>6.5 cycles</b>，External Trigger=<b>Timer 1 Capture Compare 4 event</b>，Edge Rising；Regular：CH11/CH1，Sampling=<b>2.5 cycles</b>，Software start</td></tr>'
              '<tr><td>COMP1</td><td>INP=PB1（IO2）；INM=DAC3_CH1</td><td>Non Inverting Input = <b>IO2</b>；Inverting = <b>DAC3_OUT1</b>（内部）；Output Polarity Non-Inverted；No hysteresis/blanking；Trigger Mode = <b>Interrupt on Rising Edge</b>（用于同时接入 BRK 与中断）</td></tr>'
              '<tr><td>DAC3 / DAC1</td><td>DAC3 内部；DAC1=PA4</td><td><b>DAC3_CH1：</b>Connected to on-chip peripheral = <b>only to internal peripheral</b>，Output Buffer Disabled，Trigger None；<b>DAC1_CH1：</b>Connected to external pin only，Output Buffer Enabled，Trigger None</td></tr>'
              '<tr><td>USART3 + DMA</td><td>PB10 TX；PB11 RX</td><td>Mode = Asynchronous；Baud = <b>921600</b>，8 bits，None parity，1 stop，TX+RX；DMA Request = <b>USART3_TX</b> → DMA1_Channel1，Memory→Peripheral，Byte，Normal，Low priority；USART3 global interrupt 使能</td></tr>'
              '<tr><td>FDCAN1</td><td>PA11 RX；PA12 TX</td><td>Frame Format = <b>Classic</b>；Mode = Normal；Nominal Prescaler=<b>20</b>，Seg1=<b>10</b>，Seg2=<b>5</b>，SJW=1（<b>500 kbps</b>）；Data 同参数；Std/Ext Filters = 1；TX FIFO；中断使能</td></tr>'
              '<tr><td>GPIO / EXTI</td><td>PC13/PC10/PC11 按键；PC6/PC4 LED</td><td>PC13/10/11：GPIO_EXTI13/11/10，Mode <b>External Interrupt Mode with Rising edge trigger</b>，无上下拉；PC4/PC6：Output Push Pull，初始 Low；用户标签：Button3/Button2/Button1、LED2/LED1</td></tr>'
              '<tr><td>NVIC</td><td>—</td><td>Priority Group 4；ADC1_2=<b>0</b>；COMP1_2_3=<b>0</b>；TIM1_CC=<b>0</b>；TIM4=<b>1</b>；TIM1_BRK/TIM1_UP=<b>1</b>；USART3=<b>2</b>；FDCAN1_IT0=<b>2</b>；EXTI15_10=<b>3</b>；SysTick=<b>15</b>；DMA1_Channel1 使能</td></tr></table>', "teal"))


# ------------------------------------------------------------------ Fig 20
@figure(1600, 980, "20 · 步骤 4", "Project Manager 设置与 Generate Code：生成全新 CMake 工程骨架",
        "在 Project Manager 中设置工程名/路径/Toolchain=CMake/Compiler=GCC/FW_G4 V1.6.3，并确认 Keep User Code；点击 GENERATE CODE 由 CubeMX 生成全部外设初始化文件。",
        "从空 MCU 工程生成时不会出现旧工程迁移弹窗；本工程未勾选 X-CUBE-ALGOBUILD，因此生成结果中没有 Middlewares/，FOC 数学函数仅依赖 GCC libm（根 CMakeLists 链接 m）。")
def fig20(f):
    f.add(box(56, 175, 430, 690, "① Project Manager 关键设置",
              '<table class="t" style="font-size:14.5px">'
              '<tr><th>设置项</th><th>值</th></tr>'
              '<tr><td>Project Name</td><td><span class="mono">STM32G4_FOC_SpeedLoop</span></td></tr>'
              '<tr><td>Project Location</td><td><span class="mono">...\\example</span>（生成子目录 <span class="mono">STM32G4_FOC_SpeedLoop</span>）</td></tr>'
              '<tr><td>Toolchain / IDE</td><td><b>CMake</b></td></tr>'
              '<tr><td>Compiler / Linker</td><td><b>GCC</b></td></tr>'
              '<tr><td>Firmware Package</td><td><b>STM32Cube FW_G4 V1.6.3</b></td></tr>'
              '<tr><td>Application Structure</td><td><b>Advanced</b>（Core/Inc 与 Core/Src 分离）</td></tr>'
              '<tr><td>Generate Under Root</td><td>保持默认</td></tr></table>'
              '<p style="margin-top:10px"><b>Code Generator 勾选：</b></p>'
              '<p>☑ Copy only the necessary library files<br>☑ Keep User Code when re-generating<br>☑ Generate peripheral initialization as a pair of .c/.h files per peripheral<br>☑ Delete previously generated files when not re-generated（先提交 Git）</p>', "orange"))
    f.add(box(516, 175, 500, 690, "② 点击 GENERATE CODE 生成的新工程",
              '<div class="code" style="font-size:13.5px;line-height:1.55;padding:14px 16px;height:380px">'
              '<span class="g">STM32G4_FOC_SpeedLoop/</span>\n'
              '├─ STM32G4_FOC_SpeedLoop.ioc   <span class="c"># 6.18.1 新建</span>\n'
              '├─ CMakeLists.txt              <span class="c"># 目标名已为项目名</span>\n'
              '├─ CMakePresets.json           <span class="c"># Debug / Release</span>\n'
              '├─ cmake/\n'
              '│  ├─ gcc-arm-none-eabi.cmake\n'
              '│  ├─ starm-clang.cmake\n'
              '│  └─ stm32cubemx/CMakeLists.txt\n'
              '├─ Core/\n'
              '│  ├─ Inc/  (adc.h comp.h dac.h dma.h fdcan.h gpio.h ...)\n'
              '│  └─ Src/  (adc.c comp.c dac.c dma.c fdcan.c gpio.c\n'
              '│           main.c opamp.c tim.c usart.c stm32g4xx_it.c ...)\n'
              '├─ Drivers/ (STM32G4xx HAL + CMSIS)\n'
              '├─ startup_stm32g431xx.s\n'
              '├─ STM32G431xx_FLASH.ld\n'
              '└─ .mxproject</div>'
              '<p style="margin-top:10px;font-size:14.5px"><span class="tag green">核对</span> 生成目录中不存在任何旧工程文件、旧 README 或迁移来的算法头文件；此时 <span class="mono">main.c</span> 仅包含外设初始化与空 <span class="mono">while(1)</span>。</p>', "blue"))
    f.add(box(1046, 175, 498, 690, "③ 新 .ioc 元数据与生成文件校验",
              '<div class="code" style="font-size:13.5px;line-height:1.6;padding:12px 14px;white-space:pre-wrap">MxCube.Version=6.18.1\nMxDb.Version=DB.6.0.181\nProjectManager.FirmwarePackage=\n  STM32Cube FW_G4 V1.6.3\nProjectManager.TargetToolchain=CMake\nProjectManager.CompilerLinker=GCC\nProjectManager.CoupleFile=true\nProjectManager.MainLocation=Core/Src\nProjectManager.KeepUserCode=true\nProjectManager.ProjectName=\n  STM32G4_FOC_SpeedLoop</div>'
              '<p style="margin-top:12px;font-size:14.5px"><b>生成后的外设初始化调用顺序（main.c）：</b></p>'
              '<p class="mono" style="font-size:13.5px;line-height:1.55">MX_GPIO_Init(); MX_DMA_Init(); MX_USART3_UART_Init();<br>'
              'MX_ADC1_Init(); MX_ADC2_Init(); MX_OPAMP1/2/3_Init();<br>MX_TIM1_Init(); MX_COMP1_Init(); MX_DAC1_Init();<br>'
              'MX_DAC3_Init(); MX_FDCAN1_Init(); MX_TIM4_Init();</p>'
              '<p style="margin-top:10px;font-size:14.5px"><b>与旧工程的关键差异：</b>新生成器把 USART3/FDCAN/ADC12 的外设时钟配置写在各自 <span class="mono">HAL_*_MspInit()</span> 中（如 adc.c、fdcan.c、usart.c），不再集中在 <span class="mono">SystemClock_Config()</span>；功能等价。</p>', "purple"))


# ------------------------------------------------------------------ Fig 21
@figure(1600, 1000, "21 · 步骤 5–6", "VS Code 打开新骨架并创建 User/Inc 算法模块",
        "先验证 CubeMX 生成的空工程能在当前环境构建（建立基线），再在 VS Code 中新建 User/Inc 目录、从零编写 9 个纯 C 算法模块，并在根 CMakeLists.txt 中加入用户头文件路径与数学库 m。",
        "先基线后编码：如果空骨架都构建失败，问题在环境/CMake，而不是业务代码；基线成功后再添加 User/ 代码，每一步都可回退验证。")
def fig21(f):
    flow = [
        ("1", "打开文件夹", "VS Code 打开 example/STM32G4_FOC_SpeedLoop（不是仓库根目录）；信任工作区；等待 STM32Cube 扩展初始化。"),
        ("2", "确认项目被识别", "侧栏出现 STM32Cube 与工程名；若提示发现项目选“是”；否则命令面板执行 STM32Cube CMake: Setup projects。"),
        ("3", "选择 Debug 预设", "Ctrl+Shift+P → CMake: Select Configure Preset → Debug；CMake Tools 自动调用 cube-cmake 配置并生成 compile_commands.json。"),
        ("4", "基线构建", "点击底部“生成”或 CMake: Build；空 main 工程 43 个编译单元编译链接通过，得到 build/Debug 下的 ELF/MAP。"),
    ]
    for i, (n, t, d) in enumerate(flow):
        x = 56 + i * 376
        f.add(box(x, 175, 352, 160, f'<span class="number">{n}</span> {t}',
                  f'<p style="font-size:14.5px;margin-top:8px">{d}</p>', "blue",
                  title_style="display:flex;align-items:center;gap:8px;font-size:19px"))
        if i < 3:
            f.arr([(x + 354, 255), (x + 372, 255)], "gray", width=2.5)
    # modules grid
    f.add(box(56, 375, 900, 520, "步骤 6：在 VS Code 中新建 User/Inc（9 个 header-only 模块）",
              '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:10px">'
              '<div class="mini"><b>math_utils.h</b><br>FOC_PI/2PI、wrap_2pi/pi、fsign、fclamp、saturate_with_deadzone、rising_edge_detect、lowpass_lpf</div>'
              '<div class="mini"><b>pi_controller.h</b><br>pi_ctrl_t；init/reset/set_limit/step/step_ts；条件积分抗饱和</div>'
              '<div class="mini"><b>foc_transforms.h</b><br>clark_transform / park_transform / inv_park_transform(_ptr)</div>'
              '<div class="mini"><b>svpwm.h</b><br>svpwm_gen_t；共模注入 SVPWM；v_bus<1V 输出 50%；输出限幅 0..8000</div>'
              '<div class="mini"><b>hall_sensor.h</b><br>扇区表 0x05/04/06/02/03/01 + 220°；速度 LPF；theta_add 角度外推</div>'
              '<div class="mini"><b>current_sense.h</b><br>零点校准辅助；电流换算；vbus_convert（分压比 26）</div>'
              '<div class="mini"><b>motor_driver.h</b><br>TIM1 三相互补 PWM 启停、下桥导通、CCR 写入、50% 安全输出</div>'
              '<div class="mini"><b>speed_loop.h</b><br>1 kHz 转速环 PI（Kp=0.003389，Ki=0.00144，±3 A）</div>'
              '<div class="mini"><b>current_loop.h</b><br>10 kHz 电流环 + 状态机（6 状态）；1600 点校准；Id/Iq PI ±12.47 V</div></div>'
              '<p style="margin-top:12px;font-size:14.5px"><b>创建方式：</b>VS Code 资源管理器 → 新建文件夹 <span class="mono">User/Inc</span> → 逐个新建文件并写入代码（全部为 <span class="mono">static inline</span>，无 HAL 依赖的核心算法可移植）。</p>', "green"))
    f.add(box(996, 375, 548, 520, "修改根 CMakeLists.txt（仅这一处）",
              '<div class="code" style="font-size:13.5px;line-height:1.55;padding:14px 16px;height:330px">'
              '# 用户头文件路径\n'
              'target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE\n'
              '    ${CMAKE_CURRENT_SOURCE_DIR}/User/Inc\n'
              ')\n\n'
              '# 若以后新增 .c 文件：\n'
              'target_sources(${CMAKE_PROJECT_NAME} PRIVATE\n'
              '    User/Src/my_module.c\n'
              ')\n\n'
              '# 链接数学库：m 放在 stm32cubemx 之后\n'
              'target_link_libraries(${CMAKE_PROJECT_NAME}\n'
              '    stm32cubemx\n'
              '    m\n'
              ')</div>'
              '<p style="margin-top:10px;font-size:14.5px"><span class="tag red">不要修改</span> <span class="mono">cmake/stm32cubemx/CMakeLists.txt</span>（CubeMX 重新生成会覆盖）。</p>'
              '<p style="font-size:14.5px">修改后：<span class="mono">CMake: Delete Cache and Reconfigure</span> → 构建 → <span class="mono">STM32Cube clangd: Restart</span>，确认新头文件可被索引。</p>', "orange"))


# ------------------------------------------------------------------ Fig 22
@figure(1600, 1020, "22 · 步骤 7", "在 USER CODE 安全区实现应用：main.c / stm32g4xx_it.c",
        "在 CubeMX 生成的 main.c 与 stm32g4xx_it.c 骨架中，只向 USER CODE 区域填入应用逻辑；生成的外设初始化与 SystemClock_Config 原样保留。",
        "所有代码在 VS Code 中编写；修改后重新 Build，并可通过 CubeMX 再次打开 .ioc 验证重新生成不会丢失 USER CODE 内容。")
def fig22(f):
    f.add(box(56, 150, 690, 790, "Core/Src/main.c 的 7 个插入点",
              '<table class="t" style="font-size:14px">'
              '<tr><th style="width:27%">USER CODE 区</th><th>写入内容</th></tr>'
              '<tr><td>BEGIN Includes</td><td><span class="mono">#include &lt;stdio.h&gt;</span> + 6 个用户模块头文件（math_utils / hall_sensor / current_sense / motor_driver / speed_loop / current_loop）</td></tr>'
              '<tr><td>BEGIN PD</td><td>集中参数：<span class="mono">PHASE_SHIFT_ANGLE(220°)</span>、FOC_HZ=10000、HALL_TIM_HZ=3200000、MOTOR_POLE_PAIRS=2、SPEED_REF_RPM=1000、CURRENT_SENSE_K=0.02197265625、VBUS_DIVIDER=26</td></tr>'
              '<tr><td>BEGIN PV</td><td>采样量 Ia/Ib/Ic、HallTheta/HallSpeed、Motor_state/g_motor_on_off/g_speed_ref；10 个 volatile <span class="mono">g_dbg_*</span> 调试镜像；4 个模块实例 <span class="mono">g_hall/g_currsense/g_speed_loop/g_curr_loop</span></td></tr>'
              '<tr><td>BEGIN PFP</td><td><span class="mono">static void foc_high_freq_task(void);</span></td></tr>'
              '<tr><td>BEGIN 2（初始化）</td><td>① HAL_OPAMP_Start ×3 → ② ADC 校准/清标志 → ③ InjectedStart_IT(ADC1) + InjectedStart(ADC2) → ④ TIM1 ARR/CCR4 + 启动时基/CH4 → ⑤ DAC3=3000 启动 + DAC1 启动 → ⑥ HAL_COMP_Start → ⑦ HallSensor_Start_IT(TIM4) → ⑧ 初始化 4 个 FOC 模块与 g_speed_ref</td></tr>'
              '<tr><td>BEGIN 4（实时代码）</td><td><b>foc_high_freq_task()</b>：Hall 角度外推 → 读 JDR1/JDR2 → 电流/Vbus 换算 → current_loop_run() → 写 CCR1/2/3 → g_dbg_*<br><b>medium_freq_task()</b>：状态机 + RUN 转速环 PI + 状态切换动作（零矢量/下桥充电/搬运校准/关 PWM/故障）<br><b>HAL_GPIO_EXTI_Callback()</b>：PC13 翻转启停<br><b>fputc()</b>：printf 重定向 USART3<br><b>HAL_ADCEx_InjectedConvCpltCallback()</b>：按状态分派校准 / FOC / 角度外推<br><b>HAL_TIM_IC_CaptureCallback()</b>：读 TIM4 捕获与 PB8/7/6 → hall_sensor_update()</td></tr>'
              '<tr><td>BEGIN WHILE/3</td><td>主循环保持空闲（实时任务都在中断），可留给后台任务</td></tr></table>'
              '<p style="margin-top:8px;font-size:14px"><span class="tag green">保留</span> 生成代码（HAL_Init、SystemClock_Config、MX_*_Init 顺序、Error_Handler）不要手改。</p>', "green"))
    f.add(box(786, 150, 758, 380, "Core/Src/stm32g4xx_it.c 的 2 个插入点",
              '<p style="font-size:15px"><b>① USER CODE BEGIN Includes：</b></p>'
              '<div class="code" style="font-size:13.5px;padding:10px 14px">extern void medium_freq_task(void);</div>'
              '<p style="margin-top:12px;font-size:15px"><b>② SysTick_Handler → USER CODE BEGIN SysTick_IRQn 1：</b></p>'
              '<div class="code" style="font-size:13.5px;padding:10px 14px">HAL_IncTick();\n/* USER CODE BEGIN SysTick_IRQn 1 */\nmedium_freq_task(); /* 1 ms：状态机 + 转速环 PI */\n/* USER CODE END SysTick_IRQn 1 */</div>'
              '<p style="margin-top:12px;font-size:15px">其余中断入口（ADC1_2、TIM4、EXTI、COMP1 等）由 CubeMX 生成并调用 <span class="mono">HAL_*_IRQHandler()</span>，最终进入 main.c 中对应的 HAL 回调。</p>', "blue"))
    f.add(box(786, 560, 758, 380, "代码执行流（初始化完成后的 3 个上下文）",
              '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:8px">'
              '<div class="mini"><b>10 kHz 电流环</b><br>TIM1_CC4 → ADC 注入 → ADC1_2_IRQn（优先级 0）<br>OFFSET_CALIB：calib_sample()<br>RUN：foc_high_freq_task()<br>CHARGE_BOOT：角度外推</div>'
              '<div class="mini"><b>1 kHz 中频任务</b><br>SysTick_Handler（优先级 15）→ medium_freq_task()<br>状态机迁移；RUN 时 speed_loop_run() 输出 iq_ref</div>'
              '<div class="mini"><b>异步事件</b><br>TIM4 捕获 → 测速/扇区角<br>PC13 EXTI → 启停请求<br>COMP1 → TIM1_BRK 硬件封波 + 中断</div></div>'
              '<p style="margin-top:14px;font-size:15px"><b>启动过程：</b>Button3 按下 → IDLE → OFFSET_CALIB（零矢量，1600 点 ≈160 ms）→ CHARGE_BOOT（下桥导通 10 ms）→ RUN（10 kHz FOC 闭环 + 1 kHz 速度环，给定 1000 rpm）。</p>'
              '<p style="margin-top:8px;font-size:14px;color:#64748b">注意：PWM/FOC 实际频率为 10 kHz（160 MHz/(2×8000)），不是旧注释中的 16 kHz；代码参数 CL_TS=100 µs、FOC_HZ=10000 已统一。</p>', "purple"))


# ------------------------------------------------------------------ Fig 23
@figure(1600, 920, "23 · 步骤 8–9", "验收与上板调试：从离线构建到电机控制板",
        "离线验收（本机已完成）：新建工程可配置、可构建、可索引、可一键复验；硬件验收（需连接 ST-Link 与电机板）：按安全上电顺序验证状态机、采样与 FOC 运行。",
        "当前环境没有 ST-Link 与电机控制板：下方上板步骤为连接硬件后的操作清单，未在本次离线环境中执行。")
def fig23(f):
    f.add(box(56, 150, 1488, 285, "A · 离线验收（本机实测完成）",
              '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:8px">'
              '<div class="mini"><b>构建 Debug / Release</b><br>43 个编译单元，0 warnings / 0 errors<br>RAM 3240 B（9.89%）<br>FLASH Debug 53100 B（40.51%）<br>FLASH Release 29892 B（22.81%）</div>'
              '<div class="mini"><b>ELF / MAP</b><br>Debug ELF 1,552,040 B<br>Debug MAP 880,123 B<br>Release ELF 77,460 B<br>关键符号 foc_high_freq_task / medium_freq_task 存在</div>'
              '<div class="mini"><b>clangd / 编译数据库</b><br>compile_commands.json 42 条<br>starm-clangd 19.1.2 --check main.c<br>All checks completed, 0 errors<br>编辑器可显示参数内联提示</div>'
              '<div class="mini"><b>一键复验脚本</b><br>tools/verify_example.ps1<br>配置 Debug/Release → 构建 → 符号 → clangd 检查<br><span class="tag green">ALL CHECKS PASSED</span></div></div>'
              '<p style="margin-top:12px;font-size:15px"><b>复现命令：</b><span class="mono">powershell -ExecutionPolicy Bypass -File tools\\verify_example.ps1</span>；或 VS Code 中 Select Configure Preset → Debug → Build。</p>', "green"))
    f.add(box(56, 465, 690, 390, "B · 上板前检查（当前未连接硬件）",
              '<ol style="font-size:15px;line-height:1.65">'
              '<li><b>接线：</b>ST-Link SWDIO→PA13、SWCLK→PA14、GND→GND、3V3→3V3、NRST→NRST（建议）；串口 USB-TTL RX→PB10、TX→PB11、GND 共地。</li>'
              '<li><b>供电：</b>先只用限流电源（建议 0.5–1 A）给控制板逻辑供电，确认 3.3 V 与 +12 V 驱动电源正常、无短路；<b>先不接电机/高压</b>。</li>'
              '<li><b>连接探针：</b>设备管理器确认 ST-Link 无感叹号；VS Code 运行与调试视图 STM32Cube 设备与开发板能识别探针；必要时升级固件。</li>'
              '<li><b>调试配置：</b>确认 .vscode/launch.json 存在，先在 main() 或 foc_high_freq_task() 设断点，F5 启动 <span class="mono">STM32Cube: ST-Link 调试 (FOC_SpeedLoop)</span>。</li></ol>', "blue"))
    f.add(box(786, 465, 758, 390, "C · 首次上电验证顺序（Live Watch）",
              '<ol style="font-size:15px;line-height:1.6">'
              '<li>打开 <b>STM32Cube 实时监视</b>，添加 g_dbg_cl_state、g_dbg_v_bus、g_dbg_ia/ib/ic、g_dbg_speed、g_dbg_theta、g_curr_loop.state、g_currsense.ia_offset/ib_offset/ic_offset。</li>'
              '<li>不按启动键：g_dbg_cl_state=0（IDLE），示波器确认 PA8/9/10、PB13/14/15 无 PWM 输出。</li>'
              '<li>按 Button3：状态 1（CALIB ≈160 ms）→ 2（BOOT 10 ms）→ 3（RUN）；校准偏移接近 2048；Vbus 与万用表一致（分压比 26）。</li>'
              '<li>手转电机：g_hall.theta 平滑变化、g_dbg_speed 随转速变化；确认 Hall 0x05→04→06→02→03→01 顺序。</li>'
              '<li>空载闭环：RUN 后观察 g_dbg_speed≈1000 rpm、g_dbg_iq_ref 在 ±3 A 内、g_dbg_id≈0；异常立即按 Button3 停机或断电。</li>'
              '<li>再次按 Button3：进入 STOP 关闭 PWM，约 400 ms 后回 IDLE。</li></ol>'
              '<p style="margin-top:8px;font-size:14.5px;color:#9a3412"><b>安全：</b>首次上电务必限流并空载；确认电流零点、Vbus、Hall 后再逐步升压接电机；若更换电机，重新标定 220° 相位偏移与 PI 参数。</p>', "orange"))


def write_and_render():
    edge = next((p for p in EDGE_CANDIDATES if os.path.exists(p)), None)
    if not edge:
        print("Microsoft Edge not found; cannot render diagrams.")
        sys.exit(1)
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="stm32cube_diagrams_")

    def render(item):
        name, w, h, fn = item
        html = fn()
        hp = os.path.join(tmp, name + ".html")
        png = os.path.join(OUT, name + ".png")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(html)
        prof = os.path.join(tmp, "profile_" + name)
        cmd = [edge, "--headless=new", "--disable-gpu", "--hide-scrollbars",
               "--no-first-run", "--disable-extensions", f"--user-data-dir={prof}",
               f"--screenshot={png}", f"--window-size={w},{h}", "file:///" + hp.replace("\\", "/")]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        return name, r.returncode, os.path.exists(png)

    with ThreadPoolExecutor(max_workers=4) as ex:
        for name, rc, ok in ex.map(render, FIGURES):
            print(("OK  " if ok else "FAIL"), name, "rc=", rc)


if __name__ == "__main__":
    write_and_render()
