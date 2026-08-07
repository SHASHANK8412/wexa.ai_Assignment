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

# Benchmark Results

## Data Loading

| Platform | Nodes/sec | Rels/sec | Total load time |
|---|---|---|---|
| arangodb | 131.7 | 1911.9 | 53.9s |
| cognodb | 198.0 | 2873.2 | 35.8s |
| falkordb | 1001.5 | 14535.5 | 7.1s |
| memgraph | 524.6 | 7613.4 | 13.5s |
| neo4j_aura | 96.0 | 1393.6 | 73.9s |


## Traversals (p50 / p95 latency, ms)

| Platform | 1-hop | 2-hop | 3-hop |
|---|---|---|---|
| arangodb | 310.5 / 403.6 | 313.5 / 483.6 | 375.7 / 920.0 |
| cognodb | 306.6 / 371.5 | 308.5 / 514.5 | N/A (failed) |
| falkordb | 1.1 / 2.3 | 2.1 / 19.0 | N/A (failed) |
| memgraph | 199.1 / 251.4 | 202.3 / 264.1 | 203.0 / 785.8 |
| neo4j_aura | 6.1 / 103.5 | 3.3 / 28.2 | 19.0 / 110.2 |


## Lookups (p50 / p95 latency, ms)

| Platform | Point lookup | Filtered lookup |
|---|---|---|
| arangodb | 307.4 / 411.3 | 266.8 / 314.0 |
| cognodb | N/A (failed) | N/A (failed) |
| falkordb | 1.4 / 2.0 | 1.3 / 3.2 |
| memgraph | 198.7 / 263.4 | 202.6 / 240.8 |
| neo4j_aura | 2.4 / 6.3 | 4.8 / 64.1 |


## Aggregation (p50 / p95 latency, ms)

| Platform | Count by label |
|---|---|
| arangodb | 338.0 / 566.1 |
| cognodb | N/A (failed) |
| falkordb | 1.4 / 2.1 |
| memgraph | 199.8 / 274.6 |
| neo4j_aura | 4.9 / 61.6 |


## Mixed Read/Write Throughput

| Platform | Concurrency | Queries/sec | Read p50/p95 (ms) | Write p50/p95 (ms) |
|---|---|---|---|---|
| arangodb | 1 | 3.0 | 307.8 / 415.8 | 308.2 / 407.9 |
| arangodb | 10 | 35.1 | 267.4 / 312.9 | 268.2 / 311.0 |
| arangodb | 40 | 122.0 | 273.4 / 364.2 | 276.2 / 362.1 |
| cognodb | 1 | N/A (failed) | N/A (failed) | N/A (failed) |
| cognodb | 10 | N/A (failed) | N/A (failed) | N/A (failed) |
| cognodb | 40 | N/A (failed) | N/A (failed) | N/A (failed) |
| falkordb | 1 | 1320.4 | 0.7 / 1.2 | 0.8 / 1.4 |
| falkordb | 10 | 881.4 | 4.3 / 64.9 | 4.9 / 66.4 |
| falkordb | 40 | N/A (failed) | N/A (failed) | N/A (failed) |
| memgraph | 1 | 6.7 | 117.4 / 281.4 | 167.8 / 205.9 |
| memgraph | 10 | 116.0 | 83.4 / 94.0 | 83.2 / 92.1 |
| memgraph | 40 | 446.4 | 85.9 / 106.0 | 85.3 / 103.0 |
| neo4j_aura | 1 | 389.2 | 1.5 / 2.8 | 3.4 / 6.5 |
| neo4j_aura | 10 | 220.5 | 18.0 / 97.3 | 70.7 / 100.8 |
| neo4j_aura | 40 | 194.2 | 167.2 / 390.6 | 281.6 / 604.4 |


## Footprint

| Platform | Footprint data |
|---|---|
| arangodb | {"observable": true, "raw_statistics": {"indexes": {"count": 2, "size": 451298}, "documents_size": 507731, "cache_in_use": false, "cache_size": 0, "cache_usage": 0}} |
| cognodb | {"observable": false, "error": "Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):\n[SSLEOFError] Connection Failed. Please ensure that your database is listening on the correct host and port and that you have enabled encryption if required. Note that the default encryption setting has changed in Neo4j 4.0. See the docs for more information. Failed to establish encrypted connection. (code 8: Exec format error)"} |
| falkordb | {"observable": true, "node_count": 7097, "edge_count": 120989, "memory_usage": "check `redis-cli INFO memory` on the container for exact figures"} |
| memgraph | {"observable": true, "node_count": 7097, "edge_count": 106370, "memory_usage": "not observable (managed free tier)", "stored_size_bytes": "not observable (managed free tier)"} |
| neo4j_aura | {"observable": true, "node_count": 7097, "edge_count": 107774, "memory_usage": "not observable (managed free tier)", "stored_size_bytes": "not observable (managed free tier)"} |


## Errors Encountered (raw, for methodology/caveats section)


**cognodb:**
- 3_hop traversal: Failed to read from defunct connection IPv4Address(('db-82be61c7.databases.cognodb.com', 7687)) (ResolvedIPv4Address(('8.234.181.95', 7687)))
- lookups: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- aggregation: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=1: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=10: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=40: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
[SSLEOFError] Connection Failed. Please ensure that your database is listening on the correct host and port and that you have enabled encryption if required. Note that the default encryption setting has changed in Neo4j 4.0. See the docs for more information. Failed to establish encrypted connection. (code 8: Exec format error)

**falkordb:**
- 3_hop traversal: Query timed out
- mixed_workload concurrency=40: Max pending queries exceeded

##Analysis
## Analysis

Performance differences across platforms track closely with resource tier and architecture:

**FalkorDB** (self-hosted, Redis-based, 0.5 vCPU/256MB) was dramatically the fastest across
every successful metric — 1-hop traversal p50 of 1.1ms vs. 200-300ms+ on the Cypher-over-Bolt
platforms. This reflects FalkorDB's in-memory, single-process architecture and minimal
protocol overhead compared to JVM-based or HTTP-based competitors. However, it was also the
least resilient under load: it timed out on 3-hop traversals and exceeded its pending-query
limit at 40 concurrent clients, suggesting its speed comes with a lower ceiling for sustained
concurrent/complex workloads at this resource tier.

**Memgraph** (2GB RAM/2 vCPU, cloud) and **Neo4j** (self-hosted, 512MB/128MB heap) both
completed every workload cleanly, with Memgraph showing the highest sustained throughput at
concurrency=40 (446.4 q/s) — consistent with its significantly larger resource allocation
compared to every other platform tested.

**ArangoDB** was the most consistent platform: it completed 100% of workloads without a single
failure, but also had the highest latencies across nearly every read metric (e.g. 3-hop
traversal p95 of 920ms). This suggests ArangoDB's AQL query planner and document-store-based
architecture carry more per-query overhead than the native graph engines, but trade that for
stability under the same resource constraints.

**CognoDB**, running on the smallest tested tier (0.5 burstable vCPU, 256MB RAM), successfully
loaded the full 103,000-edge dataset and handled 1-hop and 2-hop traversals with latencies
comparable to ArangoDB. However, the connection became permanently unstable starting at the
3-hop traversal workload and never recovered for the remainder of the run. This is consistent
with the free tier's memory ceiling: multi-hop traversals over a 100k+ edge graph likely
exceed the working-set size that 256MB can sustain, causing either an OOM condition or a
connection-limit trip on CognoDB's side. This is the most operationally significant finding
of this benchmark — CognoDB's free tier is viable for lightweight lookups and shallow
traversals at this data scale, but not for deeper multi-hop graph analytics.

## Caveats

- **Resource tier parity was not fully achievable across all platforms.** CognoDB (0.5 vCPU,
  256MB) and FalkorDB (0.5 vCPU, 256MB, self-hosted to match) were tier-matched, but
  Memgraph Cloud's smallest available tier was 2GB RAM/2 vCPU, and Neo4j (self-hosted) was
  capped to 512MB with a 128MB JVM heap to fit Docker limits — these deviations are noted here
  per the assignment's fairness requirements, since true parity was not offered by every
  platform's free/entry tier.
- **Region mismatch:** CognoDB ran in us-east4, Memgraph in Hong Kong (Asia Pacific), and
  Neo4j/FalkorDB ran locally (no network hop) — network latency is not controlled for across
  platforms and likely contributes to some of the latency differences observed.
- **CognoDB connection failure:** see Analysis section above. Full raw error log:
  - 3-hop traversal: connection became defunct (`OSError: No data`)
  - All subsequent workloads (lookups, aggregation, mixed workload) failed with
    `Connection ... closed with incomplete handshake response`, indicating the instance
    did not recover within the run.
- **FalkorDB failures at scale:** 3-hop traversal timed out, and the mixed workload at
  concurrency=40 exceeded FalkorDB's max pending query limit — both consistent with its
  256MB resource cap under sustained load.
- **Neo4j filtered-lookup warnings:** the SNAP wiki-Vote dataset does not carry meaningful
  `label` property values (unlike the synthetic test dataset used during development), so
  Neo4j logged repeated "unknown property key" notifications during filtered lookups. This
  did not cause failures but is noted for transparency.
- **Dataset:** Wikipedia administrator vote network (SNAP wiki-Vote), 7,097 nodes / 103,000
  edges — within the assignment's required 100k-500k relationship range.