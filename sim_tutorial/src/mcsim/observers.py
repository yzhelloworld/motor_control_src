from dataclasses import dataclass

import numpy as np

from .params import PMSMParams
from .transforms import wrap_pi


@dataclass
class ObserverOutput:
    theta_e: float
    omega_e: float
    omega_m: float
    valid: bool
    confidence: float


class SmoPll:
    """Minimal SMO + PLL observer for a positive-speed SPMSM demo.

    The back-EMF convention is:
        e_alpha = -psi_f * omega_e * sin(theta_e)
        e_beta  =  psi_f * omega_e * cos(theta_e)

    Reverse-speed operation needs an additional direction/sign fix; this
    tutorial version is deliberately limited to positive speed.
    """

    def __init__(
        self,
        par: PMSMParams,
        k: float = 20.0,
        phi: float = 0.2,
        lpf_wc: float = 2.0 * np.pi * 500.0,
        pll_wn: float = 2.0 * np.pi * 50.0,
        pll_zeta: float = 1.0,
        speed_lpf_wc: float = 2.0 * np.pi * 20.0,
    ) -> None:
        self.par = par
        self.k = k
        self.phi = phi
        self.lpf_wc = lpf_wc
        self.speed_lpf_wc = speed_lpf_wc
        self.theta = 0.0
        self.omega_e = 0.0
        self.omega_filt = 0.0
        self.i_hat = np.zeros(2)
        self.e_hat = np.zeros(2)
        self.pll_integ = 0.0
        self.pll_kp = 2.0 * pll_zeta * pll_wn
        self.pll_ki = pll_wn * pll_wn

    def reset(self, theta: float = 0.0, iab: np.ndarray | None = None) -> None:
        self.theta = theta
        self.omega_e = 0.0
        self.omega_filt = 0.0
        self.i_hat = np.zeros(2) if iab is None else np.array(iab, dtype=float)
        self.e_hat = np.zeros(2)
        self.pll_integ = 0.0

    def update(self, vab: np.ndarray, iab: np.ndarray, dt: float) -> ObserverOutput:
        err = self.i_hat - iab
        z = self.k * np.tanh(err / self.phi)
        di = (-self.par.Rs_ohm * self.i_hat + vab - z) / self.par.Ld_h
        self.i_hat += di * dt

        alpha = 1.0 - np.exp(-self.lpf_wc * dt)
        self.e_hat += alpha * (z - self.e_hat)

        e_norm = float(np.hypot(self.e_hat[0], self.e_hat[1]))
        if e_norm > 0.1:
            eps = -(
                self.e_hat[0] * np.cos(self.theta)
                + self.e_hat[1] * np.sin(self.theta)
            ) / e_norm
            self.omega_e = self.pll_kp * eps + self.pll_integ
            self.pll_integ += self.pll_ki * eps * dt
            self.theta = wrap_pi(self.theta + self.omega_e * dt)

            # The LPF on e_hat introduces phase lag; add it back.
            theta_out = wrap_pi(
                self.theta + np.arctan2(self.omega_e, self.lpf_wc)
            )

            beta = 1.0 - np.exp(-self.speed_lpf_wc * dt)
            self.omega_filt += beta * (self.omega_e - self.omega_filt)
            valid = True
        else:
            theta_out = self.theta
            valid = False

        return ObserverOutput(
            theta_e=theta_out,
            omega_e=self.omega_filt,
            omega_m=self.omega_filt / self.par.pole_pairs,
            valid=valid,
            confidence=float(min(1.0, e_norm / 5.0)),
        )
