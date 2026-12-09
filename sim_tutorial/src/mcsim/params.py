from dataclasses import dataclass


@dataclass(frozen=True)
class PMSMParams:
    """Demo SPMSM parameters.

    Values are for the tutorial only, not for a real motor.
    All internal calculations use SI units: rad, rad/s, V, A, N*m, H, Wb.
    """

    pole_pairs: int = 4
    Rs_ohm: float = 0.5
    Ld_h: float = 1.0e-3
    Lq_h: float = 1.0e-3
    psi_f_wb: float = 0.02
    J_kg_m2: float = 1.0e-4
    B_Nm_s: float = 1.0e-5
    Vdc_v: float = 48.0
    fsw_hz: float = 20_000.0
    i_max_a: float = 10.0
    speed_ref_rpm: float = 1000.0
    load_torque_nm: float = 0.05

    def __post_init__(self) -> None:
        if self.pole_pairs < 1:
            raise ValueError("pole_pairs must be >= 1")
        if self.Rs_ohm <= 0:
            raise ValueError("Rs_ohm must be > 0")
        if self.Ld_h <= 0 or self.Lq_h <= 0:
            raise ValueError("Ld_h and Lq_h must be > 0")
        if self.psi_f_wb <= 0:
            raise ValueError("psi_f_wb must be > 0")
        if self.J_kg_m2 <= 0:
            raise ValueError("J_kg_m2 must be > 0")
        if self.B_Nm_s < 0:
            raise ValueError("B_Nm_s must be >= 0")
        if self.Vdc_v <= 0:
            raise ValueError("Vdc_v must be > 0")
        if self.fsw_hz <= 0:
            raise ValueError("fsw_hz must be > 0")
        if self.i_max_a <= 0:
            raise ValueError("i_max_a must be > 0")

    @property
    def Ts(self) -> float:
        return 1.0 / self.fsw_hz
