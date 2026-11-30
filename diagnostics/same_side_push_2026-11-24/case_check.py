"""On the two disagreements only, separate measured block pose from measured post position."""
import numpy as np
from analyze import (HERE, LOCAL, PLANS, best, camera, directory, persist, read, score)


def main():
    summary=read(HERE/'results.json');out={}
    for case in summary['cases']:
        if case['picks']['command']==case['picks']['camera']:
            continue
        seed=case['seed']
        init,_=camera(directory(seed,'tight'),0)
        evidence={};block={}
        for plan in PLANS:
            r=read(directory(seed,plan)/'result.json')
            early,_=camera(directory(seed,plan),32)
            evidence[plan]={'image':np.asarray(early[:2]),'simulator':np.asarray(r['endpoint']['truth'])}
            center={k:points.mean(axis=0) for k,points in evidence[plan].items()}
            block[plan]={'sideways_from_image_mm':float(1000*center['image'][1]),
                         'sideways_from_simulator_mm':float(1000*center['simulator'][1])}
        posts={'image':init[2],'simulator':r['post']}
        tests={}
        for pose in ('image','simulator'):
            for post,p in posts.items():
                scores={k:score(evidence[k][pose],p) for k in PLANS}
                tests[pose+'_block_'+post+'_post']={'choice':best(scores),'wide_minus_tight_mm':1000*(scores['wide']-scores['tight'])}
        assert tests['image_block_image_post']['choice']==case['picks']['camera']
        assert tests['simulator_block_simulator_post']['choice']==case['picks']['true_pose']
        out[str(seed)]={'block':block,'score_inputs':tests}
    persist(HERE/'disagreements.json',out)
    for k,v in out.items():print(k,v)


if __name__=='__main__':main()
