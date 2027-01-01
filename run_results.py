"""Run VisionPsy2 on the three samples once and save raw answers.

Usage:
  HF_HUB_DISABLE_XET=1 VISIONPSY_MODEL=qvac/VisionPsy2-490M \
  VISIONPSY_DTYPE=float32 .venv/bin/python run_results.py

Writes results_raw.json with the exact model answer per sample, timing,
parsed data and the receipt maths check. RESULTS.md is written from this
file by hand so corrections stay visible.
"""
import json
import os
import time

from visionpsy_engine import (MODEL_ID, PROMPTS, VisionPsyEngine,
                              check_receipt_math, parse_json_answer)

CASES = [("receipt_clear.png", "receipt"),
         ("medicine_label.png", "label"),
         ("receipt_blurry.png", "receipt")]


def main():
    engine = VisionPsyEngine()
    out = {"model": MODEL_ID, "dtype": os.environ.get("VISIONPSY_DTYPE", "bfloat16"),
           "prompts": {k: PROMPTS[k] for _, k in CASES}, "cases": []}
    for name, kind in CASES:
        path = os.path.join("samples", name)
        t0 = time.time()
        raw = engine.ask(path, PROMPTS[kind])
        data, err = parse_json_answer(raw)
        case = {"image": path, "kind": kind, "raw_answer": raw,
                "parsed": data, "parse_error": err,
                "seconds": round(time.time() - t0, 1)}
        if kind == "receipt" and data:
            case["math_check"] = check_receipt_math(data)
        out["cases"].append(case)
        print(name, case["seconds"], "s parse_error=", err, flush=True)
        json.dump(out, open("results_raw.json", "w"), indent=2)
    print("results_raw.json written")


if __name__ == "__main__":
    main()
