import numpy as np

SQRT3 = np.sqrt(3.0)


def wrap_pi(angle: float) -> float:
    """Wrap an angle to [-pi, pi)."""
    return float((angle + np.pi) % (2.0 * np.pi) - np.pi)


def clarke(iabc: np.ndarray) -> np.ndarray:
    """Amplitude-invariant Clarke transform, three-phase -> alpha-beta."""
    ia, ib, ic = iabc
    return np.array(
        [
            2.0 / 3.0 * (ia - 0.5 * ib - 0.5 * ic),
            (ib - ic) / SQRT3,
        ]
    )


def inv_clarke(iab: np.ndarray) -> np.ndarray:
    """Inverse amplitude-invariant Clarke transform."""
    ia, ib = iab
    return np.array(
        [
            ia,
            -0.5 * ia + SQRT3 / 2.0 * ib,
            -0.5 * ia - SQRT3 / 2.0 * ib,
        ]
    )


def park(iab: np.ndarray, theta_e: float) -> np.ndarray:
    """Park transform, alpha-beta -> dq."""
    c, s = np.cos(theta_e), np.sin(theta_e)
    return np.array(
        [
            iab[0] * c + iab[1] * s,
            -iab[0] * s + iab[1] * c,
        ]
    )


def inv_park(idq: np.ndarray, theta_e: float) -> np.ndarray:
    """Inverse Park transform, dq -> alpha-beta."""
    c, s = np.cos(theta_e), np.sin(theta_e)
    return np.array(
        [
            idq[0] * c - idq[1] * s,
            idq[0] * s + idq[1] * c,
        ]
    )
