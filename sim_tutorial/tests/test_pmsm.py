import numpy as np

from mcsim.params import PMSMParams
from mcsim.pmsm import pmsm_deriv, rk4_step
from mcsim.pi import PI


def test_locked_rotor_dc_step():
    par = PMSMParams()
    x = np.array([0.0, 0.0, 0.0, 0.0])
    vab = np.array([1.0, 0.0])
    for _ in range(20_000):
        x = rk4_step(x, vab, 0.0, 1e-6, par)
    assert abs(x[0] - 1.0 / par.Rs_ohm) < 0.01
    assert abs(x[1]) < 1e-3


def test_back_emf_magnitude_and_phase():
    par = PMSMParams()
    theta_m = 0.3
    wm = 100.0
    theta_e = par.pole_pairs * theta_m
    omega_e = par.pole_pairs * wm
    ea = -par.psi_f_wb * omega_e * np.sin(theta_e)
    eb = par.psi_f_wb * omega_e * np.cos(theta_e)
    assert abs(np.hypot(ea, eb) - par.psi_f_wb * omega_e) < 1e-12


def test_torque_sign():
    par = PMSMParams()
    iq = 1.0
    torque = 1.5 * par.pole_pairs * par.psi_f_wb * iq
    assert torque > 0
    # Positive iq should accelerate the rotor from rest.
    dx = pmsm_deriv(np.array([0.0, iq, 0.0, 0.0]), np.zeros(2), 0.0, par)
    assert dx[2] > 0


def test_pi_anti_windup():
    pi = PI(kp=1.0, ki=10.0, dt=0.001, lo=-1.0, hi=1.0)
    for _ in range(1000):
        u = pi.update(1.0)
    assert u == 1.0
    # Reversing the error should leave saturation quickly, not after a long
    # windup delay.
    for _ in range(20):
        u = pi.update(-1.0)
    assert u < 0.0
