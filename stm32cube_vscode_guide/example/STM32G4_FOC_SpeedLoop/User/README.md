# User/：应用算法模块（从零编写，与 CubeMX 生成区隔离）

本目录由用户在 VS Code 中创建和维护，**CubeMX 重新生成代码不会触碰这里**。

- `User/Inc/*.h`：9 个 header-only 纯 C FOC 算法模块（`static inline`，C99/C11）。
- `User/Src/`：当前工程没有 `.c` 用户源文件；以后新增 `.c` 时创建本目录，并在**根目录** `CMakeLists.txt` 的 `target_sources()` 中添加 `User/Src/xxx.c`。根 `CMakeLists.txt` 已把 `User/Inc` 加入头文件路径并链接 `m`。
- **不要修改** `cmake/stm32cubemx/CMakeLists.txt`（CubeMX 每次重新生成会覆盖）；也不要修改 `Core/`、`Drivers/` 中 USER CODE 区之外的代码。

## 文件作用清单

- **`Inc/math_utils.h`**
  - 作用：通用数学工具：角度归一化、限幅、符号、饱和超出量、上升沿检测、一阶低通；定义 `FOC_PI/FOC_2PI/FOC_RAD2DEG/FOC_DEG2RAD`
  - 主要 API：`wrap_2pi()`、`wrap_pi()`、`fsign()`、`fclamp()`、`saturate_with_deadzone()`、`rising_edge_detect()`、`lowpass_lpf()`
  - 依赖：`<math.h>`、`<stdint.h>`
- **`Inc/pi_controller.h`**
  - 作用：通用离散 PI 控制器（位置式、条件积分抗饱和：输出饱和且积分方向与超调同向时冻结积分）
  - 主要 API：`pi_ctrl_init()`、`pi_ctrl_reset()`、`pi_ctrl_set_limit()`、`pi_ctrl_step()`、`pi_ctrl_step_ts()`
  - 依赖：`math_utils.h`
- **`Inc/foc_transforms.h`**
  - 作用：FOC 坐标变换：等幅值 Clarke（abc→αβ）、Park（αβ→dq）、反 Park（dq→αβ，含指针输出版本）
  - 主要 API：`clark_transform()`、`park_transform()`、`inv_park_transform()`、`inv_park_transform_ptr()`
  - 依赖：`<math.h>`
- **`Inc/svpwm.h`**
  - 作用：共模（零序）注入 SVPWM：αβ 参考电压 → 三相比较值；`v_bus < 1 V` 输出 50% 安全占空比；比较值限幅到 `[0, pwm_period]`
  - 主要 API：`svpwm_init()`、`svpwm_generate()`
  - 依赖：`math_utils.h`
- **`Inc/hall_sensor.h`**
  - 作用：Hall 有感位置/速度估算：3-bit 扇区查表（`0x05/04/06/02/03/01`）+ 安装相位补偿（220°）、电转速计算、α=0.3 一阶低通、每 FOC 周期角度增量 `theta_add`、边沿间角度外推
  - 主要 API：`hall_sensor_init()`、`hall_sensor_update()`、`hall_sensor_interpolate()`、`hall_sector_to_angle()`、`hall_sensor_get_speed_mechanical()` 等
  - 依赖：`math_utils.h`
- **`Inc/current_sense.h`**
  - 作用：三相电流采样辅助：ADC 码值→安培换算（`I=(raw-offset)×K`，主程序传入 `K=0.02197265625 A/LSB`）、母线电压换算、10 点小样本零点校准（主流程使用 `current_loop` 内 1600 点校准，本辅助 API 未调用）
  - 主要 API：`current_sensor_init()`、`current_sensor_calibrate()`、`current_sensor_convert()`、`vbus_convert()`、`current_sensor_reset()`、`current_sensor_is_calibrated()`
  - 依赖：`<stdint.h>`
- **`Inc/motor_driver.h`**
  - 作用：TIM1 三相互补 PWM 硬件适配层：三相互补启动/停止、下桥臂导通（自举电容充电）、三相占空比写入、50% 安全值
  - 主要 API：`motor_pwm_start()`、`motor_pwm_stop()`、`motor_pwm_lowside_on()`、`motor_pwm_set_duty()`、`motor_pwm_set_safe()`
  - 依赖：`tim.h` / STM32 HAL
- **`Inc/speed_loop.h`**
  - 作用：1 kHz 转速外环：封装 PI（Kp=0.003389、Ki=0.00144、输出 ±3 A、Ts=1 ms），由 `medium_freq_task()` 在 RUN 状态每 1 ms 调用
  - 主要 API：`speed_loop_init()`、`speed_loop_run()`、`speed_loop_run_ts()`、`speed_loop_reset()`、`speed_loop_get_iq_ref()`
  - 依赖：`pi_controller.h`
- **`Inc/current_loop.h`**
  - 作用：10 kHz 电流环 + 启停/故障状态机：Id/Iq 双轴 PI（Kp=0.26、Ki=35.0、±12.47 V、Ts=0.1 ms）、SVPWM 周期 8000、1600 点 ADC 零偏校准、7 状态机（IDLE/OFFSET_CALIB/CHARGE_BOOT/RUN/STOP/FAULT_NOW/FAULT_OVER）
  - 主要 API：`current_loop_init()`、`current_loop_calib_sample()`、`current_loop_state_machine()`、`current_loop_run()`、`current_loop_get_pwm()`、`current_loop_get_calib()`、`current_loop_get_state()`、`current_loop_get_fault()`、`current_loop_state_name()`
  - 依赖：`foc_transforms.h`、`pi_controller.h`、`svpwm.h`、`math_utils.h`

## 模块依赖关系

```text
Core/Src/main.c
  ├─ speed_loop.h      → pi_controller.h → math_utils.h
  ├─ current_loop.h    → foc_transforms.h + pi_controller.h + svpwm.h → math_utils.h
  ├─ hall_sensor.h     → math_utils.h
  ├─ current_sense.h   → 无（仅 <stdint.h>）
  └─ motor_driver.h    → tim.h（STM32 HAL，TIM1 句柄）
```

> `main.c` 的 USER CODE 区负责把上述模块与 CubeMX 生成的 `hadc1/hadc2`、`htim1/htim4`、`hcomp1`、`hopamp1-3`、`hdac1/hdac3` 等句柄连接起来；所有模块均为 `static inline`，无需在 `CMakeLists.txt` 中单独添加源文件，只需 `User/Inc` 头文件路径和 `m` 数学库（根 `CMakeLists.txt` 已配置）。
