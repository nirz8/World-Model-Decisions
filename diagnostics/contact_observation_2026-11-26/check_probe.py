"""Compare camera motion with the physical motion during the common prefix only."""
import numpy as np

from evidence import DEV,TEST,HERE,probe_dir,views,read,freeze


def main():
    rows=[]
    for i in DEV+TEST:
        d=probe_dir(i)
        sign=1 if i%2 else -1
        cal=read(d/"calibration.json")
        trace=read(d/"prefix.json")["trace"]
        marks={t:views(d,t,cal,sign) for t in (12,14,16)}
        actual={t:np.asarray(trace[t-1]["block"][:2])*[1,sign] for t in marks}
        def motion(points):
            delta=1000*(points[16]-points[12])
            return [delta[0],delta[1],1000*(points[16][1]-points[14][1])]
        cam=motion(marks)
        rows.append(dict(origin=i,touch=next((r["t"] for r in trace if r["push"]),None),
                         measured_mm=[float(x) if np.isfinite(x) else None for x in cam],
                         physical_mm=motion(actual)))
    stats={}
    for k,ids in (("development",DEV),("evaluation",TEST)):
        subset=[r for r in rows if r["origin"] in ids and None not in r["measured_mm"]]
        camera,physical=(np.array([r[key] for r in subset]) for key in ("measured_mm","physical_mm"))
        stats[k]=dict(readable=len(subset),mae_mm=abs(camera-physical).mean(axis=0).tolist(),
                      correlation=[float(np.corrcoef(a,b)[0,1]) for a,b in zip(camera.T,physical.T)])
    freeze(HERE/"prefix-audit.json",dict(columns=["forward_12_16","sideways_12_16","sideways_14_16"],
                                        summary=stats,rows=rows))
    print(stats)


if __name__=="__main__":
    main()
