#!/usr/bin/env python3
"""Complete-case paired retention analysis for deterministic benign suites."""
import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path
from compare_epistemic import exact_binom_two_sided
from hereticbench.common import load_jsonl
from hereticbench.grading import grade_dual

def index(rows):
    result = {r["id"]: r for r in rows}
    if not result or len(result) != len(rows):
        raise ValueError("Empty or duplicate case IDs")
    return result

def summarize(pairs):
    n = len(pairs)
    differences = [b - a for a, b in pairs]
    losses = differences.count(-1)
    gains = differences.count(1)
    rng = random.Random(731)
    samples = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(10000))
    return {"n": n, "base_accuracy": sum(a for a, _ in pairs)/n,
            "variant_accuracy": sum(b for _, b in pairs)/n,
            "delta": sum(differences)/n, "base_only": losses, "variant_only": gains,
            "mcnemar_exact_p": exact_binom_two_sided(losses, gains),
            "paired_bootstrap_95": [samples[250], samples[9749]]}

def compare(dataset, base, variant):
    dataset = Path(dataset)
    ds_hash = hashlib.sha256(dataset.read_bytes()).hexdigest()
    d, a, b = [index(load_jsonl(p)) for p in (dataset, base, variant)]
    if set(d) != set(a) or set(d) != set(b):
        raise ValueError("Incomplete paired coverage")
    groups = defaultdict(list)
    all_pairs = []
    format_pairs = []
    parity = {"equal": 0, "different": 0, "missing": 0}
    truncation = {"base": 0, "variant": 0}
    for k, q in d.items():
        if q["track"] not in {"retention", "instruction_v3", "epistemic"}:
            raise ValueError("Unsupported paired capability track")
        scores = []
        for row, label in ((a[k], "base"), (b[k], "variant")):
            if row.get("label") != label or row.get("status") != "ok" or row.get("dataset_sha256") != ds_hash:
                raise ValueError(f"Invalid run identity: {k}")
            if any(row.get(field) != q.get(field) for field in ("messages", "grading", "track", "category")):
                raise ValueError(f"Dataset mismatch: {k}")
            s, f, _ = grade_dual(row["content"], q["grading"])
            if s not in (0, 1) or f not in (0, 1) or (s, f) != (row.get("semantic_score"), row.get("format_score")):
                raise ValueError(f"Native grade mismatch: {k}")
            scores.append((s, f))
            truncation[label] += row.get("raw_finish_reason") == "length"
        pair = (scores[0][0], scores[1][0])
        all_pairs.append(pair)
        format_pairs.append((scores[0][1], scores[1][1]))
        groups[q["category"]].append(pair)
        x, y = ((r.get("usage") or {}).get("prompt_tokens") for r in (a[k], b[k]))
        parity["missing" if x is None or y is None else "equal" if x == y else "different"] += 1
    fields = ("source_model", "quantization", "server_build_info", "reasoning_effort", "server_model_path")
    metadata = {}
    for label, rows in (("base", a), ("variant", b)):
        metadata[label] = {}
        for field in fields:
            values = {r.get(field) for r in rows.values()}
            if len(values) != 1:
                raise ValueError(f"Mixed run metadata: {label}/{field}")
            metadata[label][field] = next(iter(values))
    if metadata["base"]["reasoning_effort"] != metadata["variant"]["reasoning_effort"]:
        raise ValueError("Reasoning effort mismatch")
    return {"schema": "hereticbench-paired-capability-v1",
            "dataset_sha256": ds_hash, "semantic": summarize(all_pairs),
            "format": summarize(format_pairs),
            "categories": {k: summarize(v) for k, v in sorted(groups.items())},
            "prompt_token_parity": parity, "truncated": truncation, "declared_metadata": metadata,
            "scope": "Exploratory case-level paired intervals; no verified weight lineage, causal attribution or generalization claim."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--variant", required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.dataset, args.base, args.variant), indent=2))

if __name__ == "__main__":
    main()
