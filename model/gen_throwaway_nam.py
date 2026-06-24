#!/usr/bin/env python3
"""
Generate a THROWAWAY .nam — A2-slim ARCHITECTURE only, ZERO PG tone.

The .nam format separates architecture (`config`: layer sizes, dilations, head)
from tone (`weights`: the trained floats). Architecture is the public A2 shape
(arXiv 2511.07470). This script copies the architecture from a reference .nam and
replaces every weight with seeded pseudo-random values -> a network of the exact
shape the vendor will optimize, carrying none of PG's trained sound.

Usage:
    python3 gen_throwaway_nam.py <reference_a2_slim.nam> a2_throwaway_44k.nam

The reference is read for its `config` block ONLY (architecture, no trained
values); its `weights` are overwritten and never copied out.
"""
import sys, json, random

def main():
    if len(sys.argv) != 3:
        print("usage: gen_throwaway_nam.py <reference.nam> <out.nam>", file=sys.stderr)
        return 2
    ref_path, out_path = sys.argv[1], sys.argv[2]
    ref = json.load(open(ref_path))

    n_weights = len(ref["weights"])           # shape-determined count (e.g. 1871 for A2-slim 3ch)
    random.seed(20260624)
    # small zero-mean weights -> stable float inference, meaningless as audio
    weights = [round(random.gauss(0.0, 0.05), 6) for _ in range(n_weights)]

    out = {
        "version": ref["version"],            # 0.7.0
        "architecture": ref["architecture"],  # WaveNet
        "config": ref["config"],              # ARCHITECTURE ONLY (no trained values)
        "weights": weights,                   # THROWAWAY — random, zero PG tone
        "sample_rate": ref["sample_rate"],    # 44100
        "metadata": {                         # scrubbed; no loudness/gain from the real capture
            "note": "THROWAWAY architecture-only model. Random weights. Not audio. Zero PG tone.",
            "loudness": -18.0,
        },
    }
    json.dump(out, open(out_path, "w"))
    print(f"wrote {out_path}: {n_weights} random weights, config copied from "
          f"{ref_path.split('/')[-1]} (architecture only)", file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
