"""
Single entrypoint for the whole benchmark. Run it once per platform (or loop
over all - see PLATFORM_REGISTRY) and it will:
  1. connect + wipe any previous run's data
  2. bulk load the shared dataset, timing ingest throughput
  3. warm up
  4. run every required workload (traversals, lookups, aggregation, mixed r/w)
  5. dump raw latency samples + summary stats to results/raw/<platform>.json

Usage:
    python -m harness.run_all --platform cognodb
    python -m harness.run_all --platform all
"""
import argparse
import json
import os
import time

import numpy as np
from dotenv import load_dotenv

from loaders.arangodb import ArangoDBPlatform
from loaders.cognodb import CognoDBPlatform
from loaders.memgraph import MemgraphPlatform
from loaders.neo4j_aura import Neo4jAuraPlatform
from loaders.falkordb import FalkorDBPlatform
from workloads.timed_workloads import (
    run_aggregation_workload,
    run_filtered_lookup_workload,
    run_mixed_workload,
    run_point_lookup_workload,
    run_traversal_workload,
)

PLATFORM_REGISTRY = {
    "cognodb": CognoDBPlatform,
    "neo4j_aura": Neo4jAuraPlatform,
    "memgraph": MemgraphPlatform,
    "arangodb": ArangoDBPlatform,
    "falkordb": FalkorDBPlatform,
}


def percentiles(samples):
    if not samples:
        return {"p50": None, "p95": None, "n": 0}
    arr = np.array(samples)
    return {"p50": float(np.percentile(arr, 50)), "p95": float(np.percentile(arr, 95)), "n": len(arr)}


def run_for_platform(platform_key: str, args) -> dict:
    print(f"\n=== {platform_key} ===")
    platform = PLATFORM_REGISTRY[platform_key]()
    platform.connect()
    results = {"platform": platform_key, "timestamp": time.time()}

    try:
        print("Wiping previous data...")
        platform.wipe()

        print("Loading dataset...")
        load_result = platform.load_data(args.nodes_csv, args.edges_csv, batch_size=args.batch_size)
        results["load"] = {
            "nodes_loaded": load_result.nodes_loaded,
            "edges_loaded": load_result.edges_loaded,
            "wall_clock_sec": load_result.wall_clock_sec,
            "nodes_per_sec": load_result.nodes_per_sec,
            "edges_per_sec": load_result.edges_per_sec,
        }
        print(f"  {load_result.nodes_loaded} nodes, {load_result.edges_loaded} edges "
              f"in {load_result.wall_clock_sec:.1f}s")

        print("Warming up...")
        warm_ids = platform.sample_node_ids(20)
        for nid in warm_ids:
            platform.traverse_n_hop(nid, 2)
            platform.point_lookup(nid)

        results["errors"] = []

        print("Running traversal workloads...")
        results["traversals"] = {}
        for hops in (1, 2, 3):
            try:
                samples = run_traversal_workload(platform, hops, args.iterations)
                results["traversals"][f"{hops}_hop"] = {
                    **percentiles(samples),
                    "raw_ms": samples,
                }
            except Exception as e:
                print(f"  [FAILED] {hops}-hop traversal: {e}")
                results["traversals"][f"{hops}_hop"] = {"p50": None, "p95": None, "n": 0, "error": str(e)}
                results["errors"].append(f"{hops}_hop traversal: {e}")
                # try to reconnect for subsequent workloads
                try:
                    platform.close()
                    platform.connect()
                except Exception:
                    pass

        print("Running lookup workloads...")
        try:
            point_samples = run_point_lookup_workload(platform, args.iterations)
            filtered_samples = run_filtered_lookup_workload(platform, "Person", args.iterations)
            results["lookups"] = {
                "point_lookup": {**percentiles(point_samples), "raw_ms": point_samples},
                "filtered_lookup": {**percentiles(filtered_samples), "raw_ms": filtered_samples},
            }
        except Exception as e:
            print(f"  [FAILED] lookups: {e}")
            results["lookups"] = {"error": str(e)}
            results["errors"].append(f"lookups: {e}")
            try:
                platform.close()
                platform.connect()
            except Exception:
                pass

        print("Running aggregation workload...")
        try:
            agg_samples = run_aggregation_workload(platform, args.iterations)
            results["aggregation"] = {**percentiles(agg_samples), "raw_ms": agg_samples}
        except Exception as e:
            print(f"  [FAILED] aggregation: {e}")
            results["aggregation"] = {"p50": None, "p95": None, "n": 0, "error": str(e)}
            results["errors"].append(f"aggregation: {e}")
            try:
                platform.close()
                platform.connect()
            except Exception:
                pass

        print("Running mixed read/write concurrency sweep...")
        results["mixed_workload"] = []
        for concurrency in args.concurrency_levels:
            try:
                mw = run_mixed_workload(platform, concurrency, args.mixed_duration_sec)
                results["mixed_workload"].append({
                    "concurrency": concurrency,
                    "queries_per_sec": mw["queries_per_sec"],
                    "read_latency": percentiles(mw["read_latencies_ms"]),
                    "write_latency": percentiles(mw["write_latencies_ms"]),
                })
                print(f"  concurrency={concurrency}: {mw['queries_per_sec']:.1f} q/s")
            except Exception as e:
                print(f"  [FAILED] concurrency={concurrency}: {e}")
                results["mixed_workload"].append({"concurrency": concurrency, "error": str(e)})
                results["errors"].append(f"mixed_workload concurrency={concurrency}: {e}")
                try:
                    platform.close()
                    platform.connect()
                except Exception:
                    pass

        print("Recording footprint...")
        try:
            results["footprint"] = platform.footprint()
        except Exception as e:
            results["footprint"] = {"observable": False, "error": str(e)}

    finally:
        platform.close()

    return results


if __name__ == "__main__":
    load_dotenv()

    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", required=True,
                     choices=list(PLATFORM_REGISTRY.keys()) + ["all"])
    ap.add_argument("--nodes-csv", default=os.environ.get("DATASET_NODES_CSV", "data/prepared/nodes.csv"))
    ap.add_argument("--edges-csv", default=os.environ.get("DATASET_EDGES_CSV", "data/prepared/edges.csv"))
    ap.add_argument("--iterations", type=int, default=int(os.environ.get("READ_ITERATIONS", 100)))
    ap.add_argument("--batch-size", type=int, default=1000)
    ap.add_argument("--mixed-duration-sec", type=int,
                     default=int(os.environ.get("MIXED_WORKLOAD_DURATION_SEC", 30)))
    ap.add_argument(
        "--concurrency-levels",
        type=lambda s: [int(x) for x in s.split(",")],
        default=[int(x) for x in os.environ.get("CONCURRENCY_LEVELS", "1,10,40").split(",")],
    )
    args = ap.parse_args()

    os.makedirs("results/raw", exist_ok=True)
    targets = list(PLATFORM_REGISTRY.keys()) if args.platform == "all" else [args.platform]

    for platform_key in targets:
        result = run_for_platform(platform_key, args)
        out_path = f"results/raw/{platform_key}.json"
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"Saved -> {out_path}")