"""Step 5: SMO + PLL, parallel observation and hot switch to sensorless FOC."""

import json
from pathlib import Path

from mcsim.foc import run_foc
from mcsim.params import PMSMParams
from mcsim.plots import plot_sensorless

par = PMSMParams()
result = run_foc(par, sensorless=True, t_end=1.0, switch_time=0.35)
plot_sensorless(result, "results/sensorless.png")

out = Path("results/sensorless_metrics.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result.metrics, indent=2), encoding="utf-8")

print(json.dumps(result.metrics, indent=2))
print(f"saved results/sensorless.png and {out}")
