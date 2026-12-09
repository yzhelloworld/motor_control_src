import numpy as np

from .transforms import clarke, inv_clarke


def svpwm(vab: np.ndarray, vdc: float) -> np.ndarray:
    """SVPWM using min-max common-mode injection.

    ``vab`` is the desired phase-voltage vector in alpha-beta (amplitude
    invariant). Returns three duty cycles in [0, 1].
    """
    vabc = inv_clarke(vab)
    offset = -(vabc.max() + vabc.min()) / 2.0
    duty = 0.5 + (vabc + offset) / vdc
    return np.clip(duty, 0.0, 1.0)


def inverter_average(duty: np.ndarray, vdc: float) -> np.ndarray:
    """Average phase voltage of a three-leg inverter over one PWM period."""
    vabc = vdc * (duty - duty.mean())
    return clarke(vabc)
