"""Independently reconstruct every bracketed three-dimensional forecast with SciPy."""
import itertools
import sys
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from evaluate import HERE,read,dump
from late_evaluate import OPTIONS

def check(phase):
    ex=read(HERE/"right-contact-grid.json");axes=tuple(np.array(sorted({r[k] for r in ex})) for k in ("side_mm","depth_mm","height_mm"))
    data=np.empty((2,3,2,2,4));base=HERE.parents[1]/"outputs/cabinet_grid_2026-11-29/results"
    for row in ex:
        idx=tuple(int(np.where(a==row[k])[0][0]) for a,k in zip(axes,("side_mm","depth_mm","height_mm")))
        for i,p in enumerate(OPTIONS):
            branch=read(base/str(row["seed"])/str(row["reset_seed"])/p/"result.json")
            t=branch["trace"];v=np.array([x["hinge"]/(np.pi/2) for x in t])
            data[idx+(i,)]=[np.any(v>=.9) or branch["inherited"],v.max(),v[32],v[64]]
    interpolator=RegularGridInterpolator(axes,data)
    cases=read(HERE/(phase+".json"));sealed=read(HERE/(phase+"-grid-choices.json"))
    err=[]
    for row in cases:
        pt=[[row[k] for k in ("side_mm","depth_mm","height_mm")]]
        actual=interpolator(pt)[0];expected=np.array(sealed[str(row["seed"])]["values"])
        np.testing.assert_allclose(actual,expected,atol=1e-12,rtol=0);err.append(float(abs(actual-expected).max()))
    result=dict(origins=len(cases),physical_quantities_and_scores_per_origin=8,max_abs_difference=max(err),
                independent_reconstruction="SciPy RegularGridInterpolator using the twelve raw hinge traces")
    dump(HERE/(phase+"-interpolation-audit.json"),result);print(result)
if __name__=="__main__":check(sys.argv[1])
