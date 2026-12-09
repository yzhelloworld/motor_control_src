from dataclasses import dataclass

import numpy as np

from .observers import SmoPll
from .params import PMSMParams
from .pi import PI
from .pmsm import rk4_step
from .svpwm import inverter_average, svpwm
from .transforms import inv_park, park, wrap_pi

TWO_PI = 2.0 * np.pi
SQRT3 = np.sqrt(3.0)


@dataclass
class SimResult:
    t: np.ndarray
    speed_rpm: np.ndarray
    speed_ref_rpm: np.ndarray
    speed_hat_rpm: np.ndarray
    id: np.ndarray
    iq: np.ndarray
    iq_ref: np.ndarray
    vd: np.ndarray
    vq: np.ndarray
    theta_true: np.ndarray
    theta_hat: np.ndarray
    valid: np.ndarray
    metrics: dict[str, float | int | bool]


def _speed_ref_rpm(t: float, par: PMSMParams) -> float:
    """Speed command: ramp from 0 to the target between 0.05 s and 0.15 s."""
    if t <= 0.05:
        return 0.0
    return min(par.speed_ref_rpm, par.speed_ref_rpm * (t - 0.05) / 0.10)


def run_foc(
    par: PMSMParams,
    *,
    sensorless: bool = False,
    t_end: float | None = None,
    switch_time: float = 0.35,
    load_step_time: float | None = None,
    speed_bw_hz: float | None = None,
) -> SimResult:
    """Run the cascaded FOC simulation.

    Sensored defaults: 0.8 s, load step at 0.45 s, speed loop 20 Hz.
    Sensorless defaults: 1.0 s, load step at 0.60 s, speed loop 10 Hz.
    """
    if t_end is None:
        t_end = 1.0 if sensorless else 0.8
    if load_step_time is None:
        load_step_time = 0.60 if sensorless else 0.45
    if speed_bw_hz is None:
        speed_bw_hz = 10.0 if sensorless else 20.0

    n = int(t_end / par.Ts)
    n_speed = max(1, int(round(0.001 / par.Ts)))
    vmax = par.Vdc_v / SQRT3 * 0.95

    alpha = TWO_PI * 800.0
    cur_d = PI(alpha * par.Ld_h, alpha * par.Rs_ohm, par.Ts, -vmax, vmax)
    cur_q = PI(alpha * par.Lq_h, alpha * par.Rs_ohm, par.Ts, -vmax, vmax)

    wn = TWO_PI * speed_bw_hz
    zeta = 0.8
    kt = 1.5 * par.pole_pairs * par.psi_f_wb
    spd = PI(
        2.0 * zeta * wn * par.J_kg_m2 / kt,
        wn * wn * par.J_kg_m2 / kt,
        0.001,
        -par.i_max_a,
        par.i_max_a,
    )

    x = np.array([0.0, 0.0, 0.0, 0.0])
    vab_applied = np.zeros(2)
    iq_ref = 0.0

    obs = SmoPll(par) if sensorless else None
    if obs is not None:
        obs.reset(0.0, np.zeros(2))
    obs_enabled = False
    invalid_after_switch = 0

    log: dict[str, list[float] | list[bool]] = {
        "t": [],
        "speed_rpm": [],
        "speed_ref_rpm": [],
        "speed_hat_rpm": [],
        "id": [],
        "iq": [],
        "iq_ref": [],
        "vd": [],
        "vq": [],
        "theta_true": [],
        "theta_hat": [],
        "valid": [],
    }

    for k in range(n):
        t = k * par.Ts
        ia, ib, wm, thm = x
        theta_true = wrap_pi(par.pole_pairs * thm)
        iab = np.array([ia, ib])
        ref_rpm = _speed_ref_rpm(t, par)

        if obs is not None:
            out = obs.update(vab_applied, iab, par.Ts)
            if (not obs_enabled) and (t > switch_time) and out.valid:
                obs_enabled = True
            if obs_enabled:
                theta_ctrl = out.theta_e
                omega_m_ctrl = out.omega_m
                if not out.valid:
                    invalid_after_switch += 1
            else:
                theta_ctrl = theta_true
                omega_m_ctrl = wm
            theta_hat = out.theta_e
            speed_hat_rpm = out.omega_m * 60.0 / TWO_PI
            valid = out.valid
        else:
            theta_ctrl = theta_true
            omega_m_ctrl = wm
            theta_hat = theta_true
            speed_hat_rpm = wm * 60.0 / TWO_PI
            valid = True

        idq = park(iab, theta_ctrl)

        if k % n_speed == 0:
            iq_ref = spd.update(ref_rpm * TWO_PI / 60.0 - omega_m_ctrl)

        vd_pi = cur_d.update(0.0 - idq[0])
        vq_pi = cur_q.update(iq_ref - idq[1])
        we = par.pole_pairs * omega_m_ctrl
        vd = vd_pi - we * par.Lq_h * idq[1]
        vq = vq_pi + we * (par.Ld_h * idq[0] + par.psi_f_wb)

        vnorm = float(np.hypot(vd, vq))
        if vnorm > vmax:
            vd *= vmax / vnorm
            vq *= vmax / vnorm

        vab_cmd = inv_park(np.array([vd, vq]), theta_ctrl)
        duty = svpwm(vab_cmd, par.Vdc_v)

        load_torque = par.load_torque_nm if t > load_step_time else 0.0
        x = rk4_step(x, vab_applied, load_torque, par.Ts, par)
        vab_applied = inverter_average(duty, par.Vdc_v)

        log["t"].append(t)
        log["speed_rpm"].append(x[2] * 60.0 / TWO_PI)
        log["speed_ref_rpm"].append(ref_rpm)
        log["speed_hat_rpm"].append(speed_hat_rpm)
        log["id"].append(idq[0])
        log["iq"].append(idq[1])
        log["iq_ref"].append(iq_ref)
        log["vd"].append(vd)
        log["vq"].append(vq)
        log["theta_true"].append(theta_true)
        log["theta_hat"].append(theta_hat)
        log["valid"].append(valid)

    data = {name: np.array(values) for name, values in log.items()}
    data["valid"] = data["valid"].astype(bool)

    speed = data["speed_rpm"]
    speed_ref = data["speed_ref_rpm"]
    id_ = data["id"]
    iq = data["iq"]
    angle_error = np.array(
        [wrap_pi(a - b) for a, b in zip(data["theta_true"], data["theta_hat"])]
    )

    angle_mask = data["t"] >= switch_time if sensorless else np.ones_like(
        data["t"], dtype=bool
    )
    load_mask = data["t"] >= load_step_time
    angle_rmse_deg = (
        float(np.degrees(np.sqrt(np.mean(angle_error[angle_mask] ** 2))))
        if angle_mask.any()
        else 0.0
    )
    max_angle_error_deg = (
        float(np.degrees(np.max(np.abs(angle_error[angle_mask]))))
        if angle_mask.any()
        else 0.0
    )
    min_speed_after_load = (
        float(np.min(speed[load_mask])) if load_mask.any() else float(speed[-1])
    )

    metrics: dict[str, float | int | bool] = {
        "final_speed_rpm": float(speed[-1]),
        "final_speed_error_rpm": float(abs(speed[-1] - speed_ref[-1])),
        "max_id_a": float(np.max(np.abs(id_))),
        "max_iq_a": float(np.max(np.abs(iq))),
        "final_id_a": float(id_[-1]),
        "final_iq_a": float(iq[-1]),
        "angle_rmse_deg": angle_rmse_deg,
        "max_angle_error_deg": max_angle_error_deg,
        "min_speed_after_load_rpm": min_speed_after_load,
        "max_voltage_v": float(np.max(np.hypot(data["vd"], data["vq"]))),
        "invalid_samples_after_switch": int(invalid_after_switch),
        "has_nan": bool(
            any(np.any(~np.isfinite(values)) for values in data.values())
        ),
        "switch_time_s": float(switch_time) if sensorless else 0.0,
        "load_step_time_s": float(load_step_time),
    }

    return SimResult(
        t=data["t"],
        speed_rpm=speed,
        speed_ref_rpm=speed_ref,
        speed_hat_rpm=data["speed_hat_rpm"],
        id=id_,
        iq=iq,
        iq_ref=data["iq_ref"],
        vd=data["vd"],
        vq=data["vq"],
        theta_true=data["theta_true"],
        theta_hat=data["theta_hat"],
        valid=data["valid"],
        metrics=metrics,
    )
