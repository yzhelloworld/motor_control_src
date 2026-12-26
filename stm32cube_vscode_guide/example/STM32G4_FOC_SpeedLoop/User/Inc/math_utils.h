/**
 * @file    math_utils.h
 * @brief   纯 C 数学工具（无 HAL 依赖，header-only）
 */
#ifndef MATH_UTILS_H
#define MATH_UTILS_H

#include <math.h>
#include <stdint.h>

#define FOC_PI      3.14159265358979f
#define FOC_2PI     6.283185307179586f
#define FOC_RAD2DEG 57.29577951308232f
#define FOC_DEG2RAD 0.017453292519943f

/** 将角度归一化到 [0, 2π) */
static inline float wrap_2pi(float angle)
{
    angle = fmodf(angle, FOC_2PI);
    if (angle < 0.0f) {
        angle += FOC_2PI;
    }
    return angle;
}

/** 将角度归一化到 [-π, π) */
static inline float wrap_pi(float angle)
{
    angle = fmodf(angle, FOC_2PI);
    if (angle < 0.0f) {
        angle += FOC_2PI;
    }
    if (angle > FOC_PI) {
        angle -= FOC_2PI;
    }
    return angle;
}

/** 提取浮点符号：+1.0f / 0.0f / -1.0f */
static inline float fsign(float x)
{
    if (x > 0.0f) {
        return 1.0f;
    }
    if (x < 0.0f) {
        return -1.0f;
    }
    return 0.0f;
}

/** 浮点限幅 */
static inline float fclamp(float x, float min, float max)
{
    if (x < min) {
        return min;
    }
    if (x > max) {
        return max;
    }
    return x;
}

/**
 * @brief 限幅并返回超出量（用于 PI 抗积分饱和判断）
 * @return 超出量：x>max 时为 x-max；x<min 时为 x-min；否则 0
 */
static inline float saturate_with_deadzone(float x, float min, float max, float *saturated)
{
    if (x > max) {
        *saturated = max;
        return x - max;
    }
    if (x < min) {
        *saturated = min;
        return x - min;
    }
    *saturated = x;
    return 0.0f;
}

/** 检测 signal 从 <=0 到 >0 的上升沿，并维护 prev 状态 */
static inline int rising_edge_detect(float signal, int8_t *prev_state)
{
    int triggered = (signal > 0.0f) && (*prev_state <= 0);
    *prev_state = (int8_t)fsign(signal);
    return triggered;
}

/** 一阶低通滤波：y = alpha*input + (1-alpha)*y_prev */
static inline float lowpass_lpf(float input, float *y_prev, float alpha)
{
    *y_prev = alpha * input + (1.0f - alpha) * (*y_prev);
    return *y_prev;
}

#endif /* MATH_UTILS_H */
