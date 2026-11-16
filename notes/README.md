# 学习笔记

本目录来自原仓库 `note/`，保留了原有子目录结构和图片相对路径。内容涵盖：

- 电机控制与 FOC
- SVPWM / 平均电压逆变器
- PI 参数整定（工程整定、IMC、转速环/电流环）
- 无感 FOC、SMO/PLL/HFI、龙伯格观测器
- STM32G4 定时器、原理图分析
- 硬件&电路、驱动板学习路线
- 自动控制原理、现代控制
- [学习问答目录](学习问答/README.md)（自控原理章节定位、学习路线与工程应用问题）

## PDF 资料

原 `note/` 中的 PDF、RAR 已移到：

```text
D:\yzhelloworld_gitee\motor_control_assets\motor_control\note_pdfs\
```

包括自动控制原理教材、ATK-PD6010B 手册、STM32G4 原理图、PMSM 参数测量等。笔记正文中提到的文件名可直接在该目录查找。

## 维护

- Markdown 中的图片使用相对路径，移动本目录时请保持 `.assets/` 子目录同步移动。
- 新增/重命名 Markdown 后运行：

```powershell
.\scripts\audit-md.ps1 -UpdateIndex
```

- 如果新增 PDF，放到外部 `note_pdfs/`，不要提交进 Git。
