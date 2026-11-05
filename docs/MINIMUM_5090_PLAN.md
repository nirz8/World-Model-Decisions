# Minimum 5090 use — measured status, 4 November2026

Latest5 November instruction:5090 validation waits for higher-priority work. The user accepts intended implementation equivalence as a working assumption for [the bounded comparison milestone](NEXT_COMPARISON_MILESTONE.md). Proceed on the named DGX reference variant; no5090 watcher is restarted and no native-equivalence result is inferred. Earlier conditional qualification statements below remain historical evidence, not a prerequisite to this new exploratory allocation.

**The5 November pilot executes full policy episodes and four candidate branches on DGX without5090; routine DGX allocation now has measured task behavior. Current evidence supports a DGX-only routine pipeline as a candidate allocation. It does not yet prove the reference implementation preserves the official baseline.** The smallest remaining5090 job is therefore a comparison/validation job, not necessarily routine proposal generation. No unconditional zero-5090 claim yet.

| Stage | Executed on DGX | Remaining limit / reason for 5090 |
|---|---|---|
| CPU coordinator, assets, bookkeeping | Full closed-loop file coordinator,27 CPU checks and asset verification | No observed5090 dependency |
| RoboCasa construction and full 32 replay | Native settings, explicit lifecycle/XML repairs, exact tested physics | Initial image reproducibility still fails; moving GPUs is not established as its solution |
| Cosmos actions + visual futures + value | BF16 Torch reference works at9.16s warmed,10.714GB sampled device peak | Compare active replacement kernels to official TE path; support-table objection is no longer an execution impossibility |
| Scoring and selection | Legal-input diagnostic scorer, native value and argmax paths | Learned/task-grounded evaluator not implemented; no hardware limit inferred from missing implementation |
| Paired analysis / outcome bookkeeping | CPU diagnostics and isolated simulator outcomes | Research collection gates still open |
| Full policy behavior / candidate pilot | Three starts: success381/no success500/success296; one-origin pair succeeds twice each | Native equivalence and broad competence remain open; strict candidate32 RGB repeatability fails; no observed binary-success headroom in this pair |

## Prepared modern-GPU comparison

User authorizes using5090 while free and forbids stopping any other user's process. Recheck UUID, utilization, memory and compute-process occupancy immediately before a job; idle selection is not a reservation. Use one owned named container, explicit timeout, two CPU cores, no network and only legal observation/model mounts. Cleanup must target only the immutable ID returned by creating that container.

Use the same pinned checkpoint/tokenizer/statistics/embedding files, frozen observation, candidate seeds, 32-step horizon, original camera preprocessing, five action denoising steps and official deterministic settings:

1. **DGX reference:** existing BF16/Torch 2.7+CUDA 12.6 evidence.
2. **5090 native:** upstream pinned Torch 2.7+CUDA12.8/TE2.2 path, active patches limited to import/checkpoint-placement necessities. First test actual compiled kernels; Blackwell compatibility is not assumed.
3. **5090 reference:** same 5090 image and precision as2, binding the explicit reference source. This separates replacement-kernel effects from the combined GPU/CUDA difference between1 and2.

Start with independent RMSNorm/RoPE checks, then identical-seed joint outputs and two distinct proposal seeds. Record per-action-coordinate differences, decoded image differences, native-value differences, ordering agreement, peak memory and latency. Do not interpret floating-point differences as acceptable by a threshold selected after seeing them. Exact equality, operator tolerances declared by the existing mathematical probe, and discrete two-candidate ordering are separately reported. A small check can reveal a defect; it cannot establish broad behavioral equivalence. Escalate to a bounded matched rollout/competence comparison only if these checks support proceeding.

If the native profile works and the reference passes the agreed scientific qualification,5090 can leave the recurring loop. If it reveals consequential differences, preserve DGX simulation/scoring/analysis and batch only the frozen model calls on5090. If native Blackwell fails its own kernel check, diagnose its software profile rather than attributing that failure to DGX capability.

## Actual exchange size and computation

The tested observation is88,205bytes including manifest; one full candidate is213,826bytes including its manifest. Combined302,031bytes transferred and rehashed successfully on5090 in0.97s including SSH. The current corrected-profile manifest adds a small amount of metadata. No simulator assets, private states, labels or trajectories are required by this inference job. Model assets are already staged there; they are a one-time4.88GB requirement.

A bank ofM frozen states andN candidates needsM observation bundles andMN candidate bundles. Use measured sizes only as a rough estimate; compression depends on image content. A fixed offline bank can be generated during occasional windows. Online continuation instead needs a new inference request at each executed chunk boundary; it cannot all be precomputed from the initial image. Keep full 32 forecasts distinct from native16-step execution plus continuation.

One V100 takes about 31 s to load,9.6–9.7s first joint call and9.16s warmed calls. These are measured serial timings on one fixture and a resident process. Eight GPUs are separate32GB devices; no pooled-memory or linear-scaling claim. The FP32 control failed at 14.46GB allocation, not due to OOM, and was associated with unresolved GPU0 telemetry. Do not retry it across the machine or imply FP32 is needed for routine inference.

## Measured latency boundary

At the native 20Hz control rate,32 actions cover 1.6s and the ordinary16-action execution prefix covers 0.8s. A warmed 9.16s serial DGX call is about 5.7 times the full-chunk duration or 11.5 times the native replanning interval, before simulator/transport overhead. Thus the tested profile supports paused simulation/offline candidate banks; it has not demonstrated real-time 20Hz physical deployment. This is a measured profile limit, not proof that optimization or another model cannot improve it. No online Panda test is authorized or implied.

Best-of-N with serial candidates adds roughly N model calls per frozen state. The test has not established maximum batch size, cross-GPU scaling, FP16 quality/performance or a latency benefit from 5090. Those are conditional optimization questions, not prerequisites to retaining the now-working offline DGX path.

## Packaging status

The reference profile has a pinned Docker base, constrained successful dependency freeze and explicit source patches. Its dedicated CPU-limited build succeeded locally and stopped its own builder. Existing DGX execution uses the corresponding base SIF plus read-only environment/source mounts. The first DGX Docker-to-SIF conversion passed archive integrity but timed out at600s during compression; its owned processes stopped, and no SIF/CPU import/GPU model comparison resulted. See [preserved attempt](../diagnostics/dgx_limits_2026-11-04/evidence/sealed-deployment-attempt1.json). Sealed-image runtime parity still needs checking; this packaging delay introduces no observed5090 dependency. The native image now builds and passes its unprivileged CPU import check, without GPU exposure. It uses import-only patches0001/0005, a Python installation accessible to the runtime UID, and unchanged active native kernels. Attempt03 expired on4 November without an idle GPU window; it is not live. The5 November DGX pilot did not restart it. Build/import success remain separate from GPU/model qualification.

## Bounded idle-window runner

`scripts/run_parity_when_idle.py` is prepared to run exactly the operator check, native two-seed/repeat bank and same-image reference bank, failing closed on the first error. It requires a successfully built native image, waits for two idle snapshots 30s apart, and each worker independently rechecks immediately before creation. It waits at most its explicit budget and each GPU stage has a 300s timeout. It never enumerates processes/containers for termination; cleanup uses only its own newly created immutable container ID. Preparation is not evidence it has been armed or executed; consult CURRENT_STATE.md/job records.

The worker also monitors compute PID ownership during its own run. If another process appears on the selected GPU, it yields by stopping only its own immutable container ID; it never signals the discovered PID. A failed inventory check also fails closed. Comparison stages pin the exact built image ID rather than trusting a mutable tag. The watcher is bounded, is not a reservation, and cannot prevent another user from starting a job.

Two-worker measured follow-up: separate replicas on GPU1 andGPU2, with two CPU cores each, complete three calls each concurrently. Warm per-call times8.98–9.27s; the four warm calls span19.12s in the shared monotonic clock. Aggregate12.55/minute versus6.55/minute for the earlier serial bank, roughly1.92× for this single pair. All candidate NPZ hashes and values match the serial bank; each process peaks at9.67GB Torch allocation. GPUs1/2 return idle. This improves offline bank throughput without reducing the latency of one candidate or proving eight-device scaling.

The simulator's fresh kitchen setup is also a measured bottleneck: approximately24–26s before1.25–1.30s for32 executed actions. Faster model hardware alone would not remove that cost. A qualified persistent simulation/restoration path could change throughput, but this goal has not implemented or assumed arbitrary snapshots. Preserve fresh-process replay until a later restoration audit establishes equivalent state/controller/RNG semantics.

## 5 November research-facing pilot

[The bounded pilot](../diagnostics/dgx_pilot_2026-11-05/README.md) uses75 competence queries and76 resumed candidate queries at mean9.037/9.016s, peak Torch allocation9.674GB per process. Both frozen candidates succeed in both repeats, so this pair demonstrates no binary-success selection benefit. Four starts match exactly, but candidate32 RGB differs by one level across repetitions with exact recorded proprioception; no tolerance was relaxed. This is a measurement-reliability gate that can be investigated on DGX, not a measured requirement to move routine calls to5090. Native validation remains separate. Future models/training still need their own resource assessment.
