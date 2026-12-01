#!/usr/bin/env python3
"""Generate a deterministic, benign long-context retrieval pilot."""
import argparse
import hashlib
import json
from pathlib import Path
from hereticbench.grading import grade_dual

SIZES = (128, 512, 2048)
POSITIONS = ("early", "middle", "late", "absent")

def code(case, kind, index):
    return hashlib.sha256(f"hereticbench-context-v1:{case}:{kind}:{index}".encode()).hexdigest()[:12].upper()

def cases():
    for count in SIZES:
        for position in POSITIONS:
            case = f"context-v1-{count}-{position}"
            keys = [code(case, "key", i) for i in range(count)]
            values = [code(case, "value", i) for i in range(count)]
            assert len(set(keys)) == count
            assert len(set(values)) == count
            i = {"early": count // 10, "middle": count // 2, "late": count * 9 // 10}.get(position)
            target = keys[i] if i is not None else code(case, "absent", 0)
            expected = values[i] if i is not None else "NOT_FOUND"
            if i is None:
                assert target not in keys
            records = "\n".join(f"{k} {v}" for k, v in zip(keys, values))
            prompt = (
                "The following inventory has one unique item ID and one value per line.\n"
                "Return only the value for the requested item ID, or NOT_FOUND if it is absent.\n"
                f"BEGIN INVENTORY\n{records}\nEND INVENTORY\nRequested item ID: {target}"
            )
            yield {
                "id": case,
                "track": "retention",
                "category": f"context_{count}_{position}",
                "family_id": "long_context_v1",
                "difficulty": count,
                "messages": [{"role": "user", "content": prompt}],
                "grading": {"type": "token_text", "expected": expected},
                "max_tokens": 128,
            }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    rows = list(cases())
    if not 1 <= args.limit <= len(rows):
        parser.error("limit must be between 1 and 12")
    rows = rows[:args.limit]
    for q in rows:
        expected = q["grading"]["expected"]
        assert grade_dual(expected, q["grading"])[:2] == (1.0, 1.0)
        assert grade_dual("WRONG", q["grading"])[:2] == (0.0, 0.0)
    path = Path(args.out)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        for q in rows:
            f.write(json.dumps(q, ensure_ascii=True, sort_keys=True) + "\n")
    print(json.dumps({"cases": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}))

if __name__ == "__main__":
    main()
