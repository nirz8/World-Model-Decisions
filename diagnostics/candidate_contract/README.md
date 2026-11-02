# Candidate record contract checks

Run from the project root:

```bash
python3 -B -m unittest discover -s diagnostics/candidate_contract -p 'test_*.py' -v
```

Python standard library only. The draft helpers check candidate/action/image pairing, the source-defined offline target convention, conditioning invariance, score validity, split boundaries and execution/image matching. Thirteen tests include deliberately broken records and fake samplers that step the environment or mutate conditioning.

`fixture.json` is synthetic: symbolic image hashes and invented actions/outcomes. Separate outcome records never enter the fixed scorer view. Full actions remain available even when a later execution uses only a prefix. All early-ended and setup-invalid records remain explicit.

These checks do not run Cosmos, import a robotics stack, validate simulator restoration, establish rendering health or measure physical performance. A pairing digest cannot prove correct upstream semantics, and a declared state fingerprint cannot cover hidden fields it omits. The helpers are a draft design exercise, not a secure isolation boundary or full production data loader.

[Forecast/source contract](../../docs/COSMOS_FORECAST_CONTRACT.md) records the actual indexing findings and remaining qualifications. `results.json` records the executed test count and source hashes.
