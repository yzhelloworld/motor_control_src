"""Step 2: inspect Clarke/Park transforms and SVPWM numerically."""

import numpy as np

from mcsim.transforms import clarke, inv_clarke, inv_park, park, wrap_pi
from mcsim.svpwm import inverter_average, svpwm

iabc = np.array([1.0, -0.5, -0.5])
iab = clarke(iabc)
print("clarke:", iab)
print("inverse clarke:", inv_clarke(iab))

theta = np.deg2rad(30.0)
idq = np.array([1.2, -0.7])
print("park:", park(inv_park(idq, theta), theta))
print("wrap(pi):", wrap_pi(np.pi))

vdc = 48.0
vmax_linear = vdc / np.sqrt(3.0)
vab = np.array([vmax_linear, 0.0])
duty = svpwm(vab, vdc)
print("duty:", duty)
print("duty bounds:", float(duty.min()), float(duty.max()))
print("average voltage:", inverter_average(duty, vdc))
print("expected alpha:", vmax_linear)
