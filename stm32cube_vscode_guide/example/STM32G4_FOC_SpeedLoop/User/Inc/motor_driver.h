/**
 * @file    motor_driver.h
 * @brief   TIM1 三相互补 PWM 驱动封装（依赖 STM32 HAL tim.h）
 */
#ifndef MOTOR_DRIVER_H
#define MOTOR_DRIVER_H

#include "tim.h"

#define MOTOR_PWM_ARR      7999U
#define MOTOR_PWM_CHANNELS 3

static inline void motor_pwm_start(TIM_HandleTypeDef *htim)
{
    HAL_TIM_PWM_Start(htim, TIM_CHANNEL_1);
    HAL_TIM_PWM_Start(htim, TIM_CHANNEL_2);
    HAL_TIM_PWM_Start(htim, TIM_CHANNEL_3);
    HAL_TIMEx_PWMN_Start(htim, TIM_CHANNEL_1);
    HAL_TIMEx_PWMN_Start(htim, TIM_CHANNEL_2);
    HAL_TIMEx_PWMN_Start(htim, TIM_CHANNEL_3);
}

static inline void motor_pwm_stop(TIM_HandleTypeDef *htim)
{
    HAL_TIM_PWM_Stop(htim, TIM_CHANNEL_1);
    HAL_TIM_PWM_Stop(htim, TIM_CHANNEL_2);
    HAL_TIM_PWM_Stop(htim, TIM_CHANNEL_3);
    HAL_TIMEx_PWMN_Stop(htim, TIM_CHANNEL_1);
    HAL_TIMEx_PWMN_Stop(htim, TIM_CHANNEL_2);
    HAL_TIMEx_PWMN_Stop(htim, TIM_CHANNEL_3);
}

/** 三相下桥臂导通、上桥臂关断：用于栅极驱动自举电容预充电 */
static inline void motor_pwm_lowside_on(TIM_HandleTypeDef *htim)
{
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_1, 0);
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_2, 0);
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_3, 0);
    motor_pwm_start(htim);
}

/** 写入三相比较值 tA/tB/tC（0..8000） */
static inline void motor_pwm_set_duty(TIM_HandleTypeDef *htim, float tA, float tB, float tC)
{
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_1, (uint32_t)tA);
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_2, (uint32_t)tB);
    __HAL_TIM_SET_COMPARE(htim, TIM_CHANNEL_3, (uint32_t)tC);
}

/** 输出 50% 安全占空比 */
static inline void motor_pwm_set_safe(TIM_HandleTypeDef *htim)
{
    float half = (float)MOTOR_PWM_ARR * 0.5f;
    motor_pwm_set_duty(htim, half, half, half);
}

#endif /* MOTOR_DRIVER_H */
