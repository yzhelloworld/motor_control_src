/**
 * @file    foc_transforms.h
 * @brief   Clarke / Park / 反 Park 坐标变换（header-only）
 */
#ifndef FOC_TRANSFORMS_H
#define FOC_TRANSFORMS_H

#include <math.h>

typedef struct {
    float alpha;
    float beta;
} ab_vec_t;

typedef struct {
    float d;
    float q;
} dq_vec_t;

typedef struct {
    float a;
    float b;
    float c;
} abc_vec_t;

/** Clarke 变换：等幅值形式，ia + ib + ic = 0 */
static inline ab_vec_t clark_transform(float ia, float ib, float ic)
{
    ab_vec_t out;
    out.alpha = 0.666666687f * ia - 0.333333343f * (ib + ic);
    out.beta = 0.577350259f * (ib - ic);
    return out;
}

/** Park 变换：αβ -> dq（theta 为电角度，sin/cos 由调用者传入） */
static inline dq_vec_t park_transform(float alpha, float beta, float sin_theta, float cos_theta)
{
    dq_vec_t out;
    out.d = alpha * cos_theta + beta * sin_theta;
    out.q = -alpha * sin_theta + beta * cos_theta;
    return out;
}

/** 反 Park 变换：dq -> αβ */
static inline ab_vec_t inv_park_transform(float vd, float vq, float sin_theta, float cos_theta)
{
    ab_vec_t out;
    out.alpha = vd * cos_theta - vq * sin_theta;
    out.beta = vd * sin_theta + vq * cos_theta;
    return out;
}

static inline void inv_park_transform_ptr(float vd, float vq, float sin_theta, float cos_theta,
                                          float *valpha, float *vbeta)
{
    *valpha = vd * cos_theta - vq * sin_theta;
    *vbeta = vd * sin_theta + vq * cos_theta;
}

#endif /* FOC_TRANSFORMS_H */
