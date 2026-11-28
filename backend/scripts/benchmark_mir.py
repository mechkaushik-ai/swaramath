"""Run SwaraMath benchmarks. Needs: uv sync --extra features --extra bench.

uv run python scripts/benchmark_mir.py synthetic
uv run python scripts/benchmark_mir.py saraga --tradition carnatic --data-home ~/mir_datasets
uv run python scripts/benchmark_mir.py gtzan --data-home ~/mir_datasets
"""

import argparse
import json

from swaramath.ml import bench

p = argparse.ArgumentParser()
p.add_argument("mode", choices=["synthetic", "saraga", "gtzan", "irmas"])
p.add_argument("--data-home")
p.add_argument("--tradition", choices=["carnatic", "hindustani"], default="carnatic")
p.add_argument("--limit", type=int)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--top-ragas", type=int, default=20)
a = p.parse_args()
if a.mode == "synthetic":
    out = bench.synthetic(seed=a.seed)
elif a.mode == "saraga":
    out = bench.saraga(a.tradition, a.data_home, a.seed, a.top_ragas)
elif a.mode == "gtzan":
    out = bench.gtzan_beats(a.data_home, a.limit)
else:
    out = bench.irmas_instruments(a.data_home, a.limit)
print(json.dumps(out, indent=2))
