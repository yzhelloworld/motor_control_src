/**
 * @file    speed_loop.h
 * @brief   转速环 PI 控制器（1 kHz，输出 iq_ref）
 */
#ifndef SPEED_LOOP_H
#define SPEED_LOOP_H

#include "pi_controller.h"

#define SPD_KP      0.003389f
#define SPD_KI      0.00144f
#define SPD_OUT_MIN (-3.0f)
#define SPD_OUT_MAX (3.0f)
#define SPD_TS      0.001f

typedef struct {
    pi_ctrl_t pi;    /**< PI 控制器 */
    float iq_ref;    /**< 转速环输出：q 轴电流给定 (A) */
} speed_loop_t;

static inline void speed_loop_init(speed_loop_t *spd)
{
    pi_ctrl_init(&spd->pi, SPD_KP, SPD_KI, SPD_OUT_MIN, SPD_OUT_MAX, SPD_TS);
    spd->iq_ref = 0.0f;
}

static inline float speed_loop_run(speed_loop_t *spd, float speed_ref, float speed_fb)
{
    float error = speed_ref - speed_fb;
    spd->iq_ref = pi_ctrl_step(&spd->pi, error);
    return spd->iq_ref;
}

static inline float speed_loop_run_ts(speed_loop_t *spd, float speed_ref, float speed_fb, float ts)
{
    float error = speed_ref - speed_fb;
    spd->iq_ref = pi_ctrl_step_ts(&spd->pi, error, ts);
    return spd->iq_ref;
}

static inline void speed_loop_reset(speed_loop_t *spd)
{
    pi_ctrl_reset(&spd->pi);
    spd->iq_ref = 0.0f;
}

static inline float speed_loop_get_iq_ref(const speed_loop_t *spd)
{
    return spd->iq_ref;
}

#endif /* SPEED_LOOP_H */
