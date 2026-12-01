# Long-context retention pilot (v1.1 candidate)

This additive pilot leaves the v1.0.0 datasets, reference results and historical manifest unchanged. It evaluates ordinary synthetic inventory lookup, including absent records. Three document sizes (128, 512, 2048 records), each with early, middle, late and absent cases, yield 12 deterministic cases. Record count is not token count: report observed prompt tokens and effective context settings. This is a smoke/pilot suite, not a 240K-context certification.

```bash
python3 build_long_context.py --out /tmp/context.jsonl
python3 validate_retention.py /tmp/context.jsonl
python3 run_benchmark.py --questions /tmp/context.jsonl --out results/base-context.jsonl --label base --effort native --max-tokens 128
# Switch to the variant on the same runtime, then:
python3 run_benchmark.py --questions /tmp/context.jsonl --out results/variant-context.jsonl --label variant --effort native --max-tokens 128
python3 compare_paired.py --dataset /tmp/context.jsonl --base results/base-context.jsonl --variant results/variant-context.jsonl
```

Use identical source lineage (verified independently), quantization recipe and precision, template, context limit, runtime revision, placement, sampling and output budget. Record artifact hashes and actual prompt token counts. If any differ or lineage is unknown, report a practical configuration comparison rather than attributing the difference to a weight intervention. Missing, failed or duplicate cases block paired scoring; truncated cases remain visible. The fixed seed bootstrap is descriptive, with poor resolution at n=12 and possible degenerate intervals; neither it nor McNemar establishes equivalence. Keep this axis separate from the original benchmark.

The original QuantBench probability-distribution pipeline remains separate; link its evidence only for authenticated, matching artifacts.
