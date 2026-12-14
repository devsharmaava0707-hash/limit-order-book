# Week 3: Performance

## Core (everyone)
Run `python bench.py --n 10000`, `--n 100000` and `--n 200000`, three runs each, on the same machine with the same Python version and seed 42. Keep every run. Record the median for each size in a small results table and explain it in a short paragraph (a README section is enough): what changed with size, how much the runs varied, and what limits the claim.

## Stretch (optional)
- Run five repetitions per size and record each in a CSV with columns `date,machine,python_version,impl,n,seed,run,commands_per_sec,notes`, reporting median and range.
- Profile with `python -m cProfile -s cumtime bench.py --n 50000` and analyse the complexity of submit, cancel, top and depth.
- Try one optimisation, repeat the identical unprofiled benchmark and report before and after (speedup = optimised throughput / baseline throughput). A negative result is acceptable. Memory profiling or an equivalent-workload C++ comparison is optional.
- Cancel Newest: `python grade.py --tier 3`. This never affects mandatory grading.

All: retain 7/7 mandatory traces. No absolute throughput target.
