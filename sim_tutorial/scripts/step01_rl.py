"""Step 1: simulate an RL circuit with Euler, RK4, and the exact solution."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = 6.97          # ohm
L = 1.7e-3        # H
V = 10.0          # V
T_END = 0.01      # s
DT = 2e-6         # s

N = int(T_END / DT)
t = np.arange(N + 1) * DT

tau = L / R
i_exact = V / R * (1.0 - np.exp(-t / tau))

i_euler = np.zeros(N + 1)
for k in range(N):
    di = (V - R * i_euler[k]) / L
    i_euler[k + 1] = i_euler[k] + DT * di


def f(i):
    return (V - R * i) / L


i_rk4 = np.zeros(N + 1)
for k in range(N):
    k1 = f(i_rk4[k])
    k2 = f(i_rk4[k] + 0.5 * DT * k1)
    k3 = f(i_rk4[k] + 0.5 * DT * k2)
    k4 = f(i_rk4[k] + DT * k3)
    i_rk4[k + 1] = i_rk4[k] + DT / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)

print(f"exact final: {i_exact[-1]:.6f} A")
print(f"euler final: {i_euler[-1]:.6f} A")
print(f"rk4   final: {i_rk4[-1]:.6f} A")
print(f"euler max error: {np.max(np.abs(i_euler - i_exact)):.3e} A")
print(f"rk4   max error: {np.max(np.abs(i_rk4 - i_exact)):.3e} A")

fig, ax = plt.subplots()
ax.plot(t * 1e3, i_exact, label="exact")
ax.plot(t * 1e3, i_euler, "--", label="euler")
ax.plot(t * 1e3, i_rk4, ":", label="rk4")
ax.set_xlabel("time (ms)")
ax.set_ylabel("current (A)")
ax.grid(True)
ax.legend()

out = Path("results/rl_step.png")
out.parent.mkdir(parents=True, exist_ok=True)
fig.tight_layout()
fig.savefig(out, dpi=120)
print(f"saved {out}")
