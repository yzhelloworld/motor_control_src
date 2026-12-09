import numpy as np

from mcsim.transforms import clarke, inv_clarke, inv_park, park, wrap_pi


def test_clarke_balanced_amplitude():
    iabc = np.array([1.0, -0.5, -0.5])
    iab = clarke(iabc)
    assert np.allclose(iab, [1.0, 0.0])
    assert np.allclose(inv_clarke(iab), iabc)


def test_clarke_park_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(100):
        theta = rng.uniform(-np.pi, np.pi)
        idq = rng.normal(size=2)
        iab = inv_park(idq, theta)
        assert np.allclose(park(iab, theta), idq, atol=1e-12)


def test_wrap_pi():
    assert abs(wrap_pi(0.0)) < 1e-12
    assert abs(wrap_pi(2.0 * np.pi)) < 1e-12
    assert abs(wrap_pi(np.pi) + np.pi) < 1e-12
