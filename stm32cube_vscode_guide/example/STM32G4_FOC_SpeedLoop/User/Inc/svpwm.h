/**
 * @file    svpwm.h
 * @brief   SVPWM（共模/零序注入法，header-only）
 */
#ifndef SVPWM_H
#define SVPWM_H

#include "math_utils.h"

typedef struct {
    float pwm_period; /**< 定时器周期计数，如 ARR+1 = 8000 */
    float v_bus_max;  /**< 母线电压上限保护值 (V) */
} svpwm_gen_t;

static inline void svpwm_init(svpwm_gen_t *sv, float pwm_period, float v_bus_max)
{
    sv->pwm_period = pwm_period;
    sv->v_bus_max = v_bus_max;
}

/**
 * @brief 由 αβ 参考电压计算三相比较值（中心对齐 PWM）
 *        零序分量 = -0.5 * (max + min)，可提高直流母线电压利用率约 15.47%。
 *        当 v_bus < 1 V 时输出 50% 安全占空比，防止除零。
 * @param t_abc 输出三相比较值，范围 [0, pwm_period]
 */
static inline void svpwm_generate(const svpwm_gen_t *sv, float valpha, float vbeta,
                                  float v_bus, float t_abc[3])
{
    float v_a, v_b, v_c;
    float v_max, v_min, v_offset;

    if (v_bus < 1.0f) {
        float half = sv->pwm_period * 0.5f;
        t_abc[0] = half;
        t_abc[1] = half;
        t_abc[2] = half;
        return;
    }

    v_a = valpha;
    v_b = -0.5f * valpha + 0.866025388f * vbeta;
    v_c = -0.5f * valpha - 0.866025388f * vbeta;

    v_max = v_a;
    if (v_b > v_max) {
        v_max = v_b;
    }
    if (v_c > v_max) {
        v_max = v_c;
    }
    v_min = v_a;
    if (v_b < v_min) {
        v_min = v_b;
    }
    if (v_c < v_min) {
        v_min = v_c;
    }
    v_offset = -0.5f * (v_max + v_min);

    t_abc[0] = fclamp((-(v_a + v_offset) / v_bus + 0.5f) * sv->pwm_period, 0.0f, sv->pwm_period);
    t_abc[1] = fclamp((-(v_b + v_offset) / v_bus + 0.5f) * sv->pwm_period, 0.0f, sv->pwm_period);
    t_abc[2] = fclamp((-(v_c + v_offset) / v_bus + 0.5f) * sv->pwm_period, 0.0f, sv->pwm_period);
}

#endif /* SVPWM_H */
