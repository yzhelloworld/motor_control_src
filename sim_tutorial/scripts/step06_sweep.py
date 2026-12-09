"""Step 6: a small parameter sweep and CSV output."""

import csv
from dataclasses import replace
from pathlib import Path

from mcsim.foc import run_foc
from mcsim.params import PMSMParams

base = PMSMParams()
rows = []
for load in [0.0, 0.05, 0.10]:
    par = replace(base, load_torque_nm=load)
    result = run_foc(par, t_end=0.8, load_step_time=0.45)
    row = {
        "load_torque_nm": load,
        **result.metrics,
    }
    rows.append(row)
    print(
        f"load={load:.2f} Nm  "
        f"final={row['final_speed_rpm']:.1f} rpm  "
        f"iq_max={row['max_iq_a']:.2f} A  "
        f"id_max={row['max_id_a']:.3f} A"
    )

out = Path("results/sweep.csv")
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
print(f"saved {out}")
