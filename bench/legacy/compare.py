"""Compare two *independent reference* files aligned to their own 15-minute breaks."""
import argparse
import json
from pathlib import Path
from bench import parse_csv, check

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("control")
ap.add_argument("acted")
ap.add_argument("result")
a=ap.parse_args()
control=sum(parse_csv(a.control)[:900])/3600
acted=sum(parse_csv(a.acted)[:900])/3600
gap=control-acted
estimate=json.loads(Path(a.result).read_text(encoding="utf8"))["estimate_Wh"]
print(f"Reference control {control:.7f} Wh | acted {acted:.7f} Wh | difference {gap:.7f} Wh")
print(f"KAAN {estimate:.7f} Wh | absolute error {abs(gap-estimate):.7f} Wh")
if gap>0:
    print(f"Arithmetic error {abs(gap-estimate)*100/gap:.3f}% (use only if reference can resolve the difference)")
else:
    print("Nonpositive difference. No percentage claim.")
print("This tool cannot verify independence, alignment, matched trials or uncertainty.")
