/**
 * @file    current_sense.h
 * @brief   三相电流零点校准、ADC 码值换算与母线电压换算（header-only）
 */
#ifndef CURRENT_SENSE_H
#define CURRENT_SENSE_H

#include <stdint.h>

#define CURRENT_SENSE_CALIB_SAMPLES 10U

typedef struct {
    uint16_t ia_offset; /**< A 相电流零点 ADC 码值 (12-bit) */
    uint16_t ib_offset; /**< B 相电流零点 ADC 码值 */
    uint16_t ic_offset; /**< C 相电流零点 ADC 码值 */
    float current_k;    /**< 电流换算系数 (A/LSB)，本工程为 0.02197265625 A/LSB */
    uint8_t calibrated; /**< 1 = 校准完成 */
} current_sensor_t;

static inline void current_sensor_init(current_sensor_t *cs, float current_k)
{
    cs->ia_offset = 0;
    cs->ib_offset = 0;
    cs->ic_offset = 0;
    cs->current_k = current_k;
    cs->calibrated = 0;
}

/**
 * @brief 简单零点校准辅助：累计 CURRENT_SENSE_CALIB_SAMPLES 个样本求平均
 * @return 1 = 本次调用完成校准；0 = 仍在累计
 * @note   实例工程主流程使用 current_loop 的 1600 点校准；
 *         本函数保留用于小样本标定/测试场景。
 */
static inline uint8_t current_sensor_calibrate(current_sensor_t *cs, uint16_t raw_ia,
                                               uint16_t raw_ib, uint16_t raw_ic)
{
    static uint8_t count;
    static uint32_t sum_a, sum_b, sum_c;

    sum_a += raw_ia;
    sum_b += raw_ib;
    sum_c += raw_ic;
    count++;

    if (count >= CURRENT_SENSE_CALIB_SAMPLES) {
        cs->ia_offset = (uint16_t)(sum_a / CURRENT_SENSE_CALIB_SAMPLES);
        cs->ib_offset = (uint16_t)(sum_b / CURRENT_SENSE_CALIB_SAMPLES);
        cs->ic_offset = (uint16_t)(sum_c / CURRENT_SENSE_CALIB_SAMPLES);
        cs->calibrated = 1;
        count = 0;
        sum_a = sum_b = sum_c = 0;
        return 1;
    }
    return 0;
}

/** 将 ADC 原始码值换算为相电流 (A)：I = (raw - offset) * current_k */
static inline void current_sensor_convert(const current_sensor_t *cs, uint16_t raw_ia,
                                          uint16_t raw_ib, uint16_t raw_ic,
                                          float *ia, float *ib, float *ic)
{
    *ia = (float)((int16_t)(raw_ia - cs->ia_offset)) * cs->current_k;
    *ib = (float)((int16_t)(raw_ib - cs->ib_offset)) * cs->current_k;
    *ic = (float)((int16_t)(raw_ic - cs->ic_offset)) * cs->current_k;
}

/** 母线电压换算：Vbus = raw * (v_ref / 4096) * divider */
static inline float vbus_convert(uint16_t raw_adc, float v_ref, float divider)
{
    return (float)raw_adc * (v_ref / 4096.0f) * divider;
}

static inline void current_sensor_reset(current_sensor_t *cs)
{
    cs->ia_offset = 0;
    cs->ib_offset = 0;
    cs->ic_offset = 0;
    cs->calibrated = 0;
}

static inline uint8_t current_sensor_is_calibrated(const current_sensor_t *cs)
{
    return cs->calibrated;
}

#endif /* CURRENT_SENSE_H */
