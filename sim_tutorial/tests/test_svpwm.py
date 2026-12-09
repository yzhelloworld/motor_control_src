import numpy as np

from mcsim.svpwm import inverter_average, svpwm


def test_svpwm_zero_vector():
    duty = svpwm(np.array([0.0, 0.0]), 48.0)
    assert np.allclose(duty, 0.5)


def test_svpwm_linear_range():
    vdc = 48.0
    vmax_linear = vdc / np.sqrt(3.0)
    vab = np.array([vmax_linear, 0.0])
    duty = svpwm(vab, vdc)
    assert np.all(duty >= 0.0)
    assert np.all(duty <= 1.0)
    assert np.allclose(inverter_average(duty, vdc), vab, atol=1e-9)


def test_inverter_average_returns_command_in_linear_range():
    vdc = 48.0
    vab = np.array([10.0, -4.0])
    duty = svpwm(vab, vdc)
    vab_avg = inverter_average(duty, vdc)
    assert np.allclose(vab_avg, vab, atol=1e-9)
