# CognoDB Cloud vs. Managed Graph Databases — Benchmark

A reproducible benchmark comparing [CognoDB Cloud](https://console.cognodb.com)
against N other managed graph database platforms on identical hardware tiers,
identical data, and identical query workloads.

## TL;DR

*(Fill in after running: one or two sentences on what the numbers show overall.)*

## Platforms compared

| Platform | Tier | vCPU | RAM | Storage | Query language |
|---|---|---|---|---|---|
| CognoDB Cloud | Free (c0) | 0.5 (burstable) | 256 MB | 1 GB | Cypher |
| Neo4j AuraDB | Free | *(fill in)* | *(fill in)* | *(fill in)* | Cypher |
| Memgraph Cloud | *(fill in)* | *(fill in)* | *(fill in)* | *(fill in)* | Cypher (subset) |
| ArangoDB | *(fill in)* | *(fill in)* | *(fill in)* | *(fill in)* | AQL |
| *(5th platform)* | | | | | |

*(Why these five: one or two sentences justifying the selection.)*

## Dataset

- Source: *(e.g. SNAP soc-Pokec, https://snap.stanford.edu/data/soc-Pokec.html)*
- Size used: *(N nodes, N relationships — should be 100k-500k relationships)*
- Load method per platform: *(driver batching / bulk import tool — same for all, or note differences)*

## Methodology

- Resource parity: every platform capped to the specs in the table above.
- Warm-up: 20 traversal + point-lookup queries run before any timed workload.
- Iterations: `{READ_ITERATIONS}` per read workload after warm-up (see `.env`).
- Concurrency sweep: `{CONCURRENCY_LEVELS}` concurrent clients for the mixed workload.
- All raw latency samples retained in `results/raw/*.json` for independent re-analysis.

## Reproducing this benchmark

```bash
git clone <this-repo>
cd cognodb-benchmark
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # fill in real credentials, never commit this file

# 1. Prepare the dataset (see data/prepare_dataset.py docstring for options)
python data/prepare_dataset.py --source snap --input raw/soc-pokec-relationships.txt --sample-edges 300000

# 2. Run the benchmark for every platform
python -m harness.run_all --platform all

# 3. Generate the results tables and charts
python -m analysis.generate_report
```

Results land in `results/RESULTS.md` and `results/charts/`.

## Results

*(Paste the generated contents of `results/RESULTS.md` here, or link to it.)*

## Analysis

*(Why do the platforms differ? Consider: driver/network round-trip overhead,
index strategy, storage engine, free-tier throttling, query planner differences.)*

## Caveats

- *(e.g. "CognoDB free tier throttled after N sustained requests/sec — see mixed workload numbers at concurrency=40")*
- *(e.g. "ArangoDB's AQL traversal syntax differs semantically from Cypher's variable-length path — documented in loaders/arangodb.py")*
- *(Any failed runs, timeouts, or platforms excluded and why.)*

## Repo structure

```
data/            dataset preparation
loaders/         one adapter per platform, all implementing loaders/base.py
workloads/       timed query workload functions, platform-agnostic
harness/         orchestration entrypoint (run_all.py)
analysis/        turns raw results into tables + charts
results/         raw JSON + generated RESULTS.md + charts (gitignored raw data optional)
```
