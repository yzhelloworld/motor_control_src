from dataclasses import dataclass


@dataclass
class PI:
    """Discrete PI controller with conditional-integration anti-windup."""

    kp: float
    ki: float
    dt: float
    lo: float
    hi: float
    integ: float = 0.0

    def reset(self) -> None:
        self.integ = 0.0

    def update(self, error: float) -> float:
        self.integ += self.ki * self.dt * error
        p = self.kp * error
        u = p + self.integ
        if u > self.hi:
            self.integ = self.hi - p
        elif u < self.lo:
            self.integ = self.lo - p
        u = p + self.integ
        return float(max(self.lo, min(self.hi, u)))
