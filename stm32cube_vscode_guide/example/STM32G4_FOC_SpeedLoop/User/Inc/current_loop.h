/**
 * @file    current_loop.h
 * @brief   FOC 电流环（10 kHz）+ 启停/故障状态机（1 kHz，header-only）
 *
 * 状态迁移（clock: 1 kHz medium_freq_task）：
 *   IDLE --start--> OFFSET_CALIB --calib_done && tick>=100--> CHARGE_BOOT
 *        --tick>=10--> RUN --stop--> STOP --tick>=400--> IDLE
 *   任意状态 fault!=0 --> FAULT_NOW --下一tick--> FAULT_OVER --stop_cmd--> IDLE
 *
 * 电流环（clock: 10 kHz ADC 注入完成中断，仅 RUN 状态）：
 *   Clarke -> Park -> Id/Iq PI -> 反 Park -> SVPWM -> t_abc[3]
 */
#ifndef CURRENT_LOOP_H
#define CURRENT_LOOP_H

#include <stdint.h>
#include "foc_transforms.h"
#include "pi_controller.h"
#include "svpwm.h"
#include "math_utils.h"

/* 电流环 PI 参数（与旧工程标定一致） */
#define CL_KP         0.26f
#define CL_KI         35.0f
#define CL_OUT_MIN    (-12.4707661f)
#define CL_OUT_MAX    (12.4707661f)
#define CL_TS         0.0001f      /* 100 µs = 10 kHz */
#define CL_PWM_PERIOD 8000.0f      /* ARR + 1 */
#define CL_TICK_MAX   32767U

/* 中频任务（1 ms tick）时序参数 */
#define CL_CALIB_TICKS     100U    /* 100 ms 下限；1600 样本 @10 kHz 实际约 160 ms */
#define CL_BOOT_CAP_TICKS  10U     /* 10 ms 自举电容充电 */
#define CL_STOP_TICKS      400U    /* 400 ms 停机等待 */
#define CL_CALIB_SAMPLES   1600U   /* 10 kHz × 160 ms */

/* 故障码位掩码 */
#define CL_FAULT_NONE         0x0000U
#define CL_FAULT_OVERCURRENT  0x0001U
#define CL_FAULT_SPEED_FDBK   0x0002U
#define CL_FAULT_OVERVOLTAGE  0x0004U
#define CL_FAULT_UNDERVOLTAGE 0x0008U
#define CL_FAULT_FOC_DURATION 0x0010U

typedef enum {
    CL_STATE_IDLE = 0,
    CL_STATE_OFFSET_CALIB = 1,
    CL_STATE_CHARGE_BOOT = 2,
    CL_STATE_RUN = 3,
    CL_STATE_STOP = 4,
    CL_STATE_FAULT_NOW = 5,
    CL_STATE_FAULT_OVER = 6
} currloop_state_t;

typedef struct {
    /* 双轴电流 PI */
    pi_ctrl_t pi_id;
    pi_ctrl_t pi_iq;

    /* SVPWM */
    svpwm_gen_t svpwm;

    /* 状态机 */
    currloop_state_t state;
    uint16_t tick;
    uint16_t fault_code;

    /* 电流零点校准（10 kHz ISR 累加，1 kHz 任务读取） */
    uint16_t calib_count;
    uint32_t calib_sum_a;
    uint32_t calib_sum_b;
    uint32_t calib_sum_c;
    uint16_t calib_offset_a;
    uint16_t calib_offset_b;
    uint16_t calib_offset_c;
    uint8_t calib_done;

    /* 输出与调试量 */
    float t_abc[3];
    float vd_ref;
    float vq_ref;
    float id_meas;
    float iq_meas;
    float theta_used;
} current_loop_t;

static inline void current_loop_init(current_loop_t *cl)
{
    pi_ctrl_init(&cl->pi_id, CL_KP, CL_KI, CL_OUT_MIN, CL_OUT_MAX, CL_TS);
    pi_ctrl_init(&cl->pi_iq, CL_KP, CL_KI, CL_OUT_MIN, CL_OUT_MAX, CL_TS);
    svpwm_init(&cl->svpwm, CL_PWM_PERIOD, 100.0f);

    cl->state = CL_STATE_IDLE;
    cl->tick = 0;
    cl->fault_code = CL_FAULT_NONE;

    cl->calib_count = 0;
    cl->calib_sum_a = 0;
    cl->calib_sum_b = 0;
    cl->calib_sum_c = 0;
    cl->calib_offset_a = 2048;
    cl->calib_offset_b = 2048;
    cl->calib_offset_c = 2048;
    cl->calib_done = 0;

    cl->t_abc[0] = CL_PWM_PERIOD * 0.5f;
    cl->t_abc[1] = CL_PWM_PERIOD * 0.5f;
    cl->t_abc[2] = CL_PWM_PERIOD * 0.5f;
    cl->vd_ref = 0.0f;
    cl->vq_ref = 0.0f;
    cl->id_meas = 0.0f;
    cl->iq_meas = 0.0f;
    cl->theta_used = 0.0f;
}

/** 在 OFFSET_CALIB 状态由 10 kHz ADC ISR 调用：累加样本，满 1600 点计算平均零点 */
static inline void current_loop_calib_sample(current_loop_t *cl, uint16_t raw_a, uint16_t raw_b, uint16_t raw_c)
{
    if (cl->calib_done) {
        return;
    }

    cl->calib_sum_a += raw_a;
    cl->calib_sum_b += raw_b;
    cl->calib_sum_c += raw_c;
    cl->calib_count++;

    if (cl->calib_count >= CL_CALIB_SAMPLES) {
        cl->calib_offset_a = (uint16_t)(cl->calib_sum_a / CL_CALIB_SAMPLES);
        cl->calib_offset_b = (uint16_t)(cl->calib_sum_b / CL_CALIB_SAMPLES);
        cl->calib_offset_c = (uint16_t)(cl->calib_sum_c / CL_CALIB_SAMPLES);
        cl->calib_done = 1;
    }
}

static inline uint8_t current_loop_calib_is_done(const current_loop_t *cl)
{
    return cl->calib_done;
}

static inline void current_loop_get_calib(const current_loop_t *cl, uint16_t *off_a,
                                          uint16_t *off_b, uint16_t *off_c)
{
    *off_a = cl->calib_offset_a;
    *off_b = cl->calib_offset_b;
    *off_c = cl->calib_offset_c;
}

/** 在 1 kHz 中频任务中推进状态机 */
static inline void current_loop_state_machine(current_loop_t *cl, int start_cmd, int stop_cmd,
                                              uint16_t fault_code)
{
    if (cl->tick < CL_TICK_MAX) {
        cl->tick++;
    }

    /* 故障最高优先级 */
    if ((fault_code != CL_FAULT_NONE) && (cl->state != CL_STATE_FAULT_NOW) &&
        (cl->state != CL_STATE_FAULT_OVER)) {
        cl->fault_code = fault_code;
        cl->state = CL_STATE_FAULT_NOW;
        cl->tick = 0;
        return;
    }

    switch (cl->state) {
    case CL_STATE_IDLE:
        if (start_cmd) {
            cl->state = CL_STATE_OFFSET_CALIB;
            cl->tick = 0;
            cl->calib_count = 0;
            cl->calib_sum_a = 0;
            cl->calib_sum_b = 0;
            cl->calib_sum_c = 0;
            cl->calib_done = 0;
            pi_ctrl_reset(&cl->pi_id);
            pi_ctrl_reset(&cl->pi_iq);
        }
        break;

    case CL_STATE_OFFSET_CALIB:
        if (stop_cmd) {
            cl->state = CL_STATE_STOP;
            cl->tick = 0;
        } else if (cl->calib_done && (cl->tick >= CL_CALIB_TICKS)) {
            cl->state = CL_STATE_CHARGE_BOOT;
            cl->tick = 0;
        }
        break;

    case CL_STATE_CHARGE_BOOT:
        if (stop_cmd) {
            cl->state = CL_STATE_STOP;
            cl->tick = 0;
        } else if (cl->tick >= CL_BOOT_CAP_TICKS) {
            cl->state = CL_STATE_RUN;
            cl->tick = 0;
        }
        break;

    case CL_STATE_RUN:
        if (stop_cmd) {
            cl->state = CL_STATE_STOP;
            cl->tick = 0;
        }
        break;

    case CL_STATE_STOP:
        if (cl->tick >= CL_STOP_TICKS) {
            cl->state = CL_STATE_IDLE;
            cl->tick = 0;
        }
        break;

    case CL_STATE_FAULT_NOW:
        cl->state = CL_STATE_FAULT_OVER;
        cl->tick = 0;
        break;

    case CL_STATE_FAULT_OVER:
        if (stop_cmd) {
            cl->fault_code = CL_FAULT_NONE;
            cl->state = CL_STATE_IDLE;
            cl->tick = 0;
        }
        break;

    default:
        cl->state = CL_STATE_IDLE;
        cl->tick = 0;
        break;
    }
}

/** 单步执行电流环 FOC（10 kHz，RUN 状态调用） */
static inline void current_loop_run(current_loop_t *cl, float ia, float ib, float ic,
                                    float v_bus, float theta, float iq_ref)
{
    ab_vec_t i_ab;
    dq_vec_t i_dq;
    float sin_th, cos_th;
    float valpha, vbeta;

    /* Clarke */
    i_ab = clark_transform(ia, ib, ic);

    /* Park */
    sin_th = sinf(theta);
    cos_th = cosf(theta);
    i_dq = park_transform(i_ab.alpha, i_ab.beta, sin_th, cos_th);
    cl->id_meas = i_dq.d;
    cl->iq_meas = i_dq.q;
    cl->theta_used = theta;

    /* d/q 轴 PI（Id 给定 0） */
    cl->vd_ref = pi_ctrl_step(&cl->pi_id, -cl->id_meas);
    cl->vq_ref = pi_ctrl_step(&cl->pi_iq, iq_ref - cl->iq_meas);

    /* 反 Park + SVPWM */
    inv_park_transform_ptr(cl->vd_ref, cl->vq_ref, sin_th, cos_th, &valpha, &vbeta);
    svpwm_generate(&cl->svpwm, valpha, vbeta, v_bus, cl->t_abc);
}

static inline void current_loop_get_pwm(const current_loop_t *cl, float *tA, float *tB, float *tC)
{
    *tA = cl->t_abc[0];
    *tB = cl->t_abc[1];
    *tC = cl->t_abc[2];
}

static inline currloop_state_t current_loop_get_state(const current_loop_t *cl)
{
    return cl->state;
}

static inline uint16_t current_loop_get_fault(const current_loop_t *cl)
{
    return cl->fault_code;
}

static inline const char *current_loop_state_name(currloop_state_t state)
{
    switch (state) {
    case CL_STATE_IDLE:         return "IDLE";
    case CL_STATE_OFFSET_CALIB: return "OFFSET_CALIB";
    case CL_STATE_CHARGE_BOOT:  return "CHARGE_BOOT";
    case CL_STATE_RUN:          return "RUN";
    case CL_STATE_STOP:         return "STOP";
    case CL_STATE_FAULT_NOW:    return "FAULT_NOW";
    case CL_STATE_FAULT_OVER:   return "FAULT_OVER";
    default:                    return "UNKNOWN";
    }
}

#endif /* CURRENT_LOOP_H */
