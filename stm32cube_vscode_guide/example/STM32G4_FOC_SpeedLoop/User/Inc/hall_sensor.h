/**
 * @file    hall_sensor.h
 * @brief   Hall 传感器扇区定位、测速与角度外推（header-only）
 *
 * 三个 Hall 信号每 60° 电角度翻转一次，每电周期产生 6 个扇区。
 * - hall_sensor_update(): 在 TIM4 捕获中断中调用，更新扇区绝对角/速度/每步角度增量
 * - hall_sensor_interpolate(): 在 FOC 高频中断中调用，在 Hall 边沿之间线性外推角度
 */
#ifndef HALL_SENSOR_H
#define HALL_SENSOR_H

#include <stdint.h>
#include "math_utils.h"

typedef struct {
    float theta;       /**< 当前转子电角度 (rad)，[0, 2π) */
    float speed;       /**< 滤波后的电转速 (rpm) */
    float theta_add;   /**< 每个 FOC 周期的角度增量 (rad/step) */
    float speed_raw;   /**< 本次原始电转速 (rpm) */
    float speed_prev;  /**< 上次滤波后电转速，用于 LPF */
    float phase_shift; /**< Hall 安装相位补偿 (rad) */
    float lpf_alpha;   /**< 速度一阶低通系数 (0,1] */
    float tim_freq_hz; /**< 捕获定时器计数频率 (Hz)，TIM4 = 3.2 MHz */
    float foc_freq_hz; /**< FOC 执行频率 (Hz)，10 kHz */
    float pole_pairs;  /**< 电机极对数 */
} hall_sensor_t;

static inline void hall_sensor_init(hall_sensor_t *hall, float phase_shift, float lpf_alpha,
                                    float tim_freq_hz, float foc_freq_hz, float pole_pairs)
{
    hall->theta = 0.0f;
    hall->speed = 0.0f;
    hall->theta_add = 0.0f;
    hall->speed_raw = 0.0f;
    hall->speed_prev = 0.0f;
    hall->phase_shift = phase_shift;
    hall->lpf_alpha = lpf_alpha;
    hall->tim_freq_hz = tim_freq_hz;
    hall->foc_freq_hz = foc_freq_hz;
    hall->pole_pairs = pole_pairs;
}

/** Hall 3-bit 编码 -> 扇区起始电角度（不含安装相位补偿），6 步顺序：5,4,6,2,3,1 */
static inline float hall_sector_to_angle(uint8_t hall_code, float phase_shift)
{
    float base;
    switch (hall_code) {
    case 0x05: base = 0.0f; break;
    case 0x04: base = FOC_PI / 3.0f; break;
    case 0x06: base = FOC_PI * 2.0f / 3.0f; break;
    case 0x02: base = FOC_PI; break;
    case 0x03: base = FOC_PI * 4.0f / 3.0f; break;
    case 0x01: base = FOC_PI * 5.0f / 3.0f; break;
    default:   base = 0.0f; break;
    }
    return base + phase_shift;
}

/**
 * @brief 在 Hall 跳变中断中更新位置与速度
 * @param capture_val 相邻两次 Hall 跳变之间的 TIM4 计数值（0 表示无效/启动瞬间，直接返回）
 * @param hall_gpio   PB8/PB7/PB6 拼成的 3-bit 扇区码
 */
static inline void hall_sensor_update(hall_sensor_t *hall, uint32_t capture_val, uint8_t hall_gpio)
{
    if (capture_val == 0) {
        return;
    }

    /* 60° 电角度所需时间 = capture_val / tim_freq_hz
     * 电转速(rpm) = 60 / (6 * T60) = 10 * tim_freq_hz / capture_val */
    hall->speed_raw = 10.0f * hall->tim_freq_hz / (float)capture_val;

    /* 一阶低通滤波 */
    hall->speed = hall->lpf_alpha * hall->speed_raw + (1.0f - hall->lpf_alpha) * hall->speed_prev;
    hall->speed_prev = hall->speed;

    /* 每个 FOC 周期的角度增量：Δθ = (π/3) / (T60 * foc_freq) */
    hall->theta_add = (FOC_PI * hall->tim_freq_hz) /
                      (3.0f * (float)capture_val * hall->foc_freq_hz);

    hall->theta = wrap_2pi(hall_sector_to_angle(hall_gpio, hall->phase_shift));
}

/** 在 FOC 高频中断中累加角度增量并归一化 */
static inline float hall_sensor_interpolate(hall_sensor_t *hall)
{
    hall->theta = wrap_2pi(hall->theta + hall->theta_add);
    return hall->theta;
}

static inline float hall_sensor_get_speed_electrical(const hall_sensor_t *hall)
{
    return hall->speed;
}

static inline float hall_sensor_get_speed_mechanical(const hall_sensor_t *hall)
{
    return hall->speed / hall->pole_pairs;
}

static inline float hall_sensor_get_theta(const hall_sensor_t *hall)
{
    return hall->theta;
}

#endif /* HALL_SENSOR_H */
