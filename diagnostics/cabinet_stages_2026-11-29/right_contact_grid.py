"""Cross prescribed grip height and depth on an identical simulator reset."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from arm_observer import observing_simulator

import late_bank

ROOT=Path("/outputs")

def main():
    _,phase,mode,*ids=sys.argv[1:]
    assert phase in ("right-contact-grid","right-contact-crossover")
    cells=json.loads((Path("/code")/(phase+".json")).read_text())
    if mode=="slot":
        cell,branch=ids
        row=next(r for r in cells if str(r["seed"])==cell)
        assert branch in late_bank.OPTIONS
        # Keep the origin ID and the common native simulator seed distinct on disk.
        late_bank.OUT=ROOT/cell
        case={**row,"seed":row["reset_seed"]}
        report=late_bank.OUT/str(case["seed"])/branch/"arm-observation.json"
        with patch.object(late_bank,"RoboCasaSimulator",observing_simulator(report)):
            late_bank.run(case,branch,phase)
        return
    assert mode=="collect"
    for row in cells:
        cell=str(row["seed"])
        if ids and cell not in ids:
            continue
        for branch in late_bank.OPTIONS:
            subprocess.run([sys.executable,"-Bu",__file__,"latebank",phase,"slot",cell,branch],check=True)
if __name__=="__main__":
    main()
