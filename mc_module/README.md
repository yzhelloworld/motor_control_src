# 电机控制 Simulink 模型

本目录保留 FOC/速度环的 Simulink 主模型，去掉 `slprj` 缓存、`.slxc` 编译缓存和手工备份副本。

## 1. 文件

```text
motor_control/mc_module/
├─ mc_foc.slx                  # FOC 主模型
├─ speedloop.slx               # 速度环模型
├─ speedloop.sldd              # 数据字典
├─ matlab/                     # MATLAB 分析脚本
│  └─ plot_proportional_bode.m # 比例环节伯德图
├─ VERSION                     # 0.1.0
└─ README.md
```

手工备份模型已移到：

```text
D:\yzhelloworld_gitee\motor_control_assets\motor_control\archive\mc_module\
├─ mc_foc_backup_before_typfix.slx
└─ mc_foc_fixed_copy.slx
```

## 2. 打开

使用 MATLAB/Simulink（建议 R2021b 或更高）打开：

```text
motor_control/mc_module/mc_foc.slx
motor_control/mc_module/speedloop.slx
```

`speedloop.sldd` 需要和 `speedloop.slx` 放在同一目录，模型会按相对路径引用。

## 3. MATLAB 脚本

`matlab/plot_proportional_bode.m` 绘制比例环节 `G(s) = K` 的伯德图（幅值为常数、相位为常数）：

```matlab
plot_proportional_bode      % 默认 K = 10
plot_proportional_bode(0.5) % 指定比例系数
```

## 4. 不提交的内容

以下内容由 Simulink 自动生成，已在 `.gitignore` 中忽略：

- `slprj/`
- `*.slxc`
- 编译生成的 `.obj`、`.exe`、`.bat`、`.rsp` 等

## 5. 文档

- [`mc_foc 调试分析报告`](../notes/调试记录/mc_foc_调试分析报告.md)
- [`SVPWM`](../notes/FOC与算法/SVPWM.md)
- [`PI 参数整定（工程整定）`](<../notes/PI参数整定/PI参数整定(工程整定)/PI参数整定(工程整定).md>)
- [`转速环 PI 参数整定`](../notes/PI参数整定/转速环PI参数整定.md)
- [`电流环 PI 参数整定（IMC）`](<../notes/PI参数整定/电流环PI参数整定(IMC).md>)

## 6. 版本

- 当前：`0.1.0`
- 发布：

```powershell
.\scripts\new-release.ps1 -Component mc-module -Version 0.1.1 -Notes "..."
```
