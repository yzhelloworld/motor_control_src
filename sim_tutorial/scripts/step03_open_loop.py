"""Step 3: run the PMSM plant with a fixed q-axis voltage and no current loop.

This is not FOC yet. It only checks that the plant, Park transform, SVPWM,
and inverter sign conventions produce plausible acceleration.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mcsim.params import PMSMParams
from mcsim.pmsm import rk4_step
from mcsim.svpwm import inverter_average, svpwm
from mcsim.transforms import inv_park, park, wrap_pi

par = PMSMParams()
n = int(0.20 / par.Ts)
x = np.array([0.0, 0.0, 0.0, 0.0])
vab_applied = np.zeros(2)

t_log = []
speed_log = []
iq_log = []

for k in range(n):
    t = k * par.Ts
    ia, ib, wm, thm = x
    theta_e = wrap_pi(par.pole_pairs * thm)
    iq = park(np.array([ia, ib]), theta_e)[1]

    # Fixed q-axis voltage. The angle is taken from the plant only for this
    # open-loop check; a real open-loop V/f test would use a forced angle.
    vab_cmd = inv_park(np.array([0.0, 2.0]), theta_e)
    duty = svpwm(vab_cmd, par.Vdc_v)

    x = rk4_step(x, vab_applied, 0.0, par.Ts, par)
    vab_applied = inverter_average(duty, par.Vdc_v)

    t_log.append(t)
    speed_log.append(x[2] * 60.0 / (2.0 * np.pi))
    iq_log.append(iq)

fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
ax[0].plot(t_log, speed_log)
ax[0].set_ylabel("speed (rpm)")
ax[0].grid(True)
ax[1].plot(t_log, iq_log)
ax[1].set_ylabel("iq (A)")
ax[1].set_xlabel("time (s)")
ax[1].grid(True)

out = Path("results/open_loop.png")
out.parent.mkdir(parents=True, exist_ok=True)
fig.tight_layout()
fig.savefig(out, dpi=120)
print(f"final speed: {speed_log[-1]:.2f} rpm")
print(f"final iq: {iq_log[-1]:.3f} A")
print(f"saved {out}")
