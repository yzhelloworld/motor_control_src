import numpy as np

from .params import PMSMParams


def pmsm_deriv(
    x: np.ndarray,
    vab: np.ndarray,
    load_torque: float,
    par: PMSMParams,
) -> np.ndarray:
    """SPMSM state derivative in the stationary alpha-beta frame.

    State: [i_alpha, i_beta, omega_m, theta_m].
    The alpha-beta model below uses Ld=Lq; for IPMSM use the dq model or an
    extended-EMF model instead.
    """
    ia, ib, wm, thm = x
    theta_e = par.pole_pairs * thm
    omega_e = par.pole_pairs * wm

    emf_a = -par.psi_f_wb * omega_e * np.sin(theta_e)
    emf_b = par.psi_f_wb * omega_e * np.cos(theta_e)

    dia = (vab[0] - par.Rs_ohm * ia - emf_a) / par.Ld_h
    dib = (vab[1] - par.Rs_ohm * ib - emf_b) / par.Lq_h

    c, s = np.cos(theta_e), np.sin(theta_e)
    id_ = ia * c + ib * s
    iq = -ia * s + ib * c
    torque = 1.5 * par.pole_pairs * (
        par.psi_f_wb * iq + (par.Ld_h - par.Lq_h) * id_ * iq
    )

    dwm = (torque - load_torque - par.B_Nm_s * wm) / par.J_kg_m2
    return np.array([dia, dib, dwm, wm])


def rk4_step(
    x: np.ndarray,
    vab: np.ndarray,
    load_torque: float,
    dt: float,
    par: PMSMParams,
) -> np.ndarray:
    """One classical RK4 step with zero-order-held voltage."""
    k1 = pmsm_deriv(x, vab, load_torque, par)
    k2 = pmsm_deriv(x + 0.5 * dt * k1, vab, load_torque, par)
    k3 = pmsm_deriv(x + 0.5 * dt * k2, vab, load_torque, par)
    k4 = pmsm_deriv(x + dt * k3, vab, load_torque, par)
    return x + dt / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
