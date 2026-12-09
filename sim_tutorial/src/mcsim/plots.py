from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .foc import SimResult
from .transforms import wrap_pi


def _save(fig: plt.Figure, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def plot_sensored(result: SimResult, path: str | Path = "results/sensored.png") -> None:
    fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)

    ax[0].plot(result.t, result.speed_rpm, label="speed")
    ax[0].plot(result.t, result.speed_ref_rpm, "--", label="reference")
    ax[0].set_ylabel("speed (rpm)")
    ax[0].grid(True)
    ax[0].legend()

    ax[1].plot(result.t, result.id, label="id")
    ax[1].plot(result.t, result.iq, label="iq")
    ax[1].plot(result.t, result.iq_ref, "--", label="iq*")
    ax[1].set_ylabel("current (A)")
    ax[1].grid(True)
    ax[1].legend()

    ax[2].plot(result.t, result.vd, label="vd")
    ax[2].plot(result.t, result.vq, label="vq")
    ax[2].set_ylabel("voltage (V)")
    ax[2].set_xlabel("time (s)")
    ax[2].grid(True)
    ax[2].legend()

    _save(fig, path)


def plot_sensorless(
    result: SimResult, path: str | Path = "results/sensorless.png"
) -> None:
    angle_error_deg = np.degrees(
        np.array(
            [
                wrap_pi(a - b)
                for a, b in zip(result.theta_true, result.theta_hat)
            ]
        )
    )

    fig, ax = plt.subplots(4, 1, figsize=(9, 9), sharex=True)

    ax[0].plot(result.t, result.speed_rpm, label="true")
    ax[0].plot(result.t, result.speed_hat_rpm, "--", label="observer")
    ax[0].set_ylabel("speed (rpm)")
    ax[0].grid(True)
    ax[0].legend()

    ax[1].plot(result.t, angle_error_deg)
    ax[1].set_ylabel("angle error (deg)")
    ax[1].grid(True)

    ax[2].plot(result.t, result.id, label="id")
    ax[2].plot(result.t, result.iq, label="iq")
    ax[2].set_ylabel("current (A)")
    ax[2].grid(True)
    ax[2].legend()

    ax[3].plot(result.t, result.valid.astype(float))
    ax[3].set_ylabel("observer valid")
    ax[3].set_xlabel("time (s)")
    ax[3].set_ylim(-0.1, 1.1)
    ax[3].grid(True)

    _save(fig, path)
