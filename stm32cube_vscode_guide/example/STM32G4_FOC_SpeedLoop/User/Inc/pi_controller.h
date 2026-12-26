/**
 * @file    pi_controller.h
 * @brief   通用离散 PI 控制器（带条件积分抗饱和，header-only）
 */
#ifndef PI_CONTROLLER_H
#define PI_CONTROLLER_H

#include <stdint.h>
#include "math_utils.h"

typedef struct {
    float kp;       /**< 比例增益 */
    float ki;       /**< 积分增益 (输出/(输入·s)) */
    float integral; /**< 积分累加值 */
    float out_min;  /**< 输出下限 */
    float out_max;  /**< 输出上限 */
    float ts;       /**< 控制周期 (s) */
} pi_ctrl_t;

static inline void pi_ctrl_init(pi_ctrl_t *pi, float kp, float ki, float out_min, float out_max, float ts)
{
    pi->kp = kp;
    pi->ki = ki;
    pi->integral = 0.0f;
    pi->out_min = out_min;
    pi->out_max = out_max;
    pi->ts = ts;
}

static inline void pi_ctrl_reset(pi_ctrl_t *pi)
{
    pi->integral = 0.0f;
}

static inline void pi_ctrl_set_limit(pi_ctrl_t *pi, float out_min, float out_max)
{
    pi->out_min = out_min;
    pi->out_max = out_max;
}

/**
 * @brief 按指定周期执行一次 PI 计算
 *        输出饱和时，若积分方向会继续加深饱和（deadzone 与 Ki*error 同号），则冻结积分。
 */
static inline float pi_ctrl_step_ts(pi_ctrl_t *pi, float error, float ts)
{
    float integ_input = pi->ki * error;
    float u_unsat = pi->kp * error + pi->integral;
    float u_out;
    float deadzone = saturate_with_deadzone(u_unsat, pi->out_min, pi->out_max, &u_out);

    if (deadzone == 0.0f || (fsign(deadzone) != fsign(integ_input))) {
        pi->integral += integ_input * ts;
    }
    return u_out;
}

static inline float pi_ctrl_step(pi_ctrl_t *pi, float error)
{
    return pi_ctrl_step_ts(pi, error, pi->ts);
}

#endif /* PI_CONTROLLER_H */
