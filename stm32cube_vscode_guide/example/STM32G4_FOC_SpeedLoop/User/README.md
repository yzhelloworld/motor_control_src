# User/ — 应用算法模块（本工程从零实现）

本目录由用户在 VS Code 中创建，不属于 CubeMX 生成范围；CubeMX 重新生成代码不会触碰这里。

- `User/Inc/*.h`：9 个 header-only 纯 C FOC 算法模块（`static inline`，C99/C11）。
- 根目录 `CMakeLists.txt` 已把 `User/Inc` 加入包含路径；以后新增 `.c` 文件时放到 `User/Src/`，
  并在根 `CMakeLists.txt` 的 `target_sources()` 中添加。
- 不要修改 `cmake/stm32cubemx/CMakeLists.txt`（由 CubeMX 生成并覆盖）。

模块依赖：

```
main.c
  ├── speed_loop.h      → pi_controller.h  → math_utils.h
  ├── current_loop.h    → foc_transforms.h + pi_controller.h + svpwm.h → math_utils.h
  ├── hall_sensor.h     → math_utils.h
  ├── current_sense.h   （独立）
  └── motor_driver.h    → STM32 HAL (tim.h)
```
