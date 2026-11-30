"""Find a command-only tile with exact CUDA mean and the same neural-network input."""
import numpy as np
import torch

def command_tile(raw,sigma_data,network_dtype):
    # Everything after this reduction is a function of the decoded 32x7 commands alone.
    target=raw.contiguous().reshape(56,32,7).mean(0)
    plain=target.expand(56,-1,-1).contiguous()
    wire=(plain/sigma_data).to(network_dtype)
    result=plain.clone()
    done=result.mean(0)==target
    initial_misses=int((~done).sum())
    ulp=(torch.nextafter(target,torch.full_like(target,float('inf')))-target).abs()
    rng=torch.Generator(device=target.device).manual_seed(20261124)
    attempts=0
    for attempts in range(1,2049):
        if torch.all(done):break
        # Vary the low mantissa bits across copies to resolve reduction-order ties.
        noise=torch.randint(-12,13,plain.shape,generator=rng,device=target.device)
        candidate=plain+ulp*noise
        candidate+=(target-candidate.mean(0))[None]
        for site in (55,27):
            candidate[site]+=(target-candidate.mean(0))*56
        exact=candidate.mean(0)==target
        same_wire=((candidate/sigma_data).to(network_dtype)==wire).all(0)
        use=(~done)&exact&same_wire
        result[:,use]=candidate[:,use]
        done|=use
    assert torch.all(done),f'{int((~done).sum())} normalized commands unresolved'
    assert torch.equal(target,result.mean(0))
    assert torch.equal((result/sigma_data).to(network_dtype),wire)
    max_delta=float((result-plain).abs().max());assert max_delta<=2e-5
    return result.reshape_as(raw),dict(initial_rounding_mismatches=initial_misses,attempts=attempts,
        max_roundoff_adjustment=max_delta,uniform_and_corrected_network_input_identical=True)
