"""Step 4: sensored FOC, current loop + speed loop."""

import json
from pathlib import Path

from mcsim.foc import run_foc
from mcsim.params import PMSMParams
from mcsim.plots import plot_sensored

par = PMSMParams()
result = run_foc(par)
plot_sensored(result, "results/sensored.png")

out = Path("results/sensored_metrics.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result.metrics, indent=2), encoding="utf-8")

print(json.dumps(result.metrics, indent=2))
print(f"saved results/sensored.png and {out}")
